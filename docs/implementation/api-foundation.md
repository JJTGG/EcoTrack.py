# Backend API foundation

**Status:** Implemented initial service boundary  
**Version:** 0.1.0

## Scope

The backend now exposes a FastAPI application factory in `ecotrack.api:create_app` and a module-level ASGI application in `ecotrack.api:app`.

The API is an optional package extra. Install it with:

```bash
python -m pip install -e ".[api]"
```

Run locally with an ASGI server after installing the API extra:

```bash
uvicorn ecotrack.api:app --reload
```

The core `ecotrack` package remains independently importable without importing FastAPI.

## Implemented routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Current readiness; no external dependencies exist yet |
| GET | `/openapi.json` | FastAPI-generated OpenAPI document |

## Deliberate exclusions

No activity-write endpoint is exposed yet. The existing tracker stores data only in process memory and has no user or workspace isolation. Exposing it through a global API object would create cross-user data leakage and false persistence expectations.

Activity endpoints must wait until durable repositories, account/workspace authorization, and transaction boundaries are implemented. The existing calculation functions remain the domain calculation source. The new [factor registry](../architecture/factor-registry.md) is not connected to these functions and contains no approved records.

The readiness endpoint currently checks only that the application responds. It must include database and other critical dependency checks when those dependencies are introduced.

## Verification

API tests use HTTPX's asynchronous client with ASGITransport and verify both health routes plus OpenAPI path registration. Pydantic request-schema tests cover category discrimination, explicit units, decimal validation, timezone offsets, unsupported values, and rejection of unknown fields. CI installs the `api` and `dev` extras before running the test suite.
