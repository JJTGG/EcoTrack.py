"""Tests for canonical API activity request schemas."""

import pytest
from pydantic import TypeAdapter, ValidationError

from ecotrack.api_schemas import (
    ActivityCreateRequest,
    DietaryActivityCreate,
    EnergyActivityCreate,
    TransportationActivityCreate,
)


adapter = TypeAdapter(ActivityCreateRequest)


def test_transportation_request_accepts_canonical_payload():
    request = adapter.validate_python(
        {
            "category": "transportation",
            "occurred_at": "2026-12-14T09:30:00+01:00",
            "inputs": {
                "mode": "car",
                "distance": {"value": "12.5", "unit": "km"},
            },
        }
    )

    assert isinstance(request, TransportationActivityCreate)
    assert request.inputs.distance.value == 12.5
    assert request.inputs.distance.unit == "km"


def test_energy_request_accepts_kwh_payload():
    request = adapter.validate_python(
        {
            "category": "energy",
            "occurred_at": "2026-12-14T09:30:00Z",
            "inputs": {
                "source": "electricity",
                "consumption": {"value": "8.25", "unit": "kWh"},
            },
        }
    )

    assert isinstance(request, EnergyActivityCreate)
    assert request.inputs.consumption.value == 8.25


def test_diet_request_accepts_food_mass():
    request = adapter.validate_python(
        {
            "category": "diet",
            "occurred_at": "2026-12-14T09:30:00+01:00",
            "inputs": {
                "food_item": "beef",
                "mass": {"value": "150", "unit": "g"},
            },
        }
    )

    assert isinstance(request, DietaryActivityCreate)
    assert request.inputs.food_item == "beef"
    assert request.inputs.mass.value == 150
    assert request.inputs.mass.unit == "g"


def test_diet_request_rejects_generic_diet_pattern():
    with pytest.raises(ValidationError, match="food product"):
        adapter.validate_python(
            {
                "category": "diet",
                "occurred_at": "2026-12-14T09:30:00+01:00",
                "inputs": {
                    "food_item": "omnivore",
                    "mass": {"value": "150", "unit": "g"},
                },
            }
        )


def test_diet_request_rejects_missing_mass():
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "category": "diet",
                "occurred_at": "2026-12-14T09:30:00+01:00",
                "inputs": {"food_item": "beef"},
            }
        )


@pytest.mark.parametrize(
    "timestamp",
    ["2026-12-14T09:30:00", "2026-12-14"],
)
def test_activity_request_rejects_naive_timestamp(timestamp):
    with pytest.raises(ValidationError, match="timezone offset"):
        adapter.validate_python(
            {
                "category": "transportation",
                "occurred_at": timestamp,
                "inputs": {
                    "mode": "car",
                    "distance": {"value": "12.5", "unit": "km"},
                },
            }
        )


def test_transport_request_rejects_wrong_distance_unit():
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "category": "transportation",
                "occurred_at": "2026-12-14T09:30:00+01:00",
                "inputs": {
                    "mode": "car",
                    "distance": {"value": "12.5", "unit": "miles"},
                },
            }
        )


def test_energy_request_rejects_negative_consumption():
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "category": "energy",
                "occurred_at": "2026-12-14T09:30:00+01:00",
                "inputs": {
                    "source": "electricity",
                    "consumption": {"value": "-1", "unit": "kWh"},
                },
            }
        )


def test_activity_request_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "category": "transportation",
                "occurred_at": "2026-12-14T09:30:00+01:00",
                "unexpected": True,
                "inputs": {
                    "mode": "car",
                    "distance": {"value": "12.5", "unit": "km"},
                },
            }
        )


def test_activity_request_rejects_unsupported_transport_mode():
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "category": "transportation",
                "occurred_at": "2026-12-14T09:30:00+01:00",
                "inputs": {
                    "mode": "spaceship",
                    "distance": {"value": "12.5", "unit": "km"},
                },
            }
        )


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_activity_request_rejects_non_finite_quantities(value):
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "category": "energy",
                "occurred_at": "2026-12-14T09:30:00+01:00",
                "inputs": {
                    "source": "electricity",
                    "consumption": {"value": value, "unit": "kWh"},
                },
            }
        )
