# EcoTrack product requirements

**Version:** 1.0  
**Status:** Engineering baseline; target requirements, not a claim of implementation  
**Product:** Open-source, multi-user sustainability platform  
**Initial audience:** Individuals  
**Long-term audiences:** Households, organizations, and independent developers

## 1. Product definition

EcoTrack helps people record everyday activities and understand estimated greenhouse-gas emissions associated with those activities. It combines a transparent calculation engine, persistent activity history, explainable reports, and user-controlled data.

The initial release is an individual-focused product. The architecture must leave a credible path to household and organizational workspaces without implementing those capabilities prematurely.

## 2. Product principles

1. Scientific integrity: estimates must be traceable to documented methods and sources.
2. User control: personal activity data is private and exportable.
3. Reproducibility: historical results must be explainable using the exact inputs, factor version, and calculation version used.
4. Open source: core software must be inspectable, modifiable, and self-hostable.
5. Global-first: region and unit differences are modeled explicitly; missing coverage is disclosed.
6. Security by design: authorization, data isolation, and safe defaults are foundational.
7. Incremental delivery: release a narrow, dependable product before expanding its audience or feature set.

## 3. Users and scope

### First release: individuals

A user can create an account, configure regional preferences, record supported activities, inspect estimates, review history, and export or delete their data.

### Later audiences

- Households with shared workspaces and explicit membership permissions.
- Organizations with administrative controls and aggregated reporting.
- Developers integrating through a documented API and SDKs.

These later audiences influence architecture but are not first-release commitments.

## 4. Initial activity categories

The existing prototype covers transportation, household energy, and dietary choices. These categories are candidates for the first release, not automatically approved calculation methods.

| Category | Minimum input concepts | Scientific concern |
|---|---|---|
| Transportation | Mode, distance, date, relevant vehicle attributes | Vehicle class, occupancy, fuel or energy source, regional factors |
| Household energy | Source, quantity, unit, date, applicable region | Grid mix, fuel-specific factors, conversion boundaries |
| Food | Defined food category, quantity, unit, date | Serving weights, production boundaries, sourcing and preparation assumptions |

Generic diet labels such as vegan or omnivore are insufficient inputs for food-level emissions calculations.

## 5. Functional requirements

### Accounts and sessions

- Registration, sign-in, sign-out, email verification, and password recovery.
- Secure session lifecycle, expiry, and revocation.
- User profile and regional preferences.
- Account export and deletion.
- No credential or session-token exposure in frontend storage or logs.

### Activity records

- Create, read, update, and delete a user's own activity records.
- Validate inputs on the server.
- Preserve original user inputs and normalized values.
- Support pagination and date-range filtering.
- Prevent access across user/workspace boundaries.

### Calculations

- The backend calculation domain is authoritative.
- Each result identifies its factor and dataset version, calculation version, units, inputs, and methodology.
- Results are reproducible.
- Factor updates do not silently rewrite historical calculations.
- Unsupported or unavailable factor coverage is reported honestly.

### Reports

- Daily, weekly, monthly, and custom date-range summaries.
- Category breakdowns and activity-level details.
- Explicit timezone and reporting-period semantics.
- No claims of scientific certainty beyond the underlying data.

### Data portability

- Export personal activity and calculation records in JSON and CSV.
- Include units, timestamps, factor provenance, and calculation metadata.
- Account deletion must follow a published retention policy, including treatment of backups.

## 6. Scientific integrity

Every production factor must carry, where applicable:

- Stable factor identifier and version.
- Activity/category definition.
- Numeric value and unit.
- Geography and reference period.
- Source organization, title, URL, publication date, and retrieval date.
- System boundary and methodology.
- Assumptions and uncertainty information.
- Dataset license and attribution obligations.

Published factor releases are immutable. Corrections or updates create a new version. Historical calculation snapshots retain the original factor version.

If a region or activity lacks defensible coverage, the product must say so. It must not silently substitute an unrelated regional factor or fabricate a value.

A factor dataset is not automatically open data because the application is open-source. Verify redistribution and attribution rights before bundling any dataset.

## 7. Privacy and security

- Collect only information necessary for product functionality.
- Avoid precise location collection in the first release.
- Enforce authorization for every protected object.
- Isolate personal workspace data at application and database-query boundaries.
- Use secure password hashing and revocable server-side sessions.
- Protect cookie-authenticated mutations against CSRF.
- Apply rate limits to authentication and abuse-sensitive endpoints.
- Keep secrets out of source control and logs.
- Provide export, correction, and deletion workflows.
- Publish privacy and retention policies before public multi-user operation.

Public source code does not make user records public.

## 8. First-release exclusions

- Native mobile applications.
- Social feeds, public profiles, or leaderboards.
- AI-generated sustainability advice.
- Carbon offset sales or carbon-credit trading.
- Regulatory carbon-accounting certification.
- Household and organization administration.
- Public third-party API credentials.
- Smart-device integrations.

## 9. First public-beta acceptance criteria

1. Users can register and authenticate securely.
2. Users can create, edit, view, and delete their own activities.
3. Cross-user access attempts are denied and tested.
4. Every enabled calculation is based on reviewed, documented factor data.
5. Calculation inputs, factor versions, and methodology are inspectable.
6. Historical results remain reproducible after factor updates.
7. Reports use explicit timezone and period semantics.
8. Users can export and delete their personal data.
9. Critical backend and frontend workflows have automated tests.
10. Self-hosting instructions work from a clean environment.
11. Backup restoration has been tested.
12. Security, privacy, licensing, and dataset attribution reviews are complete.

## 10. Licensing direction

The selected target for both core repositories is **AGPL-3.0-or-later**. The backend currently contains an MIT license and the frontend currently has no declared license. This is a planned migration, not a completed repository state.

Before changing existing license files, review repository history, contributor ownership, and third-party code/data rights. Dataset licenses remain separate from the software license.

## 11. Change control

Changes to product scope, security boundaries, scientific claims, data retention, or public API compatibility require documentation updates. Record material architectural choices as ADRs and keep implementation status distinct from target design.