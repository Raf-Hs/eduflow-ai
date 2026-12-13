"""Database engine, session factory and declarative base.

EduFlow AI runs on PostgreSQL (with pgvector) in Docker and falls back to
SQLite for zero-setup local development and tests. The ORM layer is written so
the same models work on both.
"""

from collections.abc import Generator
import json
from typing import Any

from sqlalchemy import Text, TypeDecorator, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

try:  # pgvector is only meaningful on PostgreSQL
    from pgvector.sqlalchemy import Vector
except Exception:  # pragma: no cover - optional dependency
    Vector = None  # type: ignore[assignment]


class Base(DeclarativeBase):
    pass


class EmbeddingType(TypeDecorator):
    """Portable embedding column.

    On PostgreSQL this is a native ``pgvector`` column used for ANN search.
    On SQLite the vector is stored as JSON text and compared in Python.
    """

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql" and Vector is not None:
            return dialect.type_descriptor(Vector(settings.embedding_dimension))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        if dialect.name == "postgresql":
            return list(value)
        return json.dumps(list(value))

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            return json.loads(value)
        return list(value)


def _create_engine() -> Any:
    kwargs: dict[str, Any] = {"pool_pre_ping": True, "future": True}
    if settings.database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    engine = create_engine(settings.database_url, **kwargs)
    if settings.database_url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _sqlite_pragmas(dbapi_connection: Any, _record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            dbapi_connection.commit()
            cursor.close()

    return engine


engine = _create_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables when migrations have not been applied (SQLite dev mode)."""
    from app import models  # noqa: F401  (register metadata)

    Base.metadata.create_all(bind=engine)
