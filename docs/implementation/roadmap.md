# EcoTrack backend implementation roadmap

**Status:** Planned work breakdown  
**Scope:** JJTGG/EcoTrack.py

## Working rules

- Inspect the complete current repository before changing its structure.
- Keep the existing calculation library independently importable.
- Do not claim scientific validity for illustrative values.
- Do not change licensing files until rights and contribution history are reviewed.
- Every behavior change needs tests.
- Keep migrations explicit; never create production tables through ORM auto-create at startup.
- No secrets or real user data in fixtures, logs, or commits.

## Phase 0 — Baseline and repository hygiene

1. Capture the complete tracked file tree and default branch state.
2. Run the existing test suite in a clean environment and record actual results.
3. Inspect package metadata, workflows, dependency constraints, license history, and contribution records.
4. Identify public API compatibility risks in the existing Python package.
5. Establish formatting, linting, type-checking, and test commands.
6. Add documentation links to the root README.

**Exit:** Reproducible baseline with known test status, dependencies, repository structure, and unresolved risks.

## Phase 1 — Calculation domain and scientific data

1. Define canonical activity input schemas and units.
2. Separate factor data from calculation functions.
3. Define factor, dataset, and methodology metadata.
4. Define immutable dataset versioning.
5. Define calculation result provenance and rounding policy.
6. Remove illustrative defaults from production calculation paths.
7. Add tests for unit conversions, invalid values, boundary behavior, reproducibility, and unsupported coverage.
8. Review source licenses and attribution for every proposed factor dataset.

**Exit:** Only reviewed factors can produce production estimates; unsupported cases return explicit unavailable/unsupported states.

## Phase 2 — Backend application and persistence

1. Introduce application settings and environment validation.
2. Add FastAPI as a separate service layer.
3. Add SQLAlchemy 2.x and Psycopg 3 integration.
4. Add Alembic migrations.
5. Implement users, sessions, personal workspaces, memberships, activities, factor metadata, and calculation snapshots.
6. Implement transaction boundaries and repository/service layers.
7. Add database constraints and indexes.
8. Add live and readiness health checks.
9. Add integration tests against PostgreSQL.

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

## Initial implementation order

Do not begin with account tables or endpoints before the scientific domain model is clarified. The first code milestone is a calculation/factor audit and test baseline, followed by immutable factor and calculation contracts. The API and database depend on those contracts.