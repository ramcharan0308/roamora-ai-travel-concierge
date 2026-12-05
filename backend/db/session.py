from __future__ import annotations

from typing import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from .config import get_database_url_and_ssl

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _configure_sqlite(dbapi_conn, _connection_record) -> None:
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        url, ssl_required = get_database_url_and_ssl()
        if url.startswith("sqlite"):
            _engine = create_async_engine(url, echo=False, future=True, connect_args={"timeout": 15})
            event.listen(_engine.sync_engine, "connect", _configure_sqlite)
        else:
            connect_args = {"ssl": "require"} if ssl_required else {}
            _engine = create_async_engine(
                url,
                echo=False,
                future=True,
                pool_size=3,
                max_overflow=2,
                pool_pre_ping=True,
                pool_recycle=300,
                connect_args=connect_args,
            )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(get_engine(), expire_on_commit=False, class_=AsyncSession)
    return _session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def close_db() -> None:
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_factory = None
