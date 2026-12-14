"""Immutable calculation snapshots with reproducible provenance."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from typing import Any

from ecotrack.datasets import FactorDataset
from ecotrack.factors import EmissionFactor, FactorStatus


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("input_payload must contain finite JSON values.") from exc


@dataclass(frozen=True, slots=True)
class CalculationSnapshot:
    """Immutable record of the exact inputs and factor used for one result.

    Persistence is deliberately separate. Store the canonical input JSON,
    hashes, factor identifiers, factor value, result, and calculation policy
    without rewriting snapshots when a dataset is later updated.
    """

    snapshot_id: str
    activity_id: str
    calculation_version: str
    input_json: str
    input_sha256: str
    factor_id: str
    dataset_id: str
    dataset_version: str
    dataset_sha256: str
    factor_value: Decimal
    factor_input_unit: str
    result_value: Decimal
    result_unit: str
    rounding_policy: str
    calculated_at: datetime

    @classmethod
    def create(
        cls,
        *,
        snapshot_id: str,
        activity_id: str,
        calculation_version: str,
        input_payload: Any,
        factor: Any,
        dataset: Any,
        result_value: Decimal,
        result_unit: str,
        rounding_policy: str,
        calculated_at: datetime | None = None,
    ) -> "CalculationSnapshot":
        """Create a snapshot from a resolved factor and versioned dataset."""
        if not isinstance(factor, EmissionFactor):
            raise TypeError("factor must be an EmissionFactor.")
        if not isinstance(dataset, FactorDataset):
            raise TypeError("dataset must be a FactorDataset.")
        if not dataset.is_eligible:
            raise ValueError("A calculation snapshot requires an approved dataset.")
        if factor not in dataset.factors:
            raise ValueError("factor must belong to the supplied dataset version.")
        if factor.status is not FactorStatus.APPROVED or not factor.redistribution_approved:
            raise ValueError("A calculation snapshot requires an approved factor.")
        if result_unit != factor.output_unit:
            raise ValueError("result_unit must match the factor output_unit.")
        if not isinstance(input_payload, dict):
            raise ValueError("input_payload must be a JSON object.")

        input_json = _canonical_json(input_payload)
        return cls(
            snapshot_id=snapshot_id,
            activity_id=activity_id,
            calculation_version=calculation_version,
            input_json=input_json,
            input_sha256=sha256(input_json.encode("utf-8")).hexdigest(),
            factor_id=factor.factor_id,
            dataset_id=dataset.dataset_id,
            dataset_version=dataset.version,
            dataset_sha256=dataset.content_sha256,
            factor_value=factor.value,
            factor_input_unit=factor.input_unit,
            result_value=result_value,
            result_unit=result_unit,
            rounding_policy=rounding_policy,
            calculated_at=calculated_at or datetime.now(timezone.utc),
        )

    def __post_init__(self) -> None:
        for name in (
            "snapshot_id",
            "activity_id",
            "calculation_version",
            "input_json",
            "input_sha256",
            "factor_id",
            "dataset_id",
            "dataset_version",
            "dataset_sha256",
            "factor_input_unit",
            "result_unit",
            "rounding_policy",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string.")

        try:
            decoded = json.loads(self.input_json)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("input_json must be valid JSON.") from exc
        if not isinstance(decoded, dict):
            raise ValueError("input_json must encode a JSON object.")
        if _canonical_json(decoded) != self.input_json:
            raise ValueError("input_json must use canonical JSON encoding.")

        for name in ("input_sha256", "dataset_sha256"):
            digest = getattr(self, name)
            if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
                raise ValueError(f"{name} must be a lowercase SHA-256 hex digest.")

        actual_hash = sha256(self.input_json.encode("utf-8")).hexdigest()
        if actual_hash != self.input_sha256:
            raise ValueError("input_sha256 does not match input_json.")

        if not isinstance(self.factor_value, Decimal) or not self.factor_value.is_finite():
            raise ValueError("factor_value must be a finite Decimal.")
        if self.factor_value < 0:
            raise ValueError("factor_value must be non-negative.")
        if not isinstance(self.result_value, Decimal) or not self.result_value.is_finite():
            raise ValueError("result_value must be a finite Decimal.")
        if self.result_value < 0:
            raise ValueError("result_value must be non-negative.")

        if not isinstance(self.calculated_at, datetime):
            raise TypeError("calculated_at must be a datetime.")
        if self.calculated_at.tzinfo is None or self.calculated_at.utcoffset() is None:
            raise ValueError("calculated_at must include a timezone offset.")

    @property
    def input_payload(self) -> Any:
        """Return a newly decoded copy of the original canonical inputs."""
        return json.loads(self.input_json)

    def verify_input_integrity(self) -> bool:
        """Verify the preserved input payload against its SHA-256 digest."""
        return sha256(self.input_json.encode("utf-8")).hexdigest() == self.input_sha256
