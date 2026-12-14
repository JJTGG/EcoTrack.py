"""Database engine and session-factory construction."""

import os

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker


def create_database_engine(database_url: str | None = None) -> Engine:
    """Create an engine from an explicit URL or ECOTRACK_DATABASE_URL.

    PostgreSQL connections must use Psycopg 3. SQLite is accepted for isolated
    tests only. The function never logs or returns credentials.
    """
    resolved_url = (
        database_url
        if database_url is not None
        else os.environ.get("ECOTRACK_DATABASE_URL", "")
    ).strip()
    if not resolved_url:
        raise RuntimeError("ECOTRACK_DATABASE_URL must be configured.")

    parsed = make_url(resolved_url)
    if parsed.get_backend_name() == "postgresql":
        if parsed.drivername != "postgresql+psycopg":
            raise ValueError(
                "PostgreSQL connections must use the postgresql+psycopg driver."
            )
        return create_engine(resolved_url, pool_pre_ping=True, future=True)

    if parsed.get_backend_name() == "sqlite":
        return create_engine(resolved_url, future=True)

    raise ValueError("Only PostgreSQL with Psycopg 3 or SQLite test URLs are supported.")


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create sessions without taking ownership of commits."""
    return sessionmaker(
        bind=engine,
        class_=Session,
        autoflush=False,
        expire_on_commit=False,
    )
