import os
from pathlib import Path

DEFAULT_LOCAL_DB = f"sqlite+aiosqlite:///{(Path.cwd() / 'data' / 'roamora.db').as_posix()}"


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url
    if Path("/app/data").exists():
        return "sqlite+aiosqlite:////app/data/roamora.db"
    Path("data").mkdir(parents=True, exist_ok=True)
    return DEFAULT_LOCAL_DB


def get_sync_database_url() -> str:
    url = get_database_url()
    if url.startswith("sqlite+aiosqlite://"):
        return url.replace("sqlite+aiosqlite://", "sqlite://", 1)
    if url.startswith("postgresql+asyncpg://"):
        return url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url
