# Roamora MCP Architecture

**Status:** Implemented & Verified (Phase 4)  
**Server:** `FastMCP("Roamora")` (`fastmcp==4.2.6`, `mcp==2.3.0`)  
**Client:** `RoamoraMCPClient` (`backend/mcp_client.py`)

---

## 1. Why MCP & Transport Choice

- **Protocol Boundary:** Separates travel tool execution, external API keys, and deterministic validation from the FastAPI/LangGraph orchestration layer.
- **Transport Decision:** **Streamable HTTP** (`stateless_http=True`, `http://mcp:8001/mcp`) inside Docker Compose for private service-to-service communication, plus **stdio** (`python -m backend.mcp_server --transport stdio`) for external local MCP clients.
- **Client Selection:** Native `fastmcp.Client` (`fastmcp==4.2.6`) wrapped in `RoamoraMCPClient`, avoiding unnecessary `langchain-mcp-adapters` version churn against `langchain-core==1.9.0`.

---

## 2. Docker Networking & Security Boundaries

- **`roamora-mcp`** runs as a dedicated container on the private Compose network (`expose: ["8001"]`, **no host port published**), with `GET /health` readiness check.
- **`roamora-backend`** connects internally to `MCP_SERVER_URL=http://mcp:8001/mcp` (`depends_on: mcp: condition: service_healthy`).
- **Least-Privilege Safeguards:**
  - `ALLOWED_MCP_TOOLS` explicit allowlist; unknown tool names raise `MCPClientError`.
  - `MCP_SERVER_URL` is server-configured (never user- or LLM-controlled).
  - Concurrency bounded by `asyncio.Semaphore(MCP_MAX_CONCURRENT_CALLS)` and per-call `MCP_TOOL_TIMEOUT_SECONDS`.
  - External API descriptions are sanitized (`_sanitize_text`) and treated as untrusted data.

---

## 3. External MCP Client Interoperability (Stdio)

To connect a local compatible MCP client (note: external desktop clients such as Claude Desktop were not separately tested in this phase):

```bash
python -m backend.mcp_server --transport stdio
```

Example client config:
```json
{
  "mcpServers": {
    "roamora": {
      "command": "python",
      "args": ["-m", "backend.mcp_server", "--transport", "stdio"],
      "env": {
        "TRAVEL_DATA_MODE": "fixture"
      }
    }
  }
}
```
*(In stdio mode, `show_banner=False` keeps stdout clean for JSON-RPC frames.)*
