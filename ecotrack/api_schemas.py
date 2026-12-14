"""Validated API request contracts.

These models define provisional transport shapes only. They do not calculate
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


class FoodMass(RequestModel):
    value: NonNegativeDecimal
    unit: Literal["g", "kg"]


class DietaryInputs(RequestModel):
    food_item: str = Field(min_length=1, max_length=120)
    mass: FoodMass

    @field_validator("food_item")
    @classmethod
    def require_food_product(cls, value: str) -> str:
        """Reject broad diet-pattern labels that do not identify a food."""
        if value.casefold() in {
            "omnivore",
            "vegetarian",
            "vegan",
            "plant-based",
            "plant_based",
        }:
            raise ValueError(
                "food_item must identify a food product, not a diet pattern."
            )
        return value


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
