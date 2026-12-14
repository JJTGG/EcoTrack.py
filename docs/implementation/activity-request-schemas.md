# Canonical activity request schemas

**Status:** Implemented and tested as validation contracts  
**Module:** `ecotrack.api_schemas`

## Purpose

The API now has strict Pydantic request models for transportation, household energy, and dietary activity inputs. The models use decimal quantities, explicit units, timezone-aware event timestamps, category discrimination, and rejection of unknown fields.

These schemas are a transport-validation boundary. They do not select emission factors, calculate emissions, persist data, authenticate users, or authorize workspace access.

## Request categories

- `transportation`: supported mode and distance in kilometres.
- `energy`: supported energy source and consumption in kWh.
- `diet`: supported food type and serving quantity.

The schema accepts the existing domain categories to preserve a migration path. That does not mean their current default factors are scientifically approved. Dietary serving sizes remain undefined, and the factor values remain illustrative.

## Safety and integrity rules

- All activity timestamps require an explicit timezone offset.
- Quantities use Decimal rather than binary floating-point at the API boundary.
- Quantities cannot be negative or non-finite.
- Units are explicit and constrained by category.
- Unknown fields are rejected rather than silently discarded.
- The API client cannot submit an emissions total or choose a trusted factor identifier.

## Example

```json
{
  "category": "transportation",
  "occurred_at": "2026-12-14T09:30:00+01:00",
  "inputs": {
    "mode": "car",
    "distance": {
      "value": "12.5",
      "unit": "km"
    }
  }
}
```

## Deliberate exclusions

No activity route consumes these schemas yet. The service will not expose activity writes until durable persistence, user/workspace ownership, authorization, idempotency, and calculation provenance can be enforced.

The schemas are not a substitute for the scientific factor review required before production estimates are enabled.
