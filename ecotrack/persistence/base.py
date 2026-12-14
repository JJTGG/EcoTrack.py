"""SQLAlchemy metadata for EcoTrack persistence."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base for all persisted EcoTrack models."""
