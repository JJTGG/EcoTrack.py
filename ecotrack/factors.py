"""Immutable, provenance-aware emission factors and exact-match registry.

No factor values are bundled here. Records must be reviewed and approved
before the registry can return them for production calculations.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from urllib.parse import urlparse


class FactorStatus(str, Enum):
    DRAFT = "draft"
    REVIEWED = "reviewed"
    APPROVED = "approved"
    RETIRED = "retired"


class FactorNotAvailableError(LookupError):
    """Raised when no eligible factor exists for the exact request."""


class AmbiguousFactorError(LookupError):
    """Raised when multiple approved factor records match a request."""


@dataclass(frozen=True, slots=True)
class EmissionFactor:
    """One immutable factor record with its source and applicability metadata."""

    factor_id: str
    dataset_id: str
    dataset_version: str
    category: str
    activity_key: str
    value: Decimal
    input_unit: str
    output_unit: str
    geography: str
    effective_from: date
    effective_until: date | None
    scope: str
    boundary: str
    source_title: str
    source_publisher: str
    source_url: str
    retrieved_on: date
    license_id: str
    attribution: str
    redistribution_approved: bool
    status: FactorStatus = FactorStatus.DRAFT
    source_published_on: date | None = None
    gwp_basis: str | None = None
    uncertainty_percent: Decimal | None = None
    assumptions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        required_text = {
            "factor_id": self.factor_id,
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "category": self.category,
            "activity_key": self.activity_key,
            "input_unit": self.input_unit,
            "output_unit": self.output_unit,
            "geography": self.geography,
            "scope": self.scope,
            "boundary": self.boundary,
            "source_title": self.source_title,
            "source_publisher": self.source_publisher,
            "source_url": self.source_url,
            "license_id": self.license_id,
            "attribution": self.attribution,
        }
        for field_name, value in required_text.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string.")

        for field_name in ("effective_from", "retrieved_on"):
            if type(getattr(self, field_name)) is not date:
                raise TypeError(f"{field_name} must be a date.")

        if self.effective_until is not None and type(self.effective_until) is not date:
            raise TypeError("effective_until must be a date or None.")

        if self.source_published_on is not None and type(self.source_published_on) is not date:
            raise TypeError("source_published_on must be a date or None.")

        if not isinstance(self.redistribution_approved, bool):
            raise TypeError("redistribution_approved must be a bool.")

        if not isinstance(self.value, Decimal):
            raise TypeError("value must be a Decimal.")
        if not self.value.is_finite() or self.value < 0:
            raise ValueError("value must be a finite, non-negative Decimal.")

        if self.uncertainty_percent is not None:
            if not isinstance(self.uncertainty_percent, Decimal):
                raise TypeError("uncertainty_percent must be a Decimal.")
            if (
                not self.uncertainty_percent.is_finite()
                or self.uncertainty_percent < 0
            ):
                raise ValueError(
                    "uncertainty_percent must be finite and non-negative."
                )

        if self.effective_until is not None:
            if self.effective_until <= self.effective_from:
                raise ValueError(
                    "effective_until must be later than effective_from."
                )

        parsed_url = urlparse(self.source_url)
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            raise ValueError("source_url must be an absolute HTTPS URL.")

        if not isinstance(self.status, FactorStatus):
            raise TypeError("status must be a FactorStatus value.")

        object.__setattr__(self, "assumptions", tuple(self.assumptions))
        if any(not isinstance(item, str) or not item.strip() for item in self.assumptions):
            raise ValueError("assumptions must contain non-empty strings.")

        if self.status is FactorStatus.APPROVED and not self.redistribution_approved:
            raise ValueError(
                "A production-approved factor requires redistribution approval."
            )

    def is_eligible_on(self, day: date) -> bool:
        """Return whether this record is approved and effective on a date."""
        return (
            self.status is FactorStatus.APPROVED
            and self.redistribution_approved
            and self.effective_from <= day
            and (
                self.effective_until is None
                or day < self.effective_until
            )
        )


@dataclass(frozen=True, slots=True)
class FactorRegistry:
    """Immutable registry that resolves exact geography without silent fallback."""

    factors: tuple[EmissionFactor, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "factors", tuple(self.factors))
        if any(not isinstance(factor, EmissionFactor) for factor in self.factors):
            raise TypeError("factors must contain only EmissionFactor records.")

        factor_ids = [factor.factor_id for factor in self.factors]
        if len(factor_ids) != len(set(factor_ids)):
            raise ValueError("factor_id values must be unique within a registry.")

    def resolve(
        self,
        *,
        category: str,
        activity_key: str,
        geography: str,
        on_date: date,
        dataset_id: str | None = None,
        dataset_version: str | None = None,
    ) -> EmissionFactor:
        """Resolve one approved factor for the exact geography and date.

        Global or neighboring-region factors are never substituted
        automatically. If multiple datasets match, the caller must identify
        the intended dataset explicitly.
        """
        candidates = [
            factor
            for factor in self.factors
            if factor.category == category
            and factor.activity_key == activity_key
            and factor.geography == geography
            and factor.is_eligible_on(on_date)
            and (dataset_id is None or factor.dataset_id == dataset_id)
            and (
                dataset_version is None
                or factor.dataset_version == dataset_version
            )
        ]

        if not candidates:
            raise FactorNotAvailableError(
                "No approved factor matches the requested category, activity, "
                "exact geography, dataset, and effective date."
            )

        if len(candidates) > 1:
            raise AmbiguousFactorError(
                "Multiple approved factors match; specify dataset_id and "
                "dataset_version."
            )

        return candidates[0]
