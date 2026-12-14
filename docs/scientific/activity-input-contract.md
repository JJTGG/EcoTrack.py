# Activity input contract — scientific and API design

**Status:** Proposed domain contract; not a finalized public API  
**Scope:** Transportation, household energy, and food  
**Dependency:** Individual factor-source review and category-specific calculation methods

## 1. Purpose and boundary

This document defines what EcoTrack must know before an activity can produce a defensible estimate. It separates:
- the user's observation (what happened and what they know);
- normalized calculation inputs (the quantity and basis the method actually requires);
- factor-selection context (geography, period, scope, and methodology);
- the immutable calculation snapshot (the exact values and factor used).

A valid request shape does not imply that a scientifically eligible factor exists. The backend must return an explicit unsupported/unavailable state when it cannot resolve a reviewed factor for the exact input context.

The current Pydantic request models are provisional transport examples. The legacy calculation constants remain illustrative and must not be used as production defaults.

## 2. Shared activity envelope

The future API should use a versioned, category-discriminated payload. The following envelope is a design direction, not a committed wire schema:

- `category`: stable controlled identifier.
- `input_schema_version`: version of the category-specific input contract.
- `occurred_at`: timezone-aware instant for point-in-time activities; do not force interval consumption into a fabricated instant.
- `period_start` and `period_end`: timezone-aware or date boundaries for measured consumption across a period, where applicable.
- `geography`: explicit region/grid identifier when required by the method; do not infer precise location.
- `inputs`: category-specific structured observation.

Use decimal strings or JSON numbers parsed into Decimal without binary-float arithmetic. Preserve the exact accepted original input and the normalized representation used for calculation. Reject unknown fields in each versioned schema.

The server controls factor selection. Clients must not submit trusted emissions totals, factor values, factor identifiers, or dataset versions as instructions for the calculation engine.

## 3. Transportation

### Required conceptual dimensions

A defensible transportation record may require:

- Mode and vehicle class (for example, passenger car, motorcycle, bus, rail).
- Fuel or powertrain (for example, petrol, diesel, hybrid, battery-electric), where the chosen method needs it.
- Distance value and unit.
- Distance basis: `vehicle_km` or `passenger_km`.
- Occupancy or passenger count when converting vehicle activity into a per-passenger estimate.
- Geography and activity date/reference period.
- Optional measured fuel or electricity consumption when a fuel-based method is used.

### Critical distinctions

- Vehicle-km and passenger-km are different denominators. Never apply one factor to the other.
- A vehicle-level factor cannot be assigned to an individual passenger without an allocation rule.
- Occupancy must not be silently assumed. If the selected source embeds an occupancy assumption, disclose and preserve it in factor metadata.
- Distance alone is insufficient for fuel-based factors unless a separate, declared vehicle-efficiency model converts distance to fuel consumption. Such a model introduces its own assumptions and uncertainty.
- Public transport factors may be passenger-km-based and can differ by mode, vehicle technology, geography, and load factor.
- Walking and cycling must not be assigned a zero lifecycle footprint without a defined boundary. A zero in a tailpipe-only model is not a zero lifecycle estimate.

### Proposed method selection

Prefer a source-matched activity basis:
1. Use measured fuel/energy consumption when the source factor is fuel/energy-based.
2. Use passenger-km when the source publishes passenger transport factors.
3. Use vehicle-km only with vehicle-level factors and an explicit allocation rule if the product reports a personal share.
4. Do not infer missing vehicle efficiency or occupancy without an approved, versioned model.

### Unresolved before final schema

- First-release vehicle and public-transport taxonomy.
- Whether private-car entry is distance-based, fuel-based, or supports both.
- Occupancy capture and allocation behavior.
- Treatment of electric vehicles and charging losses.
- Whether cycling/walking are excluded, shown as zero operational emissions, or estimated under a broader lifecycle boundary.
- Regional and source-specific coverage.

## 4. Household energy

### Electricity

A defensible electricity record needs:
- Energy quantity and unit (normally kWh).
- Grid region or country/jurisdiction appropriate to the factor.
- Consumption reference period.
- Accounting method, at minimum distinguishing location-based from market-based where relevant.
- Explicit emissions boundary and factor type (for example, generation-only versus consumption-adjusted/lifecycle).
- Optional supplier/contract evidence only if a market-based method is actually supported.

Do not assume a country-level factor is interchangeable with a state, utility, or grid-region factor. Do not mix generation-only CO2 with lifecycle CO2e. Do not silently apply a current factor to a historical reporting period if the dataset defines a different reference period.

### Fuels and other energy carriers

A fuel record needs:
- Explicit fuel identity, not aliases such as `gas` that could mean different products.
- Measured quantity and unit appropriate to the source (mass, volume, or energy).
- Gross/net calorific-value basis where conversion depends on it.
- Geography, reference period, and direct/indirect or lifecycle boundary.
- Metered consumption versus estimated quantity indicator where relevant.

Do not force every fuel into kWh unless a documented conversion basis is available and preserved.

### On-site generation and renewable claims

Solar generation, grid import, self-consumption, export, storage charging, and renewable certificates are not interchangeable activity types. A zero factor for a label such as `solar` is not a scientifically sufficient model. Model the measured energy flow and accounting boundary first; only then select a compatible factor.

### Unresolved before final schema

- First-release energy carrier list.
- Grid geography granularity and historical reference periods.
- Location-based/market-based availability and evidence requirements.
- Whether the first release covers only electricity or also stationary fuels.
- Metered versus estimated consumption semantics.
- Treatment of on-site generation, storage, exports, and certificates.

## 5. Food

### Required conceptual dimensions

A food record needs:
- A controlled food-product identity or taxonomy mapping.
- Measured edible mass and unit, normalized to a canonical mass unit.
- Product state/form where it materially changes the source match (for example, raw versus processed; dry versus prepared).
- Geography or production-origin context only where the selected source and method require it.
- Activity date or reference period where relevant.
- A clearly stated lifecycle boundary and functional unit in the selected factor.

### Critical distinctions

- A food factor per kilogram cannot be applied directly to an undefined serving.
- Free-text labels such as `beef`, `dairy`, or `fish` may be too broad to map safely to a source record. A controlled taxonomy and explicit mapping review are required.
- Raw, cooked, dried, processed, and prepared product masses are not necessarily interchangeable.
- Food waste, packaging, cooking energy, and transport may be inside or outside the source boundary. Do not add them again if the selected lifecycle factor already includes them.
- Diet patterns such as vegan or vegetarian are not individual food activities and must not be accepted as food-product identifiers.

### Unresolved before final schema

- Food taxonomy and level of granularity.
- Whether mass means purchased, edible, or consumed mass.
- Treatment of cooked/prepared foods and recipes.
- Geography and production-origin requirements.
- Whether food waste and preparation energy are separate activity categories.
- Source-specific mapping and redistribution rights for food datasets.

## 6. Time and reporting semantics

Point activities and interval consumption must be represented differently.

- Transportation journeys and individual food-consumption events may use `occurred_at`.
- Electricity bills and other period-metered energy should use a start/end interval and the timezone or calendar convention used by the meter/report.
- Never represent a monthly quantity as if it occurred at midnight on the last day of the month.
- Use half-open intervals `[start, end)` for report aggregation to avoid double counting.
- Preserve source reference periods separately from the user's activity period. The factor's validity window and the user's measurement period answer different questions.
- Store timestamps with timezone offsets and normalize consistently for querying; retain the original offset/context if required for faithful display.

## 7. Calculation and provenance requirements

Every successful calculation must preserve:
- Original accepted input and normalized calculation input.
- Input schema version and normalization version.
- Activity measurement basis and units.
- Factor record ID and exact dataset record/version.
- Factor value, input/output units, geography, effective period, scope, and boundary.
- Dataset content digest and source/license attribution.
- Calculation engine version and complete rounding-policy descriptor.
- Result value/unit and calculation timestamp.
- Explicit assumptions or conversions applied.

Any conversion or allocation must be an explicit, versioned operation. No hidden unit conversion, geography fallback, occupancy default, serving-size assumption, or lifecycle-boundary substitution is permitted.

A recalculation creates a new immutable snapshot. It must not overwrite the prior result. The activity revision/history design must make it possible to identify exactly which input revision each snapshot evaluated.

## 8. Current implementation gap

The current `ecotrack/api_schemas.py` models are provisional:
- Transportation has mode and km distance but no vehicle class, fuel/powertrain, distance basis, or occupancy.
- Energy has a source and kWh but no grid region, period, accounting method, or clear fuel quantity basis.
- Food has mass, but `food_item` is free text and does not yet map to a controlled source-specific taxonomy.
- The shared timestamp field cannot represent period-metered consumption accurately.

The current `ecotrack/calculations.py` constants are illustrative. They are not approved factor data and must not be connected to production activity routes.

## 9. Implementation gates

Before finalizing public request models or creating activity tables:
1. Select and review at least one eligible source record for each category intended for the first release.
2. Define a source-specific factor mapping and confirm redistribution/attribution rights.
3. Choose the measurement basis and supported taxonomy for each category.
4. Define normalization and conversion rules with unit/boundary tests.
5. Decide event versus interval time semantics for each activity type.
6. Define activity revision and recalculation history behavior.
7. Update the API contract and frontend integration contract together.
8. Add tests proving unsupported inputs and missing factor coverage fail explicitly.

Until these gates pass, retain the current request models as provisional only and do not enable production calculations or activity-write endpoints.
