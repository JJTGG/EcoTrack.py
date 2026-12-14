"""Tests for deterministic, provenance-preserving calculations."""

from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from ecotrack.datasets import DatasetStatus, FactorDataset
from ecotrack.engine import (
    RoundingMode,
    RoundingPolicy,
    calculate_activity,
)
from ecotrack.factors import EmissionFactor, FactorStatus, FactorNotAvailableError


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


def make_dataset(factor=None, **overrides):
    values = {
        "dataset_id": "ng-grid",
        "version": "2026.1",
        "title": "Example national electricity dataset",
        "publisher": "Example publisher",
        "source_url": "https://example.org/factors",
        "published_on": date(2026, 1, 1),
        "retrieved_on": date(2026, 12, 14),
        "license_id": "CC-BY-4.0",
        "attribution": "Example attribution",
        "redistribution_approved": True,
        "factors": (factor or make_factor(),),
        "status": DatasetStatus.APPROVED,
    }
    values.update(overrides)
    return FactorDataset(**values)


def calculate(**overrides):
    factor = make_factor()
    values = {
        "dataset": make_dataset(factor),
        "category": "energy",
        "activity_key": "grid_electricity",
        "geography": "NG",
        "occurred_on": date(2026, 6, 1),
        "quantity": Decimal("10"),
        "input_unit": "kWh",
        "input_payload": {
            "category": "energy",
            "consumption": {"value": "10", "unit": "kWh"},
        },
        "snapshot_id": "calc-001",
        "activity_id": "activity-001",
        "calculation_version": "1.0.0",
        "rounding_policy": RoundingPolicy("co2e-3dp-v1"),
        "calculated_at": datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc),
    }
    values.update(overrides)
    return calculate_activity(**values)


def test_calculation_uses_approved_factor_and_records_snapshot():
    snapshot = calculate()

    assert snapshot.result_value == Decimal("4.520")
    assert snapshot.result_unit == "kg_co2e"
    assert snapshot.factor_id == "ng-electricity-2026"
    assert snapshot.dataset_id == "ng-grid"
    assert snapshot.dataset_version == "2026.1"
    assert snapshot.input_payload["consumption"]["value"] == "10"


def test_calculation_rejects_unapproved_dataset():
    dataset = make_dataset(status=DatasetStatus.REVIEWED)

    with pytest.raises(ValueError, match="Only approved datasets"):
        calculate(dataset=dataset)


def test_calculation_rejects_unsupported_geography_without_fallback():
    with pytest.raises(FactorNotAvailableError):
        calculate(geography="GH")


def test_calculation_rejects_activity_outside_factor_effective_period():
    with pytest.raises(FactorNotAvailableError):
        calculate(occurred_on=date(2027, 1, 1))


def test_calculation_rejects_implicit_unit_conversion():
    with pytest.raises(ValueError, match="implicit unit conversion"):
        calculate(input_unit="Wh")


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        (RoundingMode.HALF_EVEN, Decimal("1.234")),
        (RoundingMode.HALF_UP, Decimal("1.235")),
        (RoundingMode.DOWN, Decimal("1.234")),
        (RoundingMode.UP, Decimal("1.235")),
    ],
)
def test_rounding_policy_modes(mode, expected):
    policy = RoundingPolicy("test-policy", decimal_places=3, mode=mode)

    assert policy.apply(Decimal("1.2345")) == expected


def test_rounding_policy_is_explicit_and_version_identifiable():
    policy = RoundingPolicy("co2e-v1", decimal_places=2)

    assert policy.descriptor == "co2e-v1:2:ROUND_HALF_EVEN"
    assert policy.apply(Decimal("1.235")) == Decimal("1.24")


def test_rounding_policy_rejects_invalid_precision():
    with pytest.raises(ValueError, match="decimal_places"):
        RoundingPolicy("invalid", decimal_places=13)


@pytest.mark.parametrize("quantity", [Decimal("-1"), Decimal("NaN"), Decimal("Infinity")])
def test_calculation_rejects_invalid_quantities(quantity):
    with pytest.raises(ValueError, match="finite, non-negative"):
        calculate(quantity=quantity)


def test_calculation_rejects_float_quantity():
    with pytest.raises(TypeError, match="Decimal"):
        calculate(quantity=10.0)
