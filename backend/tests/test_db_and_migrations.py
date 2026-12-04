from pathlib import Path
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from backend.db.models import Base, ChatMessage, ChatSession, ItineraryRecord
from backend.db.session import close_db, get_session_factory


def test_alembic_fresh_upgrade_and_downgrade(tmp_path, monkeypatch):
    db_file = tmp_path / "test_mig.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")

    backend_dir = Path(__file__).resolve().parent.parent
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    command.upgrade(cfg, "head")
    sync_engine = create_engine(f"sqlite:///{db_file.as_posix()}")
    tables = set(inspect(sync_engine).get_table_names())
    assert {"chat_sessions", "chat_messages", "itineraries"}.issubset(tables)

    command.downgrade(cfg, "base")
    tables_after = set(inspect(sync_engine).get_table_names())
    assert "chat_sessions" not in tables_after

    command.upgrade(cfg, "head")
    tables_re = set(inspect(sync_engine).get_table_names())
    assert {"chat_sessions", "chat_messages", "itineraries"}.issubset(tables_re)
    sync_engine.dispose()


@pytest.mark.asyncio
async def test_sqlite_foreign_keys_and_cascade_delete(tmp_path, monkeypatch):
    await close_db()
    db_file = tmp_path / "test_fk.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")

    backend_dir = Path(__file__).resolve().parent.parent
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    command.upgrade(cfg, "head")

    factory = get_session_factory()
    async with factory() as db:
        s = ChatSession(id="s-fk-1", owner_id="owner-1", title="Test")
        db.add(s)
        db.add(ChatMessage(id="m-fk-1", session_id="s-fk-1", role="user", content="hi", sequence_no=1))
        db.add(
            ItineraryRecord(
                id="i-fk-1", session_id="s-fk-1", version=1, variant="balanced",
                itinerary_json={}, total_estimated_inr=1000, validation_status="valid"
            )
        )
        await db.commit()

    async with factory() as db:
        await db.execute(text("DELETE FROM chat_sessions WHERE id = 's-fk-1'"))
        await db.commit()

    async with factory() as db:
        m_count = (await db.execute(text("SELECT COUNT(*) FROM chat_messages WHERE session_id = 's-fk-1'"))).scalar_one()
        i_count = (await db.execute(text("SELECT COUNT(*) FROM itineraries WHERE session_id = 's-fk-1'"))).scalar_one()
        assert m_count == 0
        assert i_count == 0

    await close_db()
