from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

MCP_ALLOWED_ENV_KEYS = (
    "PATH",
    "PYTHONPATH",
    "PYTHONUNBUFFERED",
    "PYTHONDONTWRITEBYTECODE",
    "GEOAPIFY_KEY",
    "GOOGLE_MAPS_API_KEY",
    "TRAVEL_DATA_MODE",
    "LOG_LEVEL",
)


def _build_mcp_env() -> dict[str, str]:
    """Pass only travel/runtime variables to MCP; never pass LLM, DB, or auth secrets."""
    env = {k: os.environ[k] for k in MCP_ALLOWED_ENV_KEYS if k in os.environ}
    env["MCP_HOST"] = "127.0.0.1"
    env["MCP_PORT"] = os.getenv("MCP_INTERNAL_PORT", "8001")
    env.setdefault("PYTHONPATH", "/app")
    env.setdefault("PYTHONUNBUFFERED", "1")
    return env


def _wait_for_mcp_health(url: str, timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.25)
    raise RuntimeError(f"Loopback MCP server failed health check at {url} within {timeout_s}s.")


def main() -> int:
    mcp_port = os.getenv("MCP_INTERNAL_PORT", "8001")
    os.environ.setdefault("MCP_SERVER_URL", f"http://127.0.0.1:{mcp_port}/mcp")

    mcp_proc = subprocess.Popen(
        [sys.executable, "-m", "backend.mcp_server", "--host", "127.0.0.1", "--port", mcp_port],
        env=_build_mcp_env(),
    )

    api_proc: subprocess.Popen[bytes] | None = None

    def _shutdown(_signum: int, _frame: object) -> None:
        for proc in (api_proc, mcp_proc):
            if proc is not None and proc.poll() is None:
                proc.terminate()
        for proc in (api_proc, mcp_proc):
            if proc is not None and proc.poll() is None:
                try:
                    proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    proc.kill()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    try:
        _wait_for_mcp_health(f"http://127.0.0.1:{mcp_port}/health", timeout_s=25.0)
        port = os.getenv("PORT", "8000")
        api_proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.server:app",
                "--host",
                "0.0.0.0",
                "--port",
                port,
                "--workers",
                "1",
            ],
        )
        while True:
            api_code = api_proc.poll()
            mcp_code = mcp_proc.poll()
            if api_code is not None:
                _shutdown(signal.SIGTERM, None)
                return api_code
            if mcp_code is not None:
                _shutdown(signal.SIGTERM, None)
                return mcp_code or 1
            time.sleep(0.5)
    finally:
        _shutdown(signal.SIGTERM, None)


if __name__ == "__main__":
    raise SystemExit(main())
