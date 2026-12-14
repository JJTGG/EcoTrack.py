# Personal data and workspace persistence — schema design

**Status:** Proposed architecture; not an implemented schema  
**Scope:** JJTGG/EcoTrack.py  
**Decision boundary:** This document defines the target relational boundaries and security invariants. It does not authorize account/activity migrations or public endpoints while the scientific activity input contracts remain provisional.

## 1. Design objectives

- Make every private activity and calculation belong to exactly one workspace.
- Make workspace membership the authorization boundary, not a client-supplied user or workspace identifier.
- Support one personal workspace per initial account without making future household or organization workspaces structurally impossible.
- Preserve original activity inputs and immutable calculation provenance.
- Keep authentication secrets out of persistent plaintext storage.
- Keep the calculation domain independent of FastAPI and SQLAlchemy.
- Avoid collecting telemetry or personal metadata that is not required for security or product operation.

## 2. Proposed entity model

### users

One row per account identity.

Proposed fields:
- `id`: UUID primary key.
- `email_normalized`: canonicalized email address, unique.
- `password_hash`: Argon2id encoded password hash; never plaintext or reversibly encrypted.
- `account_status`: constrained state such as pending verification, active, suspended, or deletion pending.
- `email_verified_at`: nullable timestamp.
- `created_at`, `updated_at`: timezone-aware timestamps.

Email canonicalization must be specified and tested before implementation. Do not apply provider-specific transformations such as removing dots or plus-tags. Email changes need a separate verified change flow.

### sessions

Opaque, server-side sessions.

Proposed fields:
- `id`: UUID primary key.
- `user_id`: foreign key to users, indexed.
- `token_hash`: unique hash of a cryptographically random session secret; never store the raw cookie secret.
- `created_at`, `expires_at`, `revoked_at`: timezone-aware timestamps.
- Optional `last_seen_at`, updated with throttling rather than on every request.

The browser cookie carries the high-entropy secret; the database stores only its cryptographic hash. Use a dedicated session-token hashing construction with a high-entropy random token, not a human-password KDF. Rotate the session on authentication and privilege changes. Revoke sessions on logout, password reset, account suspension, and other defined security events. Enforce expiry and revocation in the session lookup path.

Do not persist raw IP addresses or full user-agent strings by default. If abuse detection later requires telemetry, define a narrow retention and access policy first.

### workspaces

A private data boundary.

Proposed fields:
- `id`: UUID primary key.
- `kind`: constrained to `personal`, `household`, or `organization`.
- `name`: display name.
- `created_at`, `updated_at`: timezone-aware timestamps.
- Optional `personal_owner_user_id`: nullable FK to users, populated only for personal workspaces and unique when non-null.

A partial unique index on `personal_owner_user_id` for personal workspaces enforces at most one personal workspace per user. A database check requires the owner field for personal workspaces and disallows it for other workspace kinds. Future household and organization ownership and lifecycle rules require a separate decision; do not infer them from the personal-workspace implementation.

### workspace_memberships

The authorization relation between users and workspaces.

Proposed fields:
- `id`: UUID primary key.
- `workspace_id`: FK to workspaces.
- `user_id`: FK to users.
- `role`: constrained role identifier; initially only `owner` is exposed.
- `created_at`, `revoked_at`: timezone-aware timestamps.

Enforce one membership row per workspace/user pair. Personal workspace creation inserts its owner membership in the same transaction. The owner reference and membership must remain consistent; enforce this with a deferred constraint/trigger or a carefully designed transactional service plus integrity tests. Do not expose invitations or membership management in the first release.

Authorization rules:
1. Resolve the authenticated user from the server-side session.
2. Resolve workspace access through an active membership.
3. Scope every activity, calculation, and export query by the authorized workspace.
4. Never authorize based only on a UUID supplied by the browser.
5. Return a non-enumerating not-found response where revealing another workspace's resource existence would leak information.
6. Add negative tests for cross-user and cross-workspace reads, writes, updates, and deletes.

### activities

A user-provided record owned by a workspace.

Stable fields:
- `id`: UUID primary key.
- `workspace_id`: FK to workspaces, indexed.
- `created_by_user_id`: FK to users for accountability; nullable only if a future import/system workflow explicitly requires it.
- `category`: controlled category identifier.
- `activity_type` or `input_schema_id`: versioned domain discriminator.
- `input_payload`: JSON/JSONB preserving the accepted original structured input.
- `occurred_at`: timezone-aware event timestamp.
- `created_at`, `updated_at`: timezone-aware record timestamps.
- Optional `deleted_at` only if soft deletion is selected after retention policy review.

The exact activity payload, normalized quantity columns, category-specific dimensions, and validation constraints are intentionally unresolved. They depend on the source-specific transport, unit, boundary, and calculation contracts in Phase 1. Do not freeze a generic schema that assumes every activity is a single quantity multiplied by one factor.

Preserve original user input. If normalization is needed, record the normalized representation and its schema/version explicitly; do not overwrite the user's original values. Do not store client-supplied emissions totals as authoritative results.

### calculation_snapshots

An immutable result associated with an activity.

Proposed fields:
- `id`: UUID primary key.
- `activity_id`: FK to activities, indexed.
- `dataset_record_id`: FK to the exact factor dataset version.
- `factor_record_id`: FK to the exact immutable emission factor record.
- `calculation_version`: non-empty version identifier.
- `input_json`: canonical JSON snapshot of the exact calculation inputs.
- `input_sha256`: SHA-256 of canonical input JSON.
- `dataset_sha256`: digest of the exact dataset manifest used.
- `factor_value`, `factor_input_unit`, `factor_output_unit`: exact factor values/units used at calculation time.
- `result_value`, `result_unit`: decimal result and explicit unit.
- `rounding_policy`: complete versioned rounding-policy descriptor.
- `calculated_at`: timezone-aware timestamp.

The factor reference must identify one factor record inside one dataset version. Use a foreign key to the factor row's primary key; if both dataset and factor identifiers are stored, enforce their consistency with a composite foreign key backed by a matching unique constraint. Do not rely on a textual factor ID alone because factor IDs may recur in later dataset versions.

Snapshots are append-only. Recalculation inserts a new snapshot; it never edits an existing result. Database permissions/triggers should reject updates and deletes for application roles. A new calculation must preserve the prior snapshot and record which input revision it evaluated. The exact activity revision strategy (version table versus immutable input revision rows) remains open until update/history semantics are finalized.

### verification_tokens and password_reset_tokens

Single-use, expiring credentials.

Proposed fields:
- UUID primary key.
- `user_id` FK.
- `token_hash` unique.
- `created_at`, `expires_at`, `consumed_at`.
- Purpose-specific table or constrained purpose field.

Generate tokens from a cryptographically secure random source, store only a hash, compare safely, expire them, and consume atomically. A consumed or expired token must never be accepted again. Password reset revokes existing sessions. Email verification and password reset responses must not reveal whether an account exists.

### idempotency_records

Needed for retry-sensitive activity creation and similar writes.

Proposed fields:
- UUID primary key.
- `workspace_id`, `user_id`, operation identifier.
- `idempotency_key` scoped to the caller/workspace and operation.
- Request-body digest, resulting resource identifier, response status, and timestamps.

A repeated key with the same request digest returns the original outcome; reuse with a different digest returns a conflict. Retention duration and response replay semantics remain open and must be specified before implementation.

### security_audit_events

A narrow security record, not a second activity history.

Potential events include login success/failure aggregates, session revocation, password reset completion, email change, account suspension, and authorization-sensitive administrative actions. Store minimal identifiers and timestamps. Do not copy activity payloads, passwords, tokens, or unnecessary personal metadata into audit events. Event retention, access, and deletion treatment remain open.

## 3. Referential integrity and deletion

- Use UUID primary keys for externally addressable records.
- Use restrictive foreign keys for factor datasets, factors, and calculation snapshots; historical provenance must not disappear through cascading deletes.
- User/workspace deletion behavior must be specified before enabling account deletion. It must cover private activities, calculation snapshots, exports, security events, and backup expiry.
- Do not cascade-delete published factor datasets or factors.
- Avoid generic ORM cascade settings that can erase immutable calculation history.
- Define whether user deletion anonymizes, deletes, or transfers workspace data only after product, privacy, and legal review.

## 4. Transaction boundaries

Personal account creation should be one transaction:
1. Insert user in pending-verification state.
2. Create the personal workspace.
3. Create the owner membership.
4. Create a hashed email-verification token record.
5. Commit all database rows together.
6. Dispatch verification email after commit through an outbox or retry-safe delivery mechanism.

Activity creation and calculation should be one transaction:
1. Authenticate and authorize workspace membership.
2. Validate the category-specific input schema.
3. Resolve an eligible factor from an approved dataset.
4. Calculate using the deterministic domain engine.
5. Insert the activity and immutable calculation snapshot.
6. Persist the idempotency outcome.
7. Commit atomically.

External email delivery must not occur inside a database transaction. An outbox is the preferred durable pattern if reliable delivery is required; its introduction and operational cost need separate assessment.

## 5. Security and privacy invariants

- Argon2id for password hashing with parameters benchmarked on supported deployment hardware.
- High-entropy opaque session secrets; persist only token hashes.
- Secure, HttpOnly, SameSite cookies in production.
- CSRF protection for cookie-authenticated state-changing requests.
- Session rotation and revocation on sensitive state transitions.
- Rate limiting for registration, login, verification, and password reset.
- Generic responses for account-enumeration-sensitive operations.
- Strict request-size limits and schema validation for JSON payloads.
- No public activity endpoints before authentication and workspace authorization are implemented and tested.
- No secrets or private activity data in logs, test fixtures, or source control.
- PostgreSQL integration tests for constraints, triggers, transaction rollback, concurrency, and isolation; SQLite tests alone are insufficient evidence for PostgreSQL behavior.

## 6. PostgreSQL implementation notes

- Use `UUID` identifiers and timezone-aware `TIMESTAMP WITH TIME ZONE` columns.
- Use `NUMERIC` for all persisted decimal quantities and results.
- Use `JSONB` for structured payloads where schema versioning and query requirements justify it.
- Add composite indexes for workspace-scoped activity queries, e.g. workspace plus event timestamp plus ID.
- Use partial unique indexes for conditional uniqueness, such as one personal workspace per owner.
- Use database constraints for local row invariants; use transactional services and, where necessary, deferred constraints/triggers for cross-row invariants.
- Evaluate PostgreSQL row-level security only after the application authorization model is tested. RLS is defense in depth, not a substitute for service-layer authorization.
- Never use ORM `create_all` for production schema changes. Use reviewed Alembic migrations.

## 7. Decisions intentionally left open

The following are not finalized by this proposal:
- Email normalization and account identity policy.
- Account status transitions and whether verification is mandatory before product use.
- Session absolute/idle lifetime, rotation policy, and concurrent-session limits.
- Password reset and verification token lifetimes.
- Email delivery provider and outbox operations.
- Activity category schemas, normalized fields, and activity revision/history model.
- Calculation failure/unsupported-coverage persistence behavior.
- Idempotency retention and exact replay contract.
- Account deletion, workspace deletion, retention, backup expiry, and export behavior.
- Household/organization ownership, membership roles, invitations, and billing.
- Audit-event retention and any abuse-detection telemetry.
- PostgreSQL hosting, backup, and recovery configuration.

## 8. Implementation gates

Do not create account, workspace, activity, or snapshot tables from this proposal yet.

Before schema implementation:
1. Finalize source-specific activity inputs, units, calculation boundaries, and validation.
2. Confirm the activity revision and recalculation history contract.
3. Review this proposal against the API contract and frontend integration contract.
4. Decide the account verification, session, token, and deletion policies needed for the first release.
5. Execute the existing factor-catalog migration and PostgreSQL-specific triggers against a real PostgreSQL test service.
6. Add PostgreSQL integration CI before relying on database-specific behavior.

After those gates, implement identity/workspace/activity/snapshot tables in explicit migrations, then repositories and application services. Expose activity routes only after authentication, CSRF, workspace authorization, and cross-tenant isolation tests pass.
