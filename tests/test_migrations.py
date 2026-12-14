"""Smoke tests for the checked-in Alembic migration chain."""

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_initial_factor_catalog_migration_upgrades_clean_database(
    tmp_path,
    monkeypatch,
):
    database_path = tmp_path / "ecotrack-migrations.sqlite3"
    database_url = f"sqlite+pysqlite:///{database_path}"
    monkeypatch.setenv("ECOTRACK_DATABASE_URL", database_url)

    config = Config("alembic.ini")
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        assert "factor_datasets" in inspector.get_table_names()
        assert "emission_factors" in inspector.get_table_names()
        assert "alembic_version" in inspector.get_table_names()

        dataset_columns = {
            column["name"] for column in inspector.get_columns("factor_datasets")
        }
        assert {
            "dataset_key",
            "version",
            "content_sha256",
            "redistribution_approved",
        }.issubset(dataset_columns)

        command.downgrade(config, "base")
        downgraded_tables = set(inspect(engine).get_table_names())
        assert "factor_datasets" not in downgraded_tables
        assert "emission_factors" not in downgraded_tables
    finally:
        engine.dispose()
