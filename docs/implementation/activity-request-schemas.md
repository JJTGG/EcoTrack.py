# Canonical activity request schemas

**Status:** Provisional validation contracts; not yet exposed through an activity endpoint  
**Module:** `ecotrack.api_schemas`

## Purpose

The API now has strict Pydantic request models for transportation, household energy, and dietary activity inputs. The models use decimal quantities, explicit units, timezone-aware event timestamps, category discrimination, and rejection of unknown fields.

These schemas are a transport-validation boundary. They do not select emission factors, calculate emissions, persist data, authenticate users, or authorize workspace access.

## Request categories

- `transportation`: supported mode and distance in kilometres.
- `energy`: supported energy source and consumption in kWh.
- `diet`: a named food product and explicit mass in grams or kilograms.

The request models are provisional and must be refined alongside reviewed factor datasets. The dietary schema intentionally records a food product and mass rather than a serving or broad diet pattern. Current legacy calculation factors remain illustrative and are not suitable for production estimates.

## Safety and integrity rules

- All activity timestamps require an explicit timezone offset.
- Quantities use Decimal rather than binary floating-point at the API boundary.
- Dietary inputs require a named food product and mass; broad labels such as omnivore, vegetarian, and vegan are rejected.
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
