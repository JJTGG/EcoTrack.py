"""Tests for factor dataset persistence and integrity verification."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ecotrack.datasets import DatasetStatus, FactorDataset
from ecotrack.factors import EmissionFactor, FactorStatus
from ecotrack.persistence import Base
from ecotrack.persistence.factor_datasets import (
    FactorDatasetIntegrityError,
    FactorDatasetNotFoundError,
    load_factor_dataset,
    save_factor_dataset,
)
from ecotrack.persistence.models import FactorDatasetRecord


@pytest.fixture
def session():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as current:
        yield current
    engine.dispose()


def make_factor(**overrides):
    values = {
        "factor_id": "ng-electricity-2026",
        "dataset_id": "ng-grid",
        "dataset_version": "2026.1",
        "category": "energy",
        "activity_key": "grid_electricity",
        "value": Decimal("0.452000000000000000123"),
        "input_unit": "kWh",
        "output_unit": "kg_co2e",
        "geography": "NG",
        "effective_from": date(2026, 1, 1),
        "effective_until": date(2027, 1, 1),
        "scope": "Scope 2",
        "boundary": "generation-based location average",
        "source_title": "Example national electricity dataset",
        "source_publisher": "Example publisher",
        "source_url": "https://example.org/factors",
        "retrieved_on": date(2026, 12, 14),
        "license_id": "CC-BY-4.0",
        "attribution": "Example attribution",
        "redistribution_approved": True,
        "status": FactorStatus.APPROVED,
        "uncertainty_percent": Decimal("2.125000000000000001"),
        "assumptions": ("assumption-a", "assumption-b"),
    }
    values.update(overrides)
    return EmissionFactor(**values)


def make_dataset():
    factor = make_factor()
    return FactorDataset(
        dataset_id="ng-grid",
        version="2026.1",
        title="Example national electricity dataset",
        publisher="Example publisher",
        source_url="https://example.org/factors",
        published_on=date(2026, 1, 1),
        retrieved_on=date(2026, 12, 14),
        license_id="CC-BY-4.0",
        attribution="Example attribution",
        redistribution_approved=True,
        factors=(factor,),
        status=DatasetStatus.APPROVED,
        methodology="Exact decimal round-trip fixture.",
        notes=("reviewed", "test fixture"),
    )


def test_dataset_round_trip_preserves_exact_decimal_and_digest(session):
    original = make_dataset()

    save_factor_dataset(session, original)
    session.commit()

    restored = load_factor_dataset(
        session,
        dataset_id="ng-grid",
        version="2026.1",
    )

    assert restored == original
    assert restored.content_sha256 == original.content_sha256
    assert restored.factors[0].value == Decimal("0.452000000000000000123")
    assert restored.factors[0].uncertainty_percent == Decimal(
        "2.125000000000000001"
    )


def test_dataset_version_is_not_overwritten(session):
    dataset = make_dataset()
    save_factor_dataset(session, dataset)
    session.commit()

    with pytest.raises(IntegrityError):
        save_factor_dataset(session, dataset)
    session.rollback()


def test_missing_dataset_version_raises_domain_error(session):
    with pytest.raises(FactorDatasetNotFoundError):
        load_factor_dataset(
            session,
            dataset_id="missing",
            version="1.0",
        )


def test_stored_digest_mismatch_is_detected(session):
    dataset = make_dataset()
    save_factor_dataset(session, dataset)
    session.commit()

    record = session.query(FactorDatasetRecord).one()
    record.content_sha256 = "0" * 64
    session.commit()

    with pytest.raises(FactorDatasetIntegrityError):
        load_factor_dataset(
            session,
            dataset_id="ng-grid",
            version="2026.1",
        )


def test_repository_does_not_commit_callers_transaction(session):
    dataset = make_dataset()
    save_factor_dataset(session, dataset)

    assert session.in_transaction()
    assert session.query(FactorDatasetRecord).count() == 1

    session.rollback()

    assert session.query(FactorDatasetRecord).count() == 0
