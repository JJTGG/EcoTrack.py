"""Deterministic calculations using explicitly approved factor datasets."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import (
    ROUND_CEILING,
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
    ROUND_UP,
    Decimal,
)
from enum import Enum
from typing import Any

from ecotrack.datasets import FactorDataset
from ecotrack.factors import FactorRegistry
from ecotrack.provenance import CalculationSnapshot


class RoundingMode(str, Enum):
    HALF_EVEN = "ROUND_HALF_EVEN"
    HALF_UP = "ROUND_HALF_UP"
    DOWN = "ROUND_DOWN"
    UP = "ROUND_UP"
    FLOOR = "ROUND_FLOOR"
    CEILING = "ROUND_CEILING"


_ROUNDING_CONSTANTS = {
    RoundingMode.HALF_EVEN: ROUND_HALF_EVEN,
    RoundingMode.HALF_UP: ROUND_HALF_UP,
    RoundingMode.DOWN: ROUND_DOWN,
    RoundingMode.UP: ROUND_UP,
    RoundingMode.FLOOR: ROUND_FLOOR,
    RoundingMode.CEILING: ROUND_CEILING,
}


@dataclass(frozen=True, slots=True)
class RoundingPolicy:
    """Explicit and version-identifiable decimal rounding behavior."""

    policy_id: str
    decimal_places: int = 3
    mode: RoundingMode = RoundingMode.HALF_EVEN

    def __post_init__(self) -> None:
        if not isinstance(self.policy_id, str) or not self.policy_id.strip():
            raise ValueError("policy_id must be a non-empty string.")
        if type(self.decimal_places) is not int or not 0 <= self.decimal_places <= 12:
            raise ValueError("decimal_places must be an integer from 0 to 12.")
        if not isinstance(self.mode, RoundingMode):
            raise TypeError("mode must be a RoundingMode value.")

    @property
    def quantum(self) -> Decimal:
        return Decimal("1").scaleb(-self.decimal_places)

    @property
    def rounding_constant(self) -> str:
        return _ROUNDING_CONSTANTS[self.mode]

    def apply(self, value: Decimal) -> Decimal:
        if not isinstance(value, Decimal) or not value.is_finite():
            raise ValueError("value must be a finite Decimal.")
        if value < 0:
            raise ValueError("value must be non-negative.")
        return value.quantize(
            self.quantum,
            rounding=self.rounding_constant,
        )

    @property
    def descriptor(self) -> str:
        return f"{self.policy_id}:{self.decimal_places}:{self.mode.value}"


def calculate_activity(
    *,
    dataset: FactorDataset,
    category: str,
    activity_key: str,
    geography: str,
    occurred_on: date,
    quantity: Decimal,
    input_unit: str,
    input_payload: dict[str, Any],
    snapshot_id: str,
    activity_id: str,
    calculation_version: str,
    rounding_policy: RoundingPolicy,
    calculated_at: datetime | None = None,
) -> CalculationSnapshot:
    """Calculate one activity and return its immutable provenance snapshot.

    This function deliberately performs no implicit unit conversion, regional
    fallback, factor estimation, or use of legacy illustrative defaults.
    """
    if not isinstance(dataset, FactorDataset):
        raise TypeError("dataset must be a FactorDataset.")
    if not dataset.is_eligible:
        raise ValueError("Only approved datasets may be used for calculations.")
    if type(occurred_on) is not date:
        raise TypeError("occurred_on must be a date.")
    if not isinstance(quantity, Decimal):
        raise TypeError("quantity must be a Decimal.")
    if not quantity.is_finite() or quantity < 0:
        raise ValueError("quantity must be a finite, non-negative Decimal.")
    if not isinstance(input_unit, str) or not input_unit.strip():
        raise ValueError("input_unit must be a non-empty string.")
    if not isinstance(rounding_policy, RoundingPolicy):
        raise TypeError("rounding_policy must be a RoundingPolicy.")

    registry = FactorRegistry(dataset.factors)
    factor = registry.resolve(
        category=category,
        activity_key=activity_key,
        geography=geography,
        on_date=occurred_on,
        dataset_id=dataset.dataset_id,
        dataset_version=dataset.version,
    )

    if input_unit != factor.input_unit:
        raise ValueError(
            f"input_unit must be {factor.input_unit!r}; "
            "implicit unit conversion is not supported."
        )

    unrounded_result = quantity * factor.value
    result = rounding_policy.apply(unrounded_result)

    return CalculationSnapshot.create(
        snapshot_id=snapshot_id,
        activity_id=activity_id,
        calculation_version=calculation_version,
        input_payload=input_payload,
        factor=factor,
        dataset=dataset,
        result_value=result,
        result_unit=factor.output_unit,
        rounding_policy=rounding_policy.descriptor,
        calculated_at=calculated_at,
    )
