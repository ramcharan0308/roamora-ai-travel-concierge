from __future__ import annotations

import asyncio
import json
import os
import time
from typing import Any, Dict, FrozenSet, List, Optional
import uuid

from fastmcp import Client

ALLOWED_MCP_TOOLS: FrozenSet[str] = frozenset(
    {
        "geocode",
        "search_places",
        "search_stays",
        "search_restaurants",
        "search_transport",
        "get_weather",
        "calculate_route",
        "estimate_cost",
        "check_budget",
        "validate_itinerary",
        "estimate_route_matrix",
    }
)


class MCPClientError(RuntimeError):
    """Sanitized MCP client error."""


def _parse_tool_result(result: Any) -> Dict[str, Any]:
    if getattr(result, "is_error", False):
        raise MCPClientError("MCP tool returned an error result.")

    structured = getattr(result, "structured_content", None)
    if isinstance(structured, dict):
        if "result" in structured and len(structured) == 1 and isinstance(structured["result"], dict):
            return structured["result"]
        return structured

    content = getattr(result, "content", None) or []
    for block in content:
        text = getattr(block, "text", None)
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
                return {"result": parsed}
            except json.JSONDecodeError:
                return {"text": text}
    return {}


class RoamoraMCPClient:
    """Centralized asynchronous MCP client for Roamora travel tools."""

    def __init__(
        self,
        server_url: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        max_concurrent_calls: Optional[int] = None,
    ) -> None:
        self.server_url = server_url or os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8001/mcp")
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else float(os.getenv("MCP_TOOL_TIMEOUT_SECONDS", "15.0"))
        )
        max_conc = (
            max_concurrent_calls
            if max_concurrent_calls is not None
            else int(os.getenv("MCP_MAX_CONCURRENT_CALLS", "5"))
        )
        self._semaphore = asyncio.Semaphore(max(1, max_conc))

    async def list_travel_tools(self) -> List[str]:
        try:
            async with Client(self.server_url, timeout=self.timeout_seconds) as client:
                tools = await asyncio.wait_for(client.list_tools(), timeout=self.timeout_seconds)
                return [t.name for t in tools if t.name in ALLOWED_MCP_TOOLS]
        except Exception as e:
            raise MCPClientError(f"MCP tool discovery failed: {type(e).__name__}") from e

    async def call_travel_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        *,
        correlation_id: Optional[str] = None,
        trace_sink: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        if tool_name not in ALLOWED_MCP_TOOLS:
            raise MCPClientError(f"Tool '{tool_name}' is not in the Roamora MCP allowlist.")

        cid = correlation_id or uuid.uuid4().hex[:12]
        t0 = time.perf_counter()
        async with self._semaphore:
            try:
                async with Client(self.server_url, timeout=self.timeout_seconds) as client:
                    raw = await asyncio.wait_for(
                        client.call_tool(tool_name, arguments),
                        timeout=self.timeout_seconds,
                    )
                parsed = _parse_tool_result(raw)
                dur_ms = int((time.perf_counter() - t0) * 1000)
                if trace_sink is not None:
                    trace_sink.append(
                        {
                            "tool_name": tool_name,
                            "duration_ms": dur_ms,
                            "status": "ok" if parsed.get("ok", True) else "error",
                            "source": parsed.get("source", parsed.get("method", "mcp")),
                            "fallback_used": bool(parsed.get("fallback_used", False)),
                            "correlation_id": cid,
                        }
                    )
                return parsed
            except Exception as e:
                dur_ms = int((time.perf_counter() - t0) * 1000)
                if trace_sink is not None:
                    trace_sink.append(
                        {
                            "tool_name": tool_name,
                            "duration_ms": dur_ms,
                            "status": "failed",
                            "source": "mcp_client",
                            "fallback_used": False,
                            "correlation_id": cid,
                            "error": type(e).__name__,
                        }
                    )
                raise MCPClientError(f"MCP call '{tool_name}' failed ({type(e).__name__}).") from e

    async def geocode(self, location_query: str, destination_context: Optional[str] = None, **kw) -> Dict[str, Any]:
        args: Dict[str, Any] = {"location_query": location_query}
        if destination_context:
            args["destination_context"] = destination_context
        return await self.call_travel_tool("geocode", args, **kw)

    async def search_places(self, destination: str, **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool(
            "search_places", {"destination": destination, **kwargs}, correlation_id=correlation_id, trace_sink=trace_sink
        )

    async def search_stays(self, destination: str, **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool(
            "search_stays", {"destination": destination, **kwargs}, correlation_id=correlation_id, trace_sink=trace_sink
        )

    async def search_restaurants(self, destination: str, **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool(
            "search_restaurants", {"destination": destination, **kwargs}, correlation_id=correlation_id, trace_sink=trace_sink
        )

    async def search_transport(self, origin: str, destination: str, **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool(
            "search_transport",
            {"origin": origin, "destination": destination, **kwargs},
            correlation_id=correlation_id,
            trace_sink=trace_sink,
        )

    async def get_weather(self, **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool("get_weather", kwargs, correlation_id=correlation_id, trace_sink=trace_sink)

    async def calculate_route(self, **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool("calculate_route", kwargs, correlation_id=correlation_id, trace_sink=trace_sink)

    async def estimate_cost(self, candidate_id: str, **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool(
            "estimate_cost", {"candidate_id": candidate_id, **kwargs}, correlation_id=correlation_id, trace_sink=trace_sink
        )

    async def check_budget(self, itinerary_dict: Dict[str, Any], trip_request_dict: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool(
            "check_budget",
            {"itinerary_dict": itinerary_dict, "trip_request_dict": trip_request_dict, **kwargs},
            correlation_id=correlation_id,
            trace_sink=trace_sink,
        )

    async def validate_itinerary(self, itinerary_dict: Dict[str, Any], trip_request_dict: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        trace_sink = kwargs.pop("trace_sink", None)
        correlation_id = kwargs.pop("correlation_id", None)
        return await self.call_travel_tool(
            "validate_itinerary",
            {"itinerary_dict": itinerary_dict, "trip_request_dict": trip_request_dict, **kwargs},
            correlation_id=correlation_id,
            trace_sink=trace_sink,
        )
