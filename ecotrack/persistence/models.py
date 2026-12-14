"""Relational models for immutable factor dataset persistence."""

from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ecotrack.persistence.base import Base
from ecotrack.persistence.types import ExactDecimal


_json_type = JSON().with_variant(JSONB(), "postgresql")


class FactorDatasetRecord(Base):
    """Persist one immutable dataset version and its source manifest."""

    __tablename__ = "factor_datasets"
    __table_args__ = (
        UniqueConstraint("dataset_key", "version", name="uq_factor_dataset_version"),
        CheckConstraint(
            "status IN ('draft', 'reviewed', 'approved', 'retired')",
            name="ck_factor_dataset_status",
        ),
        CheckConstraint(
            "status <> 'approved' OR redistribution_approved = true",
            name="ck_factor_dataset_approved_license",
        ),
        CheckConstraint(
            "length(content_sha256) = 64",
            name="ck_factor_dataset_digest_length",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    dataset_key: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    publisher: Mapped[str] = mapped_column(String(240), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    published_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    retrieved_on: Mapped[date] = mapped_column(Date, nullable=False)
    license_id: Mapped[str] = mapped_column(String(120), nullable=False)
    attribution: Mapped[str] = mapped_column(Text, nullable=False)
    redistribution_approved: Mapped[bool] = mapped_column(Boolean, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    methodology: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[list[str]] = mapped_column(_json_type, nullable=False, default=list)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    factors: Mapped[list["EmissionFactorRecord"]] = relationship(
        back_populates="dataset",
        cascade="save-update, merge",
        passive_deletes=True,
        order_by="EmissionFactorRecord.factor_id",
    )


class EmissionFactorRecord(Base):
    """Persist a factor as part of exactly one immutable dataset version."""

    __tablename__ = "emission_factors"
    __table_args__ = (
        CheckConstraint("CAST(value AS NUMERIC) >= 0", name="ck_emission_factor_non_negative"),
        CheckConstraint(
            "uncertainty_percent IS NULL OR CAST(uncertainty_percent AS NUMERIC) >= 0",
            name="ck_emission_factor_uncertainty_non_negative",
        ),
        CheckConstraint(
            "effective_until IS NULL OR effective_until > effective_from",
            name="ck_emission_factor_effective_range",
        ),
        CheckConstraint(
            "status IN ('draft', 'reviewed', 'approved', 'retired')",
            name="ck_emission_factor_status",
        ),
        CheckConstraint(
            "status <> 'approved' OR redistribution_approved = true",
            name="ck_emission_factor_approved_license",
        ),
        UniqueConstraint("dataset_record_id", "factor_id", name="uq_dataset_factor_key"),
        Index(
            "ix_emission_factor_lookup",
            "category",
            "activity_key",
            "geography",
            "status",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    factor_id: Mapped[str] = mapped_column(String(160), nullable=False)
    dataset_record_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("factor_datasets.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    activity_key: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[Decimal] = mapped_column(ExactDecimal(), nullable=False)
    input_unit: Mapped[str] = mapped_column(String(80), nullable=False)
    output_unit: Mapped[str] = mapped_column(String(80), nullable=False)
    geography: Mapped[str] = mapped_column(String(120), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    scope: Mapped[str] = mapped_column(String(120), nullable=False)
    boundary: Mapped[str] = mapped_column(Text, nullable=False)
    source_title: Mapped[str] = mapped_column(String(240), nullable=False)
    source_publisher: Mapped[str] = mapped_column(String(240), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_published_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    retrieved_on: Mapped[date] = mapped_column(Date, nullable=False)
    license_id: Mapped[str] = mapped_column(String(120), nullable=False)
    attribution: Mapped[str] = mapped_column(Text, nullable=False)
    redistribution_approved: Mapped[bool] = mapped_column(Boolean, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    gwp_basis: Mapped[str | None] = mapped_column(String(120), nullable=True)
    uncertainty_percent: Mapped[Decimal | None] = mapped_column(
        ExactDecimal(), nullable=True
    )
    assumptions: Mapped[list[str]] = mapped_column(
        _json_type, nullable=False, default=list
    )

    dataset: Mapped[FactorDatasetRecord] = relationship(back_populates="factors")
