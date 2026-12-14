# ADR 0001: EcoTrack platform architecture

**Status:** Accepted as target architecture  
**Date:** 2026-12-14  
**Scope:** Backend repository and first-party web client

## Context

EcoTrack currently consists of a Python package with in-memory activity tracking and illustrative calculation factors, plus a small Next.js prototype that logs submitted form values to the browser console. The frontend is configured for static export. Neither repository currently constitutes an integrated multi-user application.

The product direction is an open-source, multi-user sustainability platform. It needs persistent user-owned records, secure authorization, reproducible calculations, and a web client that can evolve independently.

## Decision

Adopt a two-repository architecture:

1. **JJTGG/EcoTrack.py** owns the Python domain library, authoritative calculation logic, factor metadata, REST API, persistence integration, and backend tests.
2. **JJTGG/experiment01.js** owns the Next.js web client and consumes the backend through the versioned API.
3. **PostgreSQL** is the primary persistent data store.
4. The calculation domain remains usable as a Python library without requiring FastAPI, a database, or frontend dependencies.
5. The API is the application boundary. The frontend must not duplicate authoritative calculation logic or embed production emission factors.
6. Personal workspaces are the only workspace type exposed in the first release. The data model supports later workspace membership and organization capabilities.
7. The application must be self-hostable and container-compatible. Hosting provider selection is deferred until operational requirements and cost are measured.

## Selected technology direction

| Concern | Decision |
|---|---|
| Runtime | Preserve the existing supported Python floor until compatibility is tested; target Python 3.11+ for new backend work |
| API | FastAPI, versioned REST |
| Validation | Pydantic |
| Persistence | SQLAlchemy 2.x |
| Migrations | Alembic |
| Database | PostgreSQL |
| Database driver | Psycopg 3; prefer synchronous SQLAlchemy initially |
| Password hashing | Argon2id using a maintained implementation |
| Sessions | Opaque random server-side sessions; store only a hash of the session secret |
| Frontend | Existing Next.js/React application; router migration deferred |
| API contract | OpenAPI generated from the backend |
| Tests | Pytest for backend; select frontend test tooling after inspecting its complete configuration |
| Packaging | Keep the calculation library installable independently of the API service |

Dependency versions must be selected and locked during implementation after compatibility and security checks. This ADR does not pin unverified package versions.

## Request and trust boundaries

The browser is an untrusted client. All input must be validated by the API. Authentication establishes identity; authorization determines access to each workspace and record.

Prefer serving the frontend and API behind one HTTPS origin, with /api proxied to the backend. This avoids exposing bearer credentials to browser JavaScript and simplifies cookie policy. If deployment requires separate origins, document and test CORS, cookie, and CSRF configuration before release.

For cookie-based sessions:
- Cookies are Secure in production, HttpOnly, and SameSite=Lax or stricter where compatible.
- State-changing requests require CSRF protection.
- Session identifiers are high-entropy, revocable, and never logged.
- Login, registration, password reset, and verification endpoints are rate-limited.

## Backend layering

Dependency direction:

**API transport -> application services -> domain**

Infrastructure adapters (database repositories, mail delivery, external factor imports) implement interfaces used by application services. The domain calculation package must not import FastAPI, SQLAlchemy, or web-specific modules.

Routes validate transport data and delegate to application services. Services enforce authorization and transaction boundaries. Route handlers should not directly manipulate ORM models.

## Initial conceptual data model

- **users:** authentication identity and account state.
- **sessions:** hashed session token, expiry, and revocation metadata.
- **workspaces:** personal data boundary; one personal workspace per initial user.
- **workspace_memberships:** membership and role, even though only the owner role is initially exposed.
- **activities:** original input, normalized quantity/unit, category, event time, and workspace ownership.
- **factor_datasets:** dataset identity, publisher, license, source metadata, and release version.
- **emission_factors:** immutable factor records belonging to a dataset version.
- **calculation_results:** immutable result snapshot, input snapshot, factor reference/version, calculation version, units, and provenance.
- **audit_events:** limited security-relevant events without unnecessary personal activity detail.
- **verification_tokens and password_reset_tokens:** hashed, single-use, expiring tokens.

Use UUID identifiers for externally addressable records. Enforce workspace ownership in service queries and database relationships. Consider PostgreSQL row-level security only after the application authorization model is designed and tested; do not rely on RLS as a substitute for correct application authorization.

## Calculation and persistence rules

- Preserve user-entered values and store normalized values with explicit units.
- Use decimal-safe arithmetic for persisted quantities and results; define rounding policy centrally.
- Store CO2e units and gas/methodology metadata where relevant.
- A calculation result is immutable. Recalculation creates a new result linked to the same activity and records why it was generated.
- A factor version is immutable after publication.
- Historical reports use stored calculation snapshots, not today's factor values.
- Do not enable a category for production calculation until its factors and assumptions pass scientific review.

## API conventions

- Base path: /api/v1.
- JSON request and response bodies.
- ISO 8601 timestamps with timezone offsets.
- Explicit units in all quantity and result fields.
- Cursor pagination for collections.
- Consistent structured errors using Problem Details conventions.
- Idempotency keys for operations where retries could create duplicate records.
- OpenAPI is generated from the application and checked in CI for unintended contract changes.

The initial route inventory is in the [API contract](../api-contract.md).

## Frontend and deployment

The frontend currently uses Next.js static export and GitHub Pages. That is incompatible with the selected normal application runtime and server-mediated session strategy. Retire static export for the product deployment and deploy the Next.js application as a server-rendered or hybrid application.

Keep GitHub Actions for CI/CD if appropriate. The production host is not selected in this ADR. Do not choose paid infrastructure until realistic resource, email, backup, and availability requirements are measured.

## Licensing

Target AGPL-3.0-or-later for both core repositories. Do not replace the current MIT backend license until contribution history and third-party rights are reviewed. Dataset licensing and attribution remain separate.

## Consequences

### Benefits
- Clear separation between calculations, API, persistence, and presentation.
- Calculation engine remains reusable outside the web product.
- Historical results can be reproduced.
- Frontend and backend can evolve independently.
- Personal workspaces create a path to future household and organization support.

### Costs and risks
- More operational components than a local-only script.
- Authentication, email delivery, database backups, and secure deployment add operational work.
- Scientific factor sourcing may limit which categories can be enabled initially.
- Cross-origin deployment adds security and configuration complexity.

## Rejected alternatives

### Browser-only calculations and local storage
Rejected because it cannot provide reliable multi-device persistence, centralized factor versioning, or enforceable multi-user authorization.

### Python package only
Rejected as the complete product architecture because it does not provide a secure public web application or managed multi-user persistence.

### Static GitHub Pages frontend as the production app
Rejected because the chosen session and API architecture requires a server-capable application deployment.

### Monolithic frontend/backend repository
Not selected. The existing two repositories have distinct responsibilities, and a documented API boundary allows independent release cycles.

## Revisit triggers

Revisit this ADR if the calculation library cannot remain independent of the API, measured hosting constraints require another topology, security review rejects the session design, later audience requirements become first-release blockers, or licensing/data redistribution rights materially change.