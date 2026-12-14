"""Tests for factor provenance and exact-match selection."""

from dataclasses import FrozenInstanceError
from datetime import date
from decimal import Decimal

import pytest

from ecotrack.factors import (
    AmbiguousFactorError,
    EmissionFactor,
    FactorNotAvailableError,
    FactorRegistry,
    FactorStatus,
)


def make_factor(**overrides):
    values = {
        "factor_id": "ng-electricity-2026",
        "dataset_id": "ng-grid",
        "dataset_version": "2026.1",
        "category": "energy",
        "activity_key": "grid_electricity",
        "value": Decimal("0.452"),
        "input_unit": "kWh",
        "output_unit": "kg_co2e",
        "geography": "NG",
        "effective_from": date(2026, 1, 1),
        "effective_until": date(2027, 1, 1),
        "scope": "Scope 2",
        "boundary": "generation-based location average",
        "source_title": "Example national electricity dataset",
        "source_publisher": "Example publisher",
        "source_url": "https://example.org/factors",
        "retrieved_on": date(2026, 12, 14),
        "license_id": "CC-BY-4.0",
        "attribution": "Example attribution",
        "redistribution_approved": True,
        "status": FactorStatus.APPROVED,
    }
    values.update(overrides)
    return EmissionFactor(**values)


def test_registry_resolves_exact_approved_factor():
    factor = make_factor()
    registry = FactorRegistry((factor,))

    resolved = registry.resolve(
        category="energy",
        activity_key="grid_electricity",
        geography="NG",
        on_date=date(2026, 6, 1),
    )

    assert resolved is factor


def test_registry_does_not_fall_back_to_global_or_other_region():
    global_factor = make_factor(
        factor_id="global-electricity",
        geography="GLOBAL",
    )
    registry = FactorRegistry((global_factor,))

    with pytest.raises(FactorNotAvailableError):
        registry.resolve(
            category="energy",
            activity_key="grid_electricity",
            geography="NG",
            on_date=date(2026, 6, 1),
        )


def test_registry_rejects_draft_factor_for_production_resolution():
    draft = make_factor(status=FactorStatus.DRAFT)
    registry = FactorRegistry((draft,))

    with pytest.raises(FactorNotAvailableError):
        registry.resolve(
            category="energy",
            activity_key="grid_electricity",
            geography="NG",
            on_date=date(2026, 6, 1),
        )


def test_registry_rejects_factor_outside_effective_period():
    factor = make_factor(effective_until=date(2026, 6, 1))
    registry = FactorRegistry((factor,))

    with pytest.raises(FactorNotAvailableError):
        registry.resolve(
            category="energy",
            activity_key="grid_electricity",
            geography="NG",
            on_date=date(2026, 6, 1),
        )


def test_registry_requires_dataset_when_multiple_records_match():
    first = make_factor(factor_id="factor-one", dataset_id="dataset-one")
    second = make_factor(factor_id="factor-two", dataset_id="dataset-two")
    registry = FactorRegistry((first, second))

    with pytest.raises(AmbiguousFactorError):
        registry.resolve(
            category="energy",
            activity_key="grid_electricity",
            geography="NG",
            on_date=date(2026, 6, 1),
        )

    resolved = registry.resolve(
        category="energy",
        activity_key="grid_electricity",
        geography="NG",
        on_date=date(2026, 6, 1),
        dataset_id="dataset-one",
        dataset_version="2026.1",
    )
    assert resolved is first


def test_approved_factor_requires_redistribution_permission():
    with pytest.raises(ValueError, match="redistribution approval"):
        make_factor(redistribution_approved=False)


@pytest.mark.parametrize("value", [Decimal("-0.1"), Decimal("NaN"), Decimal("Infinity")])
def test_factor_rejects_invalid_values(value):
    with pytest.raises(ValueError, match="finite, non-negative"):
        make_factor(value=value)


def test_factor_rejects_non_https_source_url():
    with pytest.raises(ValueError, match="HTTPS"):
        make_factor(source_url="http://example.org/factors")


def test_factor_records_are_immutable():
    factor = make_factor()

    with pytest.raises(FrozenInstanceError):
        factor.value = Decimal("0.1")


def test_zero_factor_is_valid_when_explicitly_approved():
    factor = make_factor(
        factor_id="zero-emission-activity",
        value=Decimal("0"),
    )

    assert factor.is_eligible_on(date(2026, 6, 1))


def test_registry_rejects_duplicate_factor_ids():
    first = make_factor()
    second = make_factor(dataset_id="other-dataset")

    with pytest.raises(ValueError, match="unique"):
        FactorRegistry((first, second))


def test_factor_rejects_non_boolean_redistribution_approval():
    with pytest.raises(TypeError, match="must be a bool"):
        make_factor(redistribution_approved="yes")


def test_factor_rejects_datetime_where_date_is_required():
    from datetime import datetime

    with pytest.raises(TypeError, match="effective_from must be a date"):
        make_factor(effective_from=datetime(2026, 1, 1))


def test_registry_rejects_non_factor_entries():
    with pytest.raises(TypeError, match="EmissionFactor"):
        FactorRegistry(("not-a-factor",))
