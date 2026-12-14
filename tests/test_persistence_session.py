"""Tests for database engine configuration and versioned factor persistence."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from ecotrack.datasets import DatasetStatus, FactorDataset
from ecotrack.factors import EmissionFactor, FactorStatus
from ecotrack.persistence import (
    create_database_engine,
    create_session_factory,
)
from ecotrack.persistence.factor_datasets import save_factor_dataset
from ecotrack.persistence.models import Base


def make_dataset(version: str) -> FactorDataset:
    factor = EmissionFactor(
        factor_id="grid-electricity",
        dataset_id="ng-grid",
        dataset_version=version,
        category="energy",
        activity_key="grid_electricity",
        value=Decimal("0.452"),
        input_unit="kWh",
        output_unit="kg_co2e",
        geography="NG",
        effective_from=date(2026, 1, 1),
        effective_until=date(2027, 1, 1),
        scope="Scope 2",
        boundary="location-based grid generation",
        source_title="Example factor source",
        source_publisher="Example publisher",
        source_url="https://example.org/factors",
        retrieved_on=date(2026, 12, 14),
        license_id="CC-BY-4.0",
        attribution="Example attribution",
        redistribution_approved=True,
        status=FactorStatus.APPROVED,
    )
    return FactorDataset(
        dataset_id="ng-grid",
        version=version,
        title="Nigeria grid factors",
        publisher="Example publisher",
        source_url="https://example.org/factors",
        published_on=date(2026, 1, 1),
        retrieved_on=date(2026, 12, 14),
        license_id="CC-BY-4.0",
        attribution="Example attribution",
        redistribution_approved=True,
        factors=(factor,),
        status=DatasetStatus.APPROVED,
    )


def test_database_url_is_required(monkeypatch):
    monkeypatch.delenv("ECOTRACK_DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="must be configured"):
        create_database_engine()


def test_postgres_requires_psycopg_three():
    with pytest.raises(ValueError, match=r"postgresql\+psycopg"):
        create_database_engine("postgresql://user:secret@localhost/ecotrack")


def test_unsupported_database_backend_is_rejected():
    with pytest.raises(ValueError, match="Only PostgreSQL"):
        create_database_engine("mysql+pymysql://user:secret@localhost/ecotrack")


def test_sqlite_test_engine_and_session_factory_work():
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    try:
        Base.metadata.create_all(engine)
        factory = create_session_factory(engine)
        with factory() as session:
            assert isinstance(session, Session)
    finally:
        engine.dispose()


def test_same_factor_key_can_exist_in_multiple_dataset_versions():
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    try:
        Base.metadata.create_all(engine)
        factory = create_session_factory(engine)
        with factory.begin() as session:
            save_factor_dataset(session, make_dataset("2026.1"))
            save_factor_dataset(session, make_dataset("2027.1"))
    finally:
        engine.dispose()
