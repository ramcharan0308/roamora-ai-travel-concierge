from __future__ import annotations

import os
from pathlib import Path
import tempfile

from alembic import command
from alembic.config import Config


def run_migrations_on_startup() -> None:
    """Run Alembic upgrade head safely with a file lock to avoid multi-worker races."""
    backend_dir = Path(__file__).resolve().parent.parent
    alembic_ini = backend_dir / "alembic.ini"
    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    lock_path = Path(tempfile.gettempdir()) / "roamora_alembic.lock"
    with open(lock_path, "w") as lock_file:
        if os.name == "posix":
            import fcntl
            fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            command.upgrade(cfg, "head")
        finally:
            if os.name == "posix":
                import fcntl
                fcntl.flock(lock_file, fcntl.LOCK_UN)
