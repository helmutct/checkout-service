"""SQLAlchemy engine and session — pluggable persistence layer.

The engine is configured from ``settings.database_url``. SQLite is the default
for zero-setup local runs; swapping to Postgres is a one-line change to the
env var. The rest of the application is unaware of which backend is in use.
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()

# ``check_same_thread`` is a SQLite-only knob; for other backends it is
# silently ignored. SQLAlchemy 2.x emits no deprecation here.
_connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)

engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    """Declarative base shared by all ORM models."""


def get_db() -> Iterator[Session]:
    """FastAPI dependency that yields a request-scoped database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables for any model registered on ``Base``.

    Called once at startup. For a more complex schema, this would be replaced
    by Alembic migrations.
    """
    # Import models so they register with ``Base.metadata`` before create_all.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
