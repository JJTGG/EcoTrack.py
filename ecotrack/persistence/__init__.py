"""Persistence adapters and SQLAlchemy models."""

from ecotrack.persistence.base import Base
from ecotrack.persistence.models import EmissionFactorRecord, FactorDatasetRecord

__all__ = ["Base", "EmissionFactorRecord", "FactorDatasetRecord"]
