"""Sentrix v2 — Async database engine, session factory, and helpers.

Supports both **PostgreSQL** (via ``asyncpg``) and **SQLite** (via
``aiosqlite``) depending on the resolved configuration URL.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

logger = logging.getLogger("sentrix.db")


# ── Declarative Base ─────────────────────────────────────────────────────

class Base(DeclarativeBase):
    """SQLAlchemy 2.0 declarative base for all Sentrix models."""


# ── Engine & Session Factory ─────────────────────────────────────────────

_settings = get_settings()
_db_url = _settings.database_url_resolved

# Tune pool parameters depending on the backend.
_is_sqlite = _db_url.startswith("sqlite")

_engine_kwargs: dict = {
    "echo": _settings.DEBUG,
}

if _is_sqlite:
    # SQLite does not support pool configuration.
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
    logger.info("Initialising async SQLite engine")
else:
    _engine_kwargs.update(
        {
            "pool_size": 10,
            "max_overflow": 20,
            "pool_pre_ping": True,
            "pool_recycle": 300,
        }
    )
    logger.info("Initialising async PostgreSQL engine")

engine = create_async_engine(_db_url, **_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ── FastAPI Dependency ───────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an ``AsyncSession`` for a single request, then close it.

    Usage::

        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            logger.exception("Database session rolled back due to error")
            raise
        finally:
            await session.close()


# ── Table Initialisation ────────────────────────────────────────────────

async def init_db() -> None:
    """Create all tables defined on :attr:`Base.metadata`.

    This is a convenience helper for first-run / development.  In
    production, prefer Alembic migrations.
    """
    logger.info("Creating database tables …")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created successfully")
