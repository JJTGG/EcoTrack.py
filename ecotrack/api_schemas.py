"""Validated API request contracts.

These models define canonical transport shapes only. They do not calculate
emissions, select factors, or imply that the current illustrative factors
are suitable for production estimates.
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator


NonNegativeDecimal = Annotated[
    Decimal,
    Field(ge=Decimal("0"), allow_inf_nan=False),
]


class RequestModel(BaseModel):
    """Base model that rejects unknown fields and trims strings."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class DistanceInput(RequestModel):
    value: NonNegativeDecimal
    unit: Literal["km"]


class EnergyInput(RequestModel):
    value: NonNegativeDecimal
    unit: Literal["kWh"]


class ActivityCreateBase(RequestModel):
    occurred_at: datetime

    @field_validator("occurred_at")
    @classmethod
    def require_timezone_offset(cls, value: datetime) -> datetime:
        """Require an explicit timezone offset for event timestamps."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("occurred_at must include a timezone offset.")
        return value


class TransportationInputs(RequestModel):
    mode: Literal[
        "car",
        "bus",
        "public_transport",
        "train",
        "motorcycle",
        "bicycle",
        "walking",
    ]
    distance: DistanceInput


class EnergyActivityInputs(RequestModel):
    source: Literal["electricity", "natural_gas", "gas", "solar"]
    consumption: EnergyInput


class DietaryInputs(RequestModel):
    food_type: Literal[
        "beef",
        "lamb",
        "pork",
        "chicken",
        "fish",
        "dairy",
        "vegetarian",
        "vegan",
        "plant_based",
    ]
    servings: NonNegativeDecimal


class TransportationActivityCreate(ActivityCreateBase):
    category: Literal["transportation"]
    inputs: TransportationInputs


class EnergyActivityCreate(ActivityCreateBase):
    category: Literal["energy"]
    inputs: EnergyActivityInputs


class DietaryActivityCreate(ActivityCreateBase):
    category: Literal["diet"]
    inputs: DietaryInputs


ActivityCreateRequest = Annotated[
    Union[
        TransportationActivityCreate,
        EnergyActivityCreate,
        DietaryActivityCreate,
    ],
    Field(discriminator="category"),
]
