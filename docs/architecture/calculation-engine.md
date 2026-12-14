# Deterministic calculation engine

**Status:** Initial calculation path implemented; no real-world factor datasets are approved or bundled.

## Entry point

The first domain calculation entry point is:

```python
from datetime import date
from decimal import Decimal

from ecotrack.engine import RoundingPolicy, calculate_activity

snapshot = calculate_activity(
    dataset=approved_dataset,
    category="energy",
    activity_key="grid_electricity",
    geography="NG",
    occurred_on=date(2026, 6, 1),
    quantity=Decimal("10"),
    input_unit="kWh",
    input_payload={
        "category": "energy",
        "consumption": {"value": "10", "unit": "kWh"},
    },
    snapshot_id="calculation-id",
    activity_id="activity-id",
    calculation_version="1.0.0",
    rounding_policy=RoundingPolicy("co2e-3dp-v1"),
)
```

The example is an interface illustration. `approved_dataset` must be a genuinely reviewed and licensed `FactorDataset`; the repository does not ship one.

## Calculation sequence

1. Require an approved dataset manifest.
2. Resolve exactly one approved factor for category, activity key, geography, and activity date.
3. Require exact input-unit equality.
4. Multiply the Decimal quantity by the Decimal factor value.
5. Apply an explicit, version-identifiable decimal rounding policy.
6. Create an immutable calculation snapshot with original input JSON, factor identity, dataset version and digest, result, unit, calculation version, and timestamp.

## Unit and coverage rules

- The engine does not infer or convert units.
- Vehicle-km and passenger-km remain distinct inputs.
- Electricity factors must already represent the requested grid region and methodology.
- Missing geography, unsupported activity, or out-of-period factors raise an explicit unavailable-factor error.
- It never substitutes a global or neighboring-region factor.
- Legacy float-based calculation functions remain available for compatibility but are not called by this engine.

## Rounding

`RoundingPolicy` requires a stable policy identifier, decimal precision from 0 through 12, and an explicit Decimal rounding mode. The default mode is `ROUND_HALF_EVEN` at three decimal places. The snapshot records the full descriptor, not merely the number of decimal places.

Changing the policy requires a new policy identifier/version. Historical snapshots retain the policy used at calculation time.

## Deliberate limitations

- No external factor dataset has been approved or loaded.
- No unit-conversion library or category-specific physical model exists.
- No API route calls this engine.
- No database stores the resulting snapshots yet.
- No aggregate/reporting logic is implemented on top of these snapshots.

The calculation path is therefore testable as a domain capability, not yet a production carbon-accounting service.
