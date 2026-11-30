"""SQLAlchemy engine and session management with PostgreSQL primary and SQLite fallback."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from config.settings import DATABASE_URL
from database.models import Base


def build_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine for PostgreSQL or SQLite."""
    url = database_url or DATABASE_URL
    connect_args = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    engine = create_engine(url, echo=False, future=True, pool_pre_ping=True, connect_args=connect_args)

    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, connection_record):  # type: ignore[no-untyped-def]
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


_DEFAULT_ENGINE: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine(database_url: str | None = None) -> Engine:
    """Return a cached default engine or build one for a custom URL."""
    global _DEFAULT_ENGINE, _SessionLocal
    if database_url is not None:
        return build_engine(database_url)
    if _DEFAULT_ENGINE is None:
        _DEFAULT_ENGINE = build_engine(DATABASE_URL)
        _SessionLocal = sessionmaker(bind=_DEFAULT_ENGINE, autoflush=False, autocommit=False, expire_on_commit=False)
    return _DEFAULT_ENGINE


def init_db(engine: Engine | None = None) -> Engine:
    """Create all database tables if they do not exist."""
    target_engine = engine or get_engine()
    Base.metadata.create_all(bind=target_engine)
    return target_engine


@contextmanager
def get_session(engine: Engine | None = None) -> Generator[Session, None, None]:
    """Provide a transactional database session scope."""
    target_engine = engine or get_engine()
    factory = sessionmaker(bind=target_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
