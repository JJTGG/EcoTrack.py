# Factor registry and provenance model

**Status:** Implemented as an isolated domain capability; no production factor records are loaded.

## Purpose

The factor registry establishes a strict boundary between raw activity inputs and approved emissions factors. It records provenance and applicability, and it refuses silent geographic or dataset fallback.

The registry is independent of the current illustrative constants in `ecotrack/calculations.py`. Those constants are not automatically converted into approved factor records.

## Factor record

Each immutable `EmissionFactor` requires:

- Stable factor and dataset identifiers, including dataset version.
- Category and activity key.
- Decimal factor value and explicit input/output units.
- Exact geography and effective date interval.
- Scope and calculation boundary.
- Source title, publisher, HTTPS URL, retrieval date, license, and attribution.
- Explicit redistribution approval.
- Review status, with optional GWP basis, uncertainty, and assumptions.

An approved record must have redistribution permission. Zero-valued factors are permitted when the source and methodology explicitly support them.

## Resolution rules

`FactorRegistry.resolve` requires category, activity key, exact geography, and activity date.

- Only `APPROVED` records within their effective date interval are eligible.
- A factor for `GLOBAL` or another country is not silently substituted for the requested geography.
- If multiple approved datasets match, the caller must select the dataset and version explicitly.
- No match raises `FactorNotAvailableError`; ambiguity raises `AmbiguousFactorError`.

Effective intervals are half-open: `effective_from <= date < effective_until`. A missing end date means no declared end date.

## Deliberate exclusions

- No source dataset has been imported or approved.
- The registry does not calculate emissions.
- The registry does not infer geography, vehicle class, grid methodology, food taxonomy, or missing units.
- It is not yet connected to the API or persistence layer.
- The registry does not replace a scientific review or a licensing decision.

The source assessment and candidate datasets are maintained in [factor-source-assessment.md](../scientific/factor-source-assessment.md). Dataset versioning and calculation reproducibility are specified in [dataset-snapshots.md](dataset-snapshots.md).

## Verification

Unit tests cover immutable records, provenance requirements, license eligibility, exact geography, effective dates, ambiguity, duplicate identifiers, and the absence of silent fallback.
