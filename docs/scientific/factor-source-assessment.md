# Emission-factor source assessment

**Assessment date:** 2026-12-14  
**Status:** Research assessment; no external factor dataset approved for production  
**Scope:** Transportation, household energy/electricity, and food

## Executive decision

Keep every value currently defined in `ecotrack/calculations.py` classified as an illustrative development value. Do not expose those defaults through a production activity-calculation endpoint or describe them as validated estimates.

Several credible regional sources exist. They differ in geography, system boundaries, activity units, update cadence, and redistribution terms. A dataset cannot be selected merely because it publishes a number for a category.

The provenance and eligibility model is now implemented as an isolated registry in `ecotrack/factors.py`. No factor records or external values have been imported. The next factor milestone is independent review and approval of individual source records. This assessment does not import or endorse any factor values.

## Candidate sources

### 1. United Kingdom — DESNZ 2026 conversion factors

- Publisher: UK Department for Energy Security and Net Zero.
- Release: first published 11 June 2026; updated 31 July 2026.
- Coverage: UK operations; suitable for UK-based organisations and international organisations reporting UK operations.
- Relevant activity data: fuel quantities, electricity kWh, travel distances, passenger vehicles, buses, rail, and other Scope 1, 2, and 3 categories.
- Licensing: GOV.UK states content is available under the Open Government Licence v3.0 except where otherwise stated.
- Machine-readable source: the 2026 flat file was republished in July to correct values that had incorrectly been shown as zero where data should have been blank.

**Assessment:** strong candidate for a UK regional dataset. Use the corrected July 2026 flat file, preserve blank/unavailable values, and map each factor with its exact scope, boundary, unit, and worksheet definition. It must not become a global fallback.

Sources:
- https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026
- https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting

### 2. Australia — National Greenhouse Accounts Factors 2026

- Publisher: Australian Department of Climate Change, Energy, the Environment and Water.
- Release: 2026 edition; replaces the 2025 workbook.
- Coverage: Australian national and jurisdictional factors.
- Relevant activity data: state/territory electricity grid factors, stationary fuels, transport fuels, and additional sectors.
- Licensing: CC BY 4.0 is stated in the publication.
- Methodology: factors are based on Australian National Greenhouse Accounts and National Inventory Report data and are subject to international expert review each year.
- Important distinction: location-based and market-based electricity factors are separate. Scope 2 and Scope 3 values are also separate. Electricity factors vary by state/grid.

**Assessment:** strong candidate for an Australia regional dataset. Preserve jurisdiction, financial-year reference period, location/market method, and scope distinctions. Do not collapse Scope 2 and Scope 3 into one unexplained number.

Source:
- https://www.dcceew.gov.au/climate-change/publications/national-greenhouse-accounts-factors-2026

### 3. Nigeria — National Inventory Report and NEFDB

#### Nigeria National Inventory Report

The Nigeria Biennial Transparency Report / National Inventory Documentation includes country-specific road-transport fuel emission factors for the 2000–2022 inventory period. The listed factors are fuel- and vehicle-category-based and expressed per unit of fuel energy (kg/TJ), not as universal passenger-car emissions per kilometre.

**Assessment:** useful primary national inventory context and a source for fuel-based methods. It does not directly justify a generic per-kilometre factor. A consumer transport model would need reliable fuel consumption or a defensible vehicle-efficiency model.

Source:
- https://unfccc.int/sites/default/files/resource/Nigeria%20BTR1%20NID%202024.pdf

#### Nigeria Emission Factor Database (NEFDB)

- Publisher: Palm Grove / Irenium Ltd; independent third-party project, not a Nigerian government publication.
- Version: 1.0.2.
- Coverage: Nigerian grid electricity, stationary fuel combustion, road transport, domestic aviation, waste, and water.
- Methodology: publishes source records, derivation notes, confidence, and uncertainty. Some factors use proxies where Nigerian data are unavailable, including UK-derived water-treatment intensity and assumed vehicle occupancy.
- Licensing: repository declares CC BY-SA 4.0.

**Assessment:** a useful Nigeria-specific candidate because it makes uncertainty and proxy assumptions visible. It requires independent factor-by-factor review against its cited source documents. Its ShareAlike data license must be evaluated separately from EcoTrack's software license before redistributing or adapting the dataset. Do not treat its presence in a public repository as proof of official endorsement.

Sources:
- https://github.com/palmgrove/nefdb
- https://github.com/palmgrove/nefdb/blob/main/METHODOLOGY.md
- https://github.com/palmgrove/nefdb/blob/main/LICENSE

### 4. International Energy Agency — Emission Factors 2026

- Publisher: International Energy Agency.
- Edition: 2026; revised November 2026.
- Coverage: up to 150 countries/regions for annual emissions factors.
- Nigeria: included from the July 2026 edition; provisional 2025 electricity-only emissions-per-kWh data are listed for selected non-OECD countries.
- Data distinctions: generation-only CO2, CO2e including CH4/N2O, electricity-plus-heat, upstream lifecycle, trade adjustments, and transmission/distribution losses are separate concepts.
- Access: the package documentation identifies the emissions factors package as a subscription product and states that IEA data are subject to IEA Terms and Conditions.

**Assessment:** potentially valuable for cross-country electricity coverage and harmonized methodology, but not approved for bundling. Obtain and review the applicable subscription and redistribution terms first. Do not substitute generation-only CO2 for lifecycle CO2e or final-consumption factors.

Source:
- https://www.iea.org/files/48ae6cb5-2014-4d19-9d95-3b2532642309/IEA_Methodology_Emission_Factors_2026_package.pdf

### 5. IPCC Emission Factor Database

The IPCC EFDB is a global library of emission factors and supporting references. The IPCC states that EFDB entries are supporting material and have not been subject to formal IPCC review processes. Users are expected to inspect the technical references and determine whether each entry applies to their situation.

**Assessment:** use as a discovery and reference index, not as a blanket source of globally interchangeable factors. Each selected entry needs an applicability, methodology, and source-quality review.

Source:
- https://www.ipcc-nggip.iges.or.jp/efdb/

### 6. Food — Poore and Nemecek (2018), processed by Our World in Data

- Study: meta-analysis of approximately 570 life-cycle studies, covering around 38,700 farms in 119 countries and 40 food products.
- Reference period: median study reference year around 2010.
- Boundary: lifecycle stages include land-use change, on-farm emissions, inputs, processing, transport, packaging, and retail.
- Functional unit: the published comparison is available per kilogram of food product, as well as nutritional units. It is not a universal per-serving factor.
- Geography: global means; producer and regional variation can be large.
- Licensing: Our World in Data presents its chart/data page under CC BY, while also warning that third-party source data remain subject to the original provider's terms. The underlying source's redistribution rights must be resolved before raw data are bundled.

**Assessment:** useful research candidate for a mass-based food model, but not a basis for the existing per-serving constants. Require food-item taxonomy, mass input, explicit lifecycle boundary, source attribution, and a confirmed right to redistribute the selected data.

Sources:
- https://ourworldindata.org/environmental-impacts-of-food
- https://ourworldindata.org/grapher/ghg-per-kg-poore

## Domain-model implications

### Transportation

A single `car` factor per kilometre is too coarse for defensible regional estimates. Factor selection may depend on vehicle class, fuel or powertrain, distance basis, occupancy, geography, and whether the factor is per vehicle-km or passenger-km.

Do not mix vehicle-kilometre and passenger-kilometre factors. Do not infer vehicle fuel consumption from distance without a declared model and uncertainty.

### Household energy and electricity

An electricity factor needs a country or grid region, reference period, and method. Location-based and market-based methods are not interchangeable. Generation-only, consumption-based, Scope 2, Scope 3, and lifecycle factors must remain distinguishable.

Fuel energy factors need compatible units and a declared gross/net calorific-value basis where applicable. The current generic `natural_gas` factor cannot be assumed to represent every country or fuel boundary.

### Food

Capture a named food product and its mass, not a broad diet pattern or undefined serving. A diet pattern can be useful for separate lifestyle-level analysis, but it cannot substitute for the quantity and identity of food consumed.

Do not present a food factor per kilogram as a per-serving factor without an explicit serving-mass conversion.

## Required factor provenance contract

Before a factor can be published, its record must include:

- Stable factor identifier and immutable dataset/version identifier.
- Activity definition, category, and exact input basis.
- Numeric value and numerator/denominator units.
- Geography or grid region and reference period.
- Scope, lifecycle boundary, and included/excluded emissions.
- GWP assessment report and time horizon, where applicable.
- Publisher, source title, source URL, publication date, and retrieval date.
- License, attribution text, and redistribution/adaptation permission.
- Methodology, assumptions, proxy status, confidence, and uncertainty.
- Review status, reviewer, and approval date.

Published dataset versions are immutable. A correction creates a new version. A missing regional factor must produce an explicit unsupported-coverage result; it must not silently fall back to an unrelated country or illustrative constant.

## Recommended next decisions

1. Keep current defaults labelled illustrative and unavailable for production estimates.
2. Populate the registry only with individually reviewed records that satisfy the provenance contract; preserve immutable dataset versions.
3. Assess the Nigeria NEFDB candidate and the official Nigeria inventory factors independently; do not automatically adopt either.
4. Prepare UK and Australia regional dataset import specifications from their 2026 publications.
5. Resolve IEA and food-data redistribution terms before bundling those datasets.
6. Complete the factor review before exposing calculation or activity-write endpoints.

No external factor values are approved by this assessment.
