# EcoTrack API contract — initial route inventory

**Status:** Target contract for implementation planning  
**API version:** v1  
**Base path:** /api/v1  
**Format:** JSON over HTTPS

This document defines the first-party API surface to implement. It is not evidence that these routes currently exist. The generated OpenAPI document and tested implementation become authoritative once the API is built.

## Operational health endpoints

These endpoints are outside the versioned `/api/v1` business API so infrastructure can probe the process without depending on account or activity routes.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Service readiness; currently process-only until external dependencies are introduced |

The initial FastAPI boundary implements these two routes. Readiness must include database and other critical dependency checks once those dependencies exist.

## Conventions

- Use UUIDs for externally addressable resource identifiers.
- Use ISO 8601 timestamps with explicit offsets.
- Include units in all quantity and emissions fields.
- Return structured errors using Problem Details conventions.
- Use cursor pagination for collections.
- Require an authenticated session for personal data.
- Enforce workspace authorization on every resource operation.
- Never trust a workspace or user identifier supplied by the client without checking membership.
- Use idempotency keys on activity creation and other retry-sensitive writes.
- Never expose passwords, raw session tokens, reset tokens, or verification tokens in responses or logs.

## Authentication

| Method | Path | Purpose | Access |
|---|---|---|---|
| POST | /auth/register | Create account and personal workspace | Public, rate-limited |
| POST | /auth/login | Authenticate and establish session | Public, rate-limited |
| POST | /auth/logout | Revoke current session | Authenticated |
| GET | /auth/session | Return current account/session state | Authenticated |
| POST | /auth/verify-email | Consume email verification token | Public, single-use token |
| POST | /auth/password/forgot | Start password recovery | Public, rate-limited |
| POST | /auth/password/reset | Consume reset token and set password | Public, single-use token |

Registration and password recovery responses should avoid account-enumeration leaks. Verification and reset tokens must be high entropy, stored hashed, expire, and be single-use.

## Profile and workspace

| Method | Path | Purpose |
|---|---|---|
| GET | /me | Read current user profile |
| PATCH | /me | Update allowed profile and regional preferences |
| GET | /workspaces/current | Read the user's personal workspace |

The first release does not expose workspace invitations, organization creation, or membership administration.

## Activities

| Method | Path | Purpose |
|---|---|---|
| POST | /activities | Create an activity and its initial calculation when supported |
| GET | /activities | List current workspace activities |
| GET | /activities/{activity_id} | Read one authorized activity and calculation details |
| PATCH | /activities/{activity_id} | Update activity input; record a new calculation snapshot if recalculated |
| DELETE | /activities/{activity_id} | Delete an activity under published retention rules |

List filters should include category, start date, end date, and cursor. Date filters refer to the activity event time for reporting.

An activity response distinguishes original user input, normalized input and units, event timestamp, calculation status, latest result, and factor/calculation provenance.

## Calculations and factors

| Method | Path | Purpose | Access |
|---|---|---|---|
| GET | /activities/{activity_id}/calculations | List calculation snapshots | Authenticated, authorized |
| GET | /calculations/{calculation_id} | Read a calculation snapshot | Authenticated, authorized |
| GET | /factors/categories | List supported categories and coverage status | Public |
| GET | /factors/datasets | List published dataset metadata | Public |
| GET | /factors/datasets/{dataset_id} | Read dataset provenance and license | Public |

Do not expose an unrestricted endpoint that lets clients select arbitrary factor identifiers to produce apparently authoritative results. Factor selection is a backend policy decision based on category, geography, date, and dataset coverage.

## Reports

| Method | Path | Purpose |
|---|---|---|
| GET | /reports/summary | Summarize a requested period |
| GET | /reports/categories | Category totals for a requested period |
| GET | /reports/trends | Time-series history |

Report requests define start and end dates and a timezone. The backend validates the maximum range and uses consistent half-open time intervals to avoid boundary double counting.

## Export and account lifecycle

| Method | Path | Purpose |
|---|---|---|
| POST | /exports | Request an export |
| GET | /exports/{export_id} | Check export status and retrieve authorized result |
| DELETE | /me | Initiate account deletion |

For a small initial deployment, export generation may be synchronous with strict size limits. Use an asynchronous job only when measured workload justifies it. Export links must be short-lived and private.

Account deletion must define effects on workspace records, calculation snapshots, security audit records, and backups. Publish retention behavior before enabling deletion in production.

## Common response conventions

- 201: successful resource creation.
- 401: missing, invalid, expired, or revoked session.
- 403: authenticated user lacks permission.
- 404: resource does not exist or is intentionally concealed to avoid cross-account enumeration.
- 409: conflicting state or reuse of an idempotency key with a different request body.
- 422: validation failure with field-level details.
- 429: rate limit exceeded, with retry guidance where appropriate.

Do not leak stack traces or internal database messages.

## Example activity creation shape

Illustrative contract only; exact category schemas must be defined alongside the scientific input model.

    {
      "category": "transportation",
      "occurred_at": "2026-12-14T08:30:00+01:00",
      "inputs": {
        "mode": "car",
        "distance": {
          "value": "12.5",
          "unit": "km"
        }
      }
    }

The server determines whether an eligible factor exists. The client must not submit a trusted emissions total or dictate a factor version.

## Example calculation response shape

    {
      "id": "calculation-uuid",
      "status": "estimated",
      "emissions": {
        "value": "2.400",
        "unit": "kg_co2e"
      },
      "factor": {
        "id": "factor-uuid",
        "dataset_id": "dataset-uuid",
        "dataset_version": "2026.1"
      },
      "calculation_version": "1"
    }

The example is structural only. Placeholder identifiers and values are not real factors or production output. A real response must contain actual provenance and must not invent a methodology URL.

## OpenAPI and compatibility

- Generate OpenAPI from the implementation.
- Commit a reviewed OpenAPI snapshot when the API is introduced.
- Add contract tests for critical schemas.
- Treat removal or semantic change of a public field as breaking.
- Prefer additive optional fields for compatible evolution.
- Keep API versioning separate from calculation-engine and factor-dataset versions.