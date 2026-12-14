"""Immutable dataset manifests and content fingerprints."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from hashlib import sha256
import json
from urllib.parse import urlparse

from ecotrack.factors import EmissionFactor, FactorStatus


class DatasetStatus(str, Enum):
    DRAFT = "draft"
    REVIEWED = "reviewed"
    APPROVED = "approved"
    RETIRED = "retired"


@dataclass(frozen=True, slots=True)
class FactorDataset:
    """Versioned manifest for a coherent, attributable factor dataset.

    A dataset version is immutable. Any factor or metadata correction must
    create a new version rather than mutate an existing manifest.
    """

    dataset_id: str
    version: str
    title: str
    publisher: str
    source_url: str
    published_on: date | None
    retrieved_on: date
    license_id: str
    attribution: str
    redistribution_approved: bool
    factors: tuple[EmissionFactor, ...]
    status: DatasetStatus = DatasetStatus.DRAFT
    methodology: str = ""
    notes: tuple[str, ...] = ()
    content_sha256: str = field(init=False)

    def __post_init__(self) -> None:
        required = {
            "dataset_id": self.dataset_id,
            "version": self.version,
            "title": self.title,
            "publisher": self.publisher,
            "source_url": self.source_url,
            "license_id": self.license_id,
            "attribution": self.attribution,
        }
        for name, value in required.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string.")

        if type(self.retrieved_on) is not date:
            raise TypeError("retrieved_on must be a date.")
        if self.published_on is not None and type(self.published_on) is not date:
            raise TypeError("published_on must be a date or None.")
        if not isinstance(self.redistribution_approved, bool):
            raise TypeError("redistribution_approved must be a bool.")
        if not isinstance(self.status, DatasetStatus):
            raise TypeError("status must be a DatasetStatus value.")

        parsed = urlparse(self.source_url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("source_url must be an absolute HTTPS URL.")

        factors = tuple(self.factors)
        if not factors:
            raise ValueError("A factor dataset must contain at least one factor.")
        if any(not isinstance(item, EmissionFactor) for item in factors):
            raise TypeError("factors must contain only EmissionFactor records.")
        if any(
            item.dataset_id != self.dataset_id
            or item.dataset_version != self.version
            for item in factors
        ):
            raise ValueError("Every factor must reference this dataset and version.")
        factor_ids = [item.factor_id for item in factors]
        if len(factor_ids) != len(set(factor_ids)):
            raise ValueError("factor_id values must be unique within a dataset.")

        notes = tuple(self.notes)
        if any(not isinstance(item, str) or not item.strip() for item in notes):
            raise ValueError("notes must contain non-empty strings.")
        if not isinstance(self.methodology, str):
            raise TypeError("methodology must be a string.")

        if self.status is DatasetStatus.APPROVED:
            if not self.redistribution_approved:
                raise ValueError(
                    "An approved dataset requires redistribution approval."
                )
            if any(item.status is not FactorStatus.APPROVED for item in factors):
                raise ValueError(
                    "Every factor in an approved dataset must be approved."
                )

        object.__setattr__(self, "factors", factors)
        object.__setattr__(self, "notes", notes)
        object.__setattr__(self, "content_sha256", self._calculate_digest())

    def _calculate_digest(self) -> str:
        """Hash canonical manifest and factor content, excluding mutable state."""
        payload = {
            "dataset_id": self.dataset_id,
            "version": self.version,
            "title": self.title,
            "publisher": self.publisher,
            "source_url": self.source_url,
            "published_on": self.published_on.isoformat() if self.published_on else None,
            "retrieved_on": self.retrieved_on.isoformat(),
            "license_id": self.license_id,
            "attribution": self.attribution,
            "redistribution_approved": self.redistribution_approved,
            "methodology": self.methodology,
            "notes": list(self.notes),
            "factors": [
                {
                    "factor_id": item.factor_id,
                    "category": item.category,
                    "activity_key": item.activity_key,
                    "value": str(item.value),
                    "input_unit": item.input_unit,
                    "output_unit": item.output_unit,
                    "geography": item.geography,
                    "effective_from": item.effective_from.isoformat(),
                    "effective_until": (
                        item.effective_until.isoformat()
                        if item.effective_until else None
                    ),
                    "scope": item.scope,
                    "boundary": item.boundary,
                    "source_title": item.source_title,
                    "source_publisher": item.source_publisher,
                    "source_url": item.source_url,
                    "source_published_on": (
                        item.source_published_on.isoformat()
                        if item.source_published_on else None
                    ),
                    "retrieved_on": item.retrieved_on.isoformat(),
                    "license_id": item.license_id,
                    "attribution": item.attribution,
                    "redistribution_approved": item.redistribution_approved,
                    "status": item.status.value,
                    "gwp_basis": item.gwp_basis,
                    "uncertainty_percent": (
                        str(item.uncertainty_percent)
                        if item.uncertainty_percent is not None else None
                    ),
                    "assumptions": list(item.assumptions),
                }
                for item in sorted(self.factors, key=lambda factor: factor.factor_id)
            ],
        }
        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        return sha256(canonical.encode("utf-8")).hexdigest()

    def verify_digest(self, expected_sha256: str) -> bool:
        """Compare a stored fingerprint with this immutable manifest."""
        return self.content_sha256 == expected_sha256

    @property
    def is_eligible(self) -> bool:
        """Whether this dataset may participate in production resolution."""
        return (
            self.status is DatasetStatus.APPROVED
            and self.redistribution_approved
        )
