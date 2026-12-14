"""Persistence operations for immutable factor dataset versions."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ecotrack.datasets import DatasetStatus, FactorDataset
from ecotrack.factors import EmissionFactor, FactorStatus
from ecotrack.persistence.models import EmissionFactorRecord, FactorDatasetRecord


class FactorDatasetNotFoundError(LookupError):
    """Raised when a dataset key/version pair is not stored."""


class FactorDatasetIntegrityError(RuntimeError):
    """Raised when persisted dataset content no longer matches its digest."""


def save_factor_dataset(session: Session, dataset: FactorDataset) -> FactorDatasetRecord:
    """Insert a new dataset version and all its factors in the caller's transaction.

    This function flushes but never commits. The caller owns the transaction
    boundary. Existing dataset versions are not updated or replaced.
    """
    if not isinstance(dataset, FactorDataset):
        raise TypeError("dataset must be a FactorDataset.")

    record = FactorDatasetRecord(
        dataset_key=dataset.dataset_id,
        version=dataset.version,
        title=dataset.title,
        publisher=dataset.publisher,
        source_url=dataset.source_url,
        published_on=dataset.published_on,
        retrieved_on=dataset.retrieved_on,
        license_id=dataset.license_id,
        attribution=dataset.attribution,
        redistribution_approved=dataset.redistribution_approved,
        # Stage the parent as draft so factor rows can be inserted first.
        # The final status transition is validated by the database migration.
        status=DatasetStatus.DRAFT.value,
        methodology=dataset.methodology,
        notes=list(dataset.notes),
        content_sha256=dataset.content_sha256,
        factors=[
            EmissionFactorRecord(
                factor_id=factor.factor_id,
                category=factor.category,
                activity_key=factor.activity_key,
                value=factor.value,
                input_unit=factor.input_unit,
                output_unit=factor.output_unit,
                geography=factor.geography,
                effective_from=factor.effective_from,
                effective_until=factor.effective_until,
                scope=factor.scope,
                boundary=factor.boundary,
                source_title=factor.source_title,
                source_publisher=factor.source_publisher,
                source_url=factor.source_url,
                source_published_on=factor.source_published_on,
                retrieved_on=factor.retrieved_on,
                license_id=factor.license_id,
                attribution=factor.attribution,
                redistribution_approved=factor.redistribution_approved,
                status=factor.status.value,
                gwp_basis=factor.gwp_basis,
                uncertainty_percent=factor.uncertainty_percent,
                assumptions=list(factor.assumptions),
            )
            for factor in dataset.factors
        ],
    )
    session.add(record)
    session.flush()
    record.status = dataset.status.value
    session.flush()
    return record


def load_factor_dataset(
    session: Session,
    *,
    dataset_id: str,
    version: str,
) -> FactorDataset:
    """Load a dataset version and verify its canonical content fingerprint."""
    statement = (
        select(FactorDatasetRecord)
        .where(
            FactorDatasetRecord.dataset_key == dataset_id,
            FactorDatasetRecord.version == version,
        )
        .options(selectinload(FactorDatasetRecord.factors))
    )
    record = session.scalar(statement)
    if record is None:
        raise FactorDatasetNotFoundError(
            f"Factor dataset {dataset_id!r} version {version!r} was not found."
        )

    factors = tuple(
        EmissionFactor(
            factor_id=item.factor_id,
            dataset_id=record.dataset_key,
            dataset_version=record.version,
            category=item.category,
            activity_key=item.activity_key,
            value=item.value,
            input_unit=item.input_unit,
            output_unit=item.output_unit,
            geography=item.geography,
            effective_from=item.effective_from,
            effective_until=item.effective_until,
            scope=item.scope,
            boundary=item.boundary,
            source_title=item.source_title,
            source_publisher=item.source_publisher,
            source_url=item.source_url,
            source_published_on=item.source_published_on,
            retrieved_on=item.retrieved_on,
            license_id=item.license_id,
            attribution=item.attribution,
            redistribution_approved=item.redistribution_approved,
            status=FactorStatus(item.status),
            gwp_basis=item.gwp_basis,
            uncertainty_percent=item.uncertainty_percent,
            assumptions=tuple(item.assumptions),
        )
        for item in record.factors
    )
    dataset = FactorDataset(
        dataset_id=record.dataset_key,
        version=record.version,
        title=record.title,
        publisher=record.publisher,
        source_url=record.source_url,
        published_on=record.published_on,
        retrieved_on=record.retrieved_on,
        license_id=record.license_id,
        attribution=record.attribution,
        redistribution_approved=record.redistribution_approved,
        factors=factors,
        status=DatasetStatus(record.status),
        methodology=record.methodology,
        notes=tuple(record.notes),
    )
    if dataset.content_sha256 != record.content_sha256:
        raise FactorDatasetIntegrityError(
            "Persisted factor dataset content does not match its stored digest."
        )
    return dataset
