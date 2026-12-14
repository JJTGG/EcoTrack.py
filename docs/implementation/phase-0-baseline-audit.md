# Phase 0 baseline audit

**Audit date:** 2026-12-14  
**Scope:** Repository structure, dependency declarations, test/build automation, current implementation boundaries, and release risks.  
**Method:** Read-only inspection of the default branch and its latest GitHub Actions results. No application source code was changed during this audit.

## Executive result

The Python package has a functioning CI pipeline and passed its latest complete test and packaging run. The Next.js prototype also passed its latest static build and GitHub Pages deployment. These results establish a working baseline, not a production-ready platform.

The most important backend issue is a dependency declaration mismatch: `requirements.txt` lists FastAPI, but `pyproject.toml` declares no runtime dependencies. The package's normal installation therefore does not install FastAPI. The current Python package is still an in-memory calculation/tracking library; it does not yet implement the documented HTTP API, persistence, authentication, or multi-user boundaries.

## Repository inventory

The default branch is `main`.

- Package source: `ecotrack/__init__.py`, `activities.py`, `calculations.py`, `reports.py`, and `tracker.py`.
- Tests: `tests/test_activities.py`, `test_calculations.py`, `test_reports.py`, and `test_tracker.py`.
- Packaging: `pyproject.toml`, `requirements.txt`, and `requirements-dev.txt`.
- Automation: `.github/workflows/test.yml`.
- Documentation: product requirements, architecture decision, API contract, implementation roadmap, and emission-factor guidance.
- License: MIT.

The package exposes `EcoTrack` and supports transportation, energy, and dietary activity recording, with daily/weekly/monthly/all-time summaries. Activity history is held only in process memory and disappears when the process exits.

## Dependency and packaging findings

- `pyproject.toml` requires Python 3.10+, uses setuptools, and declares the optional `dev` extra with pytest.
- There is no `project.dependencies` declaration.
- `requirements.txt` contains `fastapi>=0.117.1,<1.0`, but the package build and CI installation do not consume this file.
- `requirements-dev.txt` contains pytest only.
- SQLAlchemy, Alembic, a PostgreSQL driver, and the other planned service dependencies are not yet declared.

**Risk:** installing the project with `pip install -e .` does not install FastAPI, despite FastAPI appearing in a separate requirements file. The packaging metadata must become the authoritative dependency contract before an API service is introduced.

## CI and verification

The latest run for the audited HEAD commit was successful:

- Python test matrix: Python 3.10, 3.11, 3.12, and 3.13 all passed.
- Package build: wheel and source distribution built successfully.
- Metadata validation: Twine check passed.
- Installed-wheel smoke test: isolated installation, import, tracking, and summary assertions passed.

This is GitHub Actions evidence from the repository's latest run on 2026-12-14. No claim is made that the test suite was executed locally during this audit.

## Calculation and data-integrity risks

- Default emission factors are explicitly described in source as illustrative starter values, not authoritative data.
- Factors are global constants and are not tied to a documented region, source dataset version, or effective date in calculation records.
- Energy accepts kWh only; the current dietary model records servings without a standardized mass/composition contract.
- Custom factors can be passed to calculation functions, but the activity record does not preserve a complete immutable factor snapshot or dataset version.
- Historical reproducibility, uncertainty reporting, and region-aware factor selection are not implemented.

Production-facing calculations must remain clearly labelled as estimates until their factor sources, boundaries, geography, units, dates, and uncertainty are reviewed and versioned.

## Architecture boundary

The existing package is a useful calculation-domain starting point. It is not yet the target backend service. There is no implemented HTTP API, database layer, authentication/session system, account model, or durable activity repository in the audited source tree.

The frontend integration contract and target platform architecture remain design documents, not implemented functionality.

## First implementation milestone

**Milestone 1: Establish a stable backend service foundation without changing calculation semantics.**

1. Reconcile packaging metadata and runtime dependencies; make the install contract deterministic.
2. Define validated, versioned request/response schemas for activity capture and calculation results.
3. Introduce a FastAPI application boundary while keeping calculation logic independently importable.
4. Add API-level tests for validation, error handling, and compatibility with the existing calculation functions.
5. Keep persistence, authentication, and multi-user features behind explicit subsequent milestones; do not silently combine them into the first API change.

**Exit criteria:** clean installation from declared project metadata; existing calculation tests remain green; API contract tests pass; no illustrative factor is presented as authoritative; and the Python library remains usable without starting the web service.

## Audit limitations

This audit inspected the complete tracked file tree on the default branch and the latest CI run. It did not perform a local checkout, local test execution, dependency vulnerability scan, external scientific review of factors, or deployment/security penetration test.