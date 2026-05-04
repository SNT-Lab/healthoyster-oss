"""Database session factory.

Uses lazy engine creation so each service reads DATABASE_URL from its own
environment at first use, not at import time. This is critical because
the compliance agent uses a restricted DB role (compliance:compliance)
while the API uses the main postgres user.
"""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

_engine = None
_session_factory = None


def _get_engine():
    global _engine
    if _engine is None:
        database_url = os.environ.get(
            "DATABASE_URL",
            "postgresql+asyncpg://postgres:postgres@postgres:5432/healthoyster",
        )
        log_level = os.environ.get("LOG_LEVEL", "INFO")
        _engine = create_async_engine(
            database_url,
            echo=log_level == "DEBUG",
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
        )
    return _engine


def _get_session_factory():
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            _get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    factory = _get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
