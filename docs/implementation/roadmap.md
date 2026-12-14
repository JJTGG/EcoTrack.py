# EcoTrack backend implementation roadmap

**Status:** In progress  
**Scope:** JJTGG/EcoTrack.py

## Verified implementation status — 2026-12-14

- Phase 0 baseline audit and repository documentation are committed.
- Package metadata now declares the optional API and development extras. The API remains optional so the calculation library can be installed independently.
- A FastAPI application factory and liveness/readiness endpoints are implemented. No activity-write or account endpoints are exposed.
- Provisional Pydantic activity request schemas are implemented with Decimal quantities, explicit units, timezone-aware timestamps, and food mass inputs.
- An immutable factor registry is implemented. It requires source and license provenance, approval status, effective dates, exact geography, and explicit dataset selection. It never silently falls back to another region.
- Immutable factor dataset manifests, canonical content fingerprints, calculation snapshots, and a Decimal-based deterministic calculation engine are implemented. The engine rejects unapproved datasets, unsupported geography, invalid effective dates, and implicit unit conversion.
- Candidate factor sources and their methodological/licensing limitations are documented. No external factor dataset or factor record has been approved or imported.
- Latest verified GitHub Actions run: 119 tests passed on each Python 3.10–3.13 matrix job; package build and installed-wheel smoke test passed. Wheel/source builds, package metadata validation, installed-wheel smoke test, and dependency checks passed.
- The frontend repository rename to `JJTGG/EcoTrack.js` is confirmed. Its post-rename static build and GitHub Pages deployment jobs passed.
- A proposed personal-data/workspace schema document defines identity, sessions, personal workspaces, memberships, activity ownership, immutable calculation snapshots, idempotency, and security controls. It is design documentation only; no account/activity tables or endpoints were added.
- A proposed activity input contract now documents transportation measurement bases, electricity/fuel context, food taxonomy and mass, event-versus-interval time semantics, and calculation provenance. It does not approve any factor source or finalize the public API.

The factor registry and request schemas are provisional domain foundations. They are not yet connected to calculation, persistence, or API activity routes.

## Working rules

- Keep the existing calculation library independently importable.
- Do not claim scientific validity for illustrative values.
- Do not change licensing files until rights and contribution history are reviewed.
- Every behavior change needs tests.
- Keep migrations explicit; never create production tables through ORM auto-create at startup.
- No secrets or real user data in fixtures, logs, or commits.
- Never silently substitute an unrelated region's emission factor.
- Preserve the original activity input and every calculation's factor/dataset provenance.

## Phase 0 — Baseline and repository hygiene

1. Capture the complete current repository tree and default branch state.
2. Record test, package-build, and frontend deployment results.
3. Inspect package metadata, workflows, dependency constraints, license history, and contribution records.
4. Identify public API compatibility risks in the existing Python package.
5. Establish formatting, linting, type-checking, and test commands.
6. Add documentation links to the root READMEs.

**Progress:** Baseline audit and docs are committed. Full license/contributor-history review and formal formatting/lint/type-check tooling remain open.

**Exit:** Reproducible baseline with known test status, dependencies, repository structure, and unresolved risks.

## Phase 1 — Calculation domain and scientific data

1. Define provisional activity input schemas and units.
2. Separate factor metadata from calculation functions.
3. Define factor provenance, approval, geography, and effective-date selection.
4. Define immutable dataset versioning and dataset-level metadata.
5. Define calculation result provenance, precision, and rounding policy.
6. Refine transport inputs to distinguish vehicle class, fuel/powertrain, vehicle-km, and passenger-km.
7. Refine electricity inputs to distinguish grid region, reference period, location-based/market-based method, and scope.
8. Use food product identity and mass rather than undefined servings or diet-pattern labels.
9. Independently review source licenses and attribution for every proposed factor dataset.
10. Remove illustrative defaults from production calculation paths.
11. Add tests for unit conversions, invalid values, boundary behavior, reproducibility, and unsupported coverage.

**Implemented:** Provisional request schemas, factor record validation, exact-geography registry resolution, and candidate-source assessment.

**Implemented:** Immutable dataset manifests with canonical SHA-256 content fingerprints and calculation snapshot records preserving canonical inputs, exact factor/dataset identity, result units, calculation version, and rounding-policy identifier.

**Implemented:** Initial deterministic calculation engine resolves an approved factor by exact geography and activity date, rejects implicit unit conversion, calculates with Decimal arithmetic, applies an explicit rounding policy, and creates an immutable provenance snapshot.

**Documented:** Proposed category-specific activity input requirements and unresolved scientific/API decisions are in [the activity input contract](../scientific/activity-input-contract.md). The proposal deliberately does not claim that any category is ready for production.

**Outstanding:** Refined source-specific schemas, factor-source approvals, source-specific calculation models and unit conversions, API integration, and persistence of immutable snapshots.

**Exit:** Only reviewed factors can produce production estimates; unsupported cases return explicit unavailable/unsupported states.

## Phase 2 — Backend application and persistence

1. Introduce application settings and environment validation.
2. Keep the FastAPI service layer separate from the calculation library.
3. Add SQLAlchemy 2.x and Psycopg 3 integration.
4. Add Alembic migrations.
5. Implement users, opaque sessions, personal workspaces, memberships, activities, factor metadata, and calculation snapshots only after the design gates are met.
6. Implement transaction boundaries and repository/service layers.
7. Add database constraints and indexes.
8. Extend readiness checks to verify critical dependencies.
9. Add integration tests against PostgreSQL.

**Implemented:** FastAPI application factory and process-only health endpoints.

**Implemented:** Optional SQLAlchemy 2.x/Psycopg 3 dependencies, engine/session factory, factor dataset and factor ORM models, transactional insert/load repository with digest verification, and initial Alembic migration. SQLite tests cover persistence round-trips and migration application. PostgreSQL-only immutability and approval triggers are included in the migration.

**Outstanding:** Run migrations and integration tests against a real PostgreSQL instance; persist calculation snapshots; connect readiness to configured database health. The current migration test exercises SQLite upgrade/downgrade; PostgreSQL trigger behavior has not yet been executed against a live PostgreSQL server. Account/workspace/activity schema remains gated by the scientific input contract, activity revision semantics, and identity/security policy decisions.

**Exit:** API can persist and retrieve authorized user data, with migrations and repeatable tests.

## Phase 3 — Authentication and authorization

1. Implement Argon2id password hashing.
2. Implement opaque server-side sessions and revocation.
3. Implement email verification and password reset with hashed, expiring, single-use tokens.
4. Implement CSRF protection for cookie-authenticated mutations.
5. Add rate limits and generic responses for enumeration-sensitive flows.
6. Add ownership and cross-workspace authorization tests.
7. Add account export and deletion behavior.

**Exit:** Security-critical identity and data-isolation paths pass automated tests and review.

## Phase 4 — API and reporting

1. Implement the v1 routes from the API contract.
2. Add pagination, date filters, idempotency, and structured errors.
3. Implement summary, category, and trend reports with explicit timezone semantics.
4. Implement JSON and CSV export.
5. Generate and validate OpenAPI.
6. Add contract and authorization tests.

**Exit:** First-release API workflows are documented and tested.

## Phase 5 — Release hardening

1. Add dependency and secret scanning to CI.
2. Add structured, privacy-conscious logging.
3. Document backup and restore procedures.
4. Test migration recovery strategy.
5. Add container and self-hosting configuration.
6. Perform security and privacy review.
7. Verify license and dataset attribution.
8. Prepare backend operations documentation.

**Exit:** Backend is ready to support a controlled public beta.

## Next implementation order

1. Review the activity input proposal and choose the first-release category/method scope.
2. Review candidate factor sources category by category; approve only records that pass scientific, geographic, methodology, and licensing checks.
3. Finalize source-specific activity schemas, units, conversions, boundaries, event/interval semantics, and unsupported-coverage behavior.
4. Review the [personal data and workspace schema proposal](../architecture/personal-data-model.md) against the API and frontend contracts; resolve identity, session, activity revision, idempotency, and deletion policies.
5. Execute the existing factor-catalog migration and PostgreSQL-specific triggers against a real PostgreSQL test service; add PostgreSQL integration CI.
6. Only after gates 1–5, implement explicit identity, workspace, activity, and immutable snapshot migrations.
7. Add repository/application-service transaction layers and PostgreSQL integration tests.
8. Implement authentication, CSRF, and workspace authorization before exposing user activity endpoints.

The health-only API scaffold does not authorize bypassing this order. The activity-input and personal-data documents are proposals, not implemented or approved contracts. Do not create account/activity tables or expose activity endpoints while the named prerequisites remain unresolved.
