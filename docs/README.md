# EcoTrack documentation

This directory contains the canonical product, platform, API, and delivery documentation for the backend and calculation platform.

## Start here

- [Product requirements](product/requirements.md): product definition, users, functional scope, scientific integrity, privacy, and release criteria.
- [ADR 0001: Platform architecture](architecture/decisions/0001-platform-architecture.md): selected target architecture and technology decisions.
- [Initial API contract](architecture/api-contract.md): versioned REST route inventory and common conventions.
- [Activity input contract](scientific/activity-input-contract.md): proposed category-specific measurement, unit, geography, time, and calculation requirements; not yet a finalized public API.
- [Personal data and workspace schema proposal](architecture/personal-data-model.md): proposed identity, session, workspace, activity, and immutable calculation data model; explicitly gated from implementation.
- [Backend implementation roadmap](implementation/roadmap.md): phases, dependencies, and exit criteria.
- [Phase 0 baseline audit](implementation/phase-0-baseline-audit.md): verified repository inventory, CI results, dependency gaps, and the first implementation milestone.

## Documentation ownership

This repository owns the canonical product requirements, calculation methodology, API contract, and platform architecture decisions. The frontend repository owns client-specific architecture and integration documentation.

These documents describe target behavior unless explicitly marked as implemented. Update affected ADRs and contracts when a decision changes.

## Status vocabulary

- **Current:** verified in the repository or running system.
- **Target:** selected direction not necessarily implemented.
- **Proposed:** under evaluation.
- **Blocked:** cannot proceed until a named prerequisite is satisfied.
