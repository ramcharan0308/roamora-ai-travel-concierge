import os
from pathlib import Path
from typing import Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

DEFAULT_LOCAL_DB = f"sqlite+aiosqlite:///{(Path.cwd() / 'data' / 'roamora.db').as_posix()}"


def _strip_asyncpg_incompatible_params(url: str) -> Tuple[str, bool]:
    """Strip sslmode/channel_binding query params for asyncpg and return (clean_url, ssl_required)."""
    parsed = urlparse(url)
    params = parse_qsl(parsed.query, keep_blank_values=True)
    ssl_required = False
    kept = []
    for k, v in params:
        kl = k.lower()
        if kl == "sslmode":
            if v.lower() in ("require", "verify-ca", "verify-full"):
                ssl_required = True
            continue
        if kl == "channel_binding":
            continue
        kept.append((k, v))
    clean = urlunparse(parsed._replace(query=urlencode(kept)))
    return clean, ssl_required


def get_database_url_and_ssl() -> Tuple[str, bool]:
    url = os.getenv("DATABASE_URL")
    if url:
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql+asyncpg://"):
            return _strip_asyncpg_incompatible_params(url)
        return url, False
    if Path("/app/data").exists():
        return "sqlite+aiosqlite:////app/data/roamora.db", False
    Path("data").mkdir(parents=True, exist_ok=True)
    return DEFAULT_LOCAL_DB, False


def get_database_url() -> str:
    url, _ = get_database_url_and_ssl()
    return url


def get_sync_database_url() -> str:
    raw = os.getenv("DATABASE_URL")
    if raw:
        if raw.startswith("sqlite+aiosqlite://"):
            return raw.replace("sqlite+aiosqlite://", "sqlite://", 1)
        if raw.startswith("postgresql+asyncpg://"):
            return raw.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
        if raw.startswith("postgres://"):
            return raw.replace("postgres://", "postgresql+psycopg://", 1)
        if raw.startswith("postgresql://"):
            return raw.replace("postgresql://", "postgresql+psycopg://", 1)
        return raw
    url = get_database_url()
    if url.startswith("sqlite+aiosqlite://"):
        return url.replace("sqlite+aiosqlite://", "sqlite://", 1)
    return url
