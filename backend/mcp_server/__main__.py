from __future__ import annotations

import argparse
import os
import uvicorn

from .server import http_app, mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Roamora FastMCP Server")
    parser.add_argument(
        "--transport",
        choices=["streamable-http", "stdio"],
        default=os.getenv("MCP_TRANSPORT", "streamable-http"),
    )
    parser.add_argument("--host", default=os.getenv("MCP_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MCP_PORT") or os.getenv("PORT") or "8001"))
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run(transport="stdio", show_banner=False)
    else:
        uvicorn.run(http_app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
