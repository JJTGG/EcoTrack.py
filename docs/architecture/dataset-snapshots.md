# Immutable factor datasets and calculation snapshots

**Status:** Domain contracts implemented; persistence and calculation integration are not implemented.

## Dataset manifest

`FactorDataset` represents one immutable, attributable version of a coherent factor dataset. It records the publisher, source URL, publication and retrieval dates, license, attribution, redistribution approval, methodology notes, review state, and its factor records.

Construction enforces:

- Non-empty dataset identity, version, source, and license metadata.
- HTTPS source URLs and explicit retrieval date.
- Every factor belongs to the manifest's exact dataset ID and version.
- Unique factor IDs within the version.
- An approved dataset requires explicit redistribution permission and every included factor to be approved.

A SHA-256 digest is calculated from canonical, sorted manifest and factor content. The digest intentionally excludes the dataset review status: changing a review decision does not change the underlying source content. Any content or metadata correction changes the digest and must be published as a new dataset version.

The digest is an integrity fingerprint, not a digital signature or proof that the publisher authored the content.

## Calculation snapshot

`CalculationSnapshot` records the exact calculation inputs and selected factor provenance:

- Snapshot and activity identifiers.
- Calculation implementation version.
- Canonical JSON of the original input payload and its SHA-256 digest.
- Factor ID, factor value, and input unit.
- Dataset ID, version, and content digest.
- Result value and output unit.
- Explicit rounding-policy identifier.
- Timezone-aware calculation timestamp.

Snapshot creation requires an approved dataset, an approved factor that belongs to that exact dataset version, and a result unit matching the factor output unit. It refuses non-JSON and non-finite input values. Input dictionaries are canonicalized so key ordering does not alter the digest.

The input payload is stored as canonical JSON text rather than a mutable nested dictionary. The `input_payload` property returns a newly decoded copy.

## Reproducibility contract

A future persisted calculation must retain:

1. Original activity input as submitted, without silently rewriting it.
2. Calculation implementation/version identifier.
3. Exact factor ID and exact factor value used.
4. Dataset ID, version, and content digest.
5. Result numeric value, unit, and rounding-policy identifier.
6. Calculation timestamp and activity timestamp/timezone.

A later dataset correction or new factor release must never mutate an existing snapshot. Recalculation creates a new snapshot linked to the same activity or to an explicit recalculation event.

## Important limitations

- No approved real-world factor datasets are bundled.
- No calculation function currently creates these snapshots.
- No database persistence, foreign keys, append-only enforcement, or migration exists yet.
- The hash is not a signature and does not provide tamper evidence if an attacker can rewrite both content and digest in storage.
- The rounding policy is captured as an identifier. The initial Decimal-based rounding implementation and explicit precision/mode contract are now available in [calculation-engine.md](calculation-engine.md).
- Factor eligibility against the activity's effective date must be performed by the resolution service before snapshot creation.

## Verification

Tests cover stable and changing dataset digests, dataset/factor version consistency, approval and license gates, canonical input hashing, snapshot immutability, timestamp validation, factor/dataset matching, and unit consistency.
