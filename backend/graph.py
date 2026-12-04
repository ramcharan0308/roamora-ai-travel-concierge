from typing import Any, Dict, List, Optional, TypedDict
import json

from langchain_core.messages import HumanMessage
from langgraph.graph import END, StateGraph

try:
    from backend.llm_factory import extract_text_content, get_llm
    from backend.mcp_client import MCPClientError, RoamoraMCPClient
except ImportError:
    from llm_factory import extract_text_content, get_llm
    from mcp_client import MCPClientError, RoamoraMCPClient


class AgentState(TypedDict, total=False):
    destination: str
    coordinates: Optional[Dict[str, Any]]
    weather: Dict[str, Any]
    places: List[Dict[str, Any]]
    restaurants: List[Dict[str, Any]]
    route: Dict[str, Any]
    costs: Dict[str, Any]
    final_itinerary: str
    structured_itinerary: Dict[str, Any]
    mcp_trace: List[Dict[str, Any]]
    mcp_degraded: bool


def get_mcp_client() -> RoamoraMCPClient:
    return RoamoraMCPClient()


async def geocode_node(state: AgentState) -> Dict[str, Any]:
    client = get_mcp_client()
    trace = list(state.get("mcp_trace") or [])
    try:
        res = await client.geocode(state["destination"], trace_sink=trace)
        if res.get("ok"):
            return {
                "coordinates": {
                    "lat": res["lat"],
                    "lon": res["lon"],
                    "formatted": res.get("normalized_location", state["destination"]),
                },
                "mcp_trace": trace,
            }
        return {"coordinates": None, "mcp_trace": trace}
    except MCPClientError as e:
        return {"coordinates": None, "mcp_trace": trace, "mcp_degraded": True, "weather": {"error": str(e)}}


async def weather_node(state: AgentState) -> Dict[str, Any]:
    coords = state.get("coordinates")
    trace = list(state.get("mcp_trace") or [])
    if not coords:
        return {"weather": {"error": "No coordinates"}, "mcp_trace": trace}

    client = get_mcp_client()
    try:
        res = await client.get_weather(lat=coords["lat"], lon=coords["lon"], trace_sink=trace)
        raw = res.get("raw")
        if isinstance(raw, dict):
            raw["normalized"] = {k: v for k, v in res.items() if k != "raw"}
            return {"weather": raw, "mcp_trace": trace}
        return {"weather": res, "mcp_trace": trace}
    except MCPClientError as e:
        return {"weather": {"error": str(e)}, "mcp_trace": trace, "mcp_degraded": True}


async def places_node(state: AgentState) -> Dict[str, Any]:
    coords = state.get("coordinates")
    trace = list(state.get("mcp_trace") or [])
    if not coords:
        return {"places": [], "restaurants": [], "mcp_trace": trace}

    client = get_mcp_client()
    places_list: List[Dict[str, Any]] = []
    rests_list: List[Dict[str, Any]] = []
    degraded = bool(state.get("mcp_degraded", False))

    try:
        p_res = await client.search_places(
            destination=state["destination"],
            lat=coords["lat"],
            lon=coords["lon"],
            limit=5,
            trace_sink=trace,
        )
        for c in p_res.get("candidates") or []:
            places_list.append(
                {
                    "name": c.get("name"),
                    "address": c.get("description"),
                    "lat": c.get("lat"),
                    "lon": c.get("lon"),
                    "categories": c.get("interest_tags") or ["attraction"],
                    "candidate_id": c.get("candidate_id"),
                }
            )
    except MCPClientError:
        degraded = True

    try:
        r_res = await client.search_restaurants(
            destination=state["destination"],
            lat=coords["lat"],
            lon=coords["lon"],
            limit=5,
            trace_sink=trace,
        )
        for c in r_res.get("candidates") or []:
            rests_list.append(
                {
                    "name": c.get("name"),
                    "address": c.get("description"),
                    "lat": c.get("lat"),
                    "lon": c.get("lon"),
                    "candidate_id": c.get("candidate_id"),
                }
            )
    except MCPClientError:
        degraded = True

    return {"places": places_list, "restaurants": rests_list, "mcp_trace": trace, "mcp_degraded": degraded}


async def route_node(state: AgentState) -> Dict[str, Any]:
    places = state.get("places", [])
    coords = state.get("coordinates")
    trace = list(state.get("mcp_trace") or [])
    if not places or not coords:
        return {"route": {}, "mcp_trace": trace}

    client = get_mcp_client()
    waypoints = [{"lat": p["lat"], "lon": p["lon"]} for p in places[:-1]]
    dest = places[-1]
    try:
        res = await client.calculate_route(
            origin_lat=coords["lat"],
            origin_lon=coords["lon"],
            dest_lat=dest["lat"],
            dest_lon=dest["lon"],
            waypoints=waypoints,
            trace_sink=trace,
        )
        raw_routes = res.get("raw_routes") or {}
        route_data = (raw_routes.get("routes") or [{}])[0]
        optimized_indices = route_data.get("optimizedIntermediateWaypointIndex", [])
        if optimized_indices and len(optimized_indices) == len(places):
            optimized_places = [places[i] for i in optimized_indices]
            return {"route": raw_routes, "places": optimized_places, "mcp_trace": trace}
        return {"route": raw_routes, "mcp_trace": trace}
    except MCPClientError:
        return {"route": {}, "mcp_trace": trace, "mcp_degraded": True}


async def cost_node(state: AgentState) -> Dict[str, Any]:
    places = state.get("places", [])
    coords = state.get("coordinates")
    trace = list(state.get("mcp_trace") or [])
    if not places or not coords:
        return {"costs": {}, "mcp_trace": trace}

    origins = [coords] + [{"lat": p["lat"], "lon": p["lon"]} for p in places[:-1]]
    destinations = [{"lat": p["lat"], "lon": p["lon"]} for p in places]
    client = get_mcp_client()
    try:
        res = await client.call_travel_tool(
            "estimate_route_matrix",
            {"origins": origins, "destinations": destinations},
            trace_sink=trace,
        )
        return {"costs": res, "mcp_trace": trace}
    except MCPClientError:
        return {"costs": {}, "mcp_trace": trace, "mcp_degraded": True}


async def synthesizer_node(state: AgentState) -> Dict[str, Any]:
    llm = get_llm()
    data_summary = {
        "destination": state["destination"],
        "weather": state.get("weather"),
        "places": state.get("places"),
        "restaurants": state.get("restaurants"),
        "route_summary": state.get("route", {}).get("routes", [{}])[0].get("summary", "N/A"),
        "costs": state.get("costs"),
    }

    prompt = f"""
    You are an expert Travel Agent. Create a detailed itinerary for a trip to {state['destination']}.
    
    Here is the real-time data I have gathered:
    {json.dumps(data_summary, default=str)}
    
    CRITICAL INSTRUCTIONS:
    1. **STRICTLY FORBIDDEN TO HALLUCINATE**: You must ONLY use the Attractions and Restaurants explicitly listed in the `places` and `restaurants` arrays above.
    2. **OUTPUT FORMAT**: You must return a valid JSON object. Do NOT return Markdown. Do NOT return code blocks. Just the raw JSON.
    
    The JSON structure must be exactly:
    {{
      "trip_title": "...",
      "weather_summary": "...",
      "attractions": [
        {{
          "name": "...",
          "description": "...",
          "rating": 4.5,
          "visit_order": 1
        }}
      ],
      "dining": [
        {{
          "name": "...",
          "description": "...",
          "cuisine": "...",
          "rating": 4.0
        }}
      ],
      "costs": {{
        "transport_estimate": "...",
        "total_estimate": "..."
      }},
      "daily_plan": [
        {{
          "day": 1,
          "activities": ["..."]
        }}
      ]
    }}
    
    Be enthusiastic in the descriptions but strictly factual based on the provided data.
    """

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    raw_text = extract_text_content(response.content)
    content = raw_text.strip()
    if content.startswith("```json"):
        content = content[7:]
    if content.endswith("```"):
        content = content[:-3]
    content = content.strip()

    try:
        structured_data = json.loads(content)
    except json.JSONDecodeError:
        print("Error decoding JSON from LLM")
        structured_data = {}

    return {"final_itinerary": raw_text, "structured_itinerary": structured_data}


workflow = StateGraph(AgentState)
workflow.add_node("geocoder", geocode_node)
workflow.add_node("fetch_weather", weather_node)
workflow.add_node("fetch_places", places_node)
workflow.add_node("calculate_route", route_node)
workflow.add_node("calculate_cost", cost_node)
workflow.add_node("synthesizer", synthesizer_node)

workflow.set_entry_point("geocoder")
workflow.add_edge("geocoder", "fetch_weather")
workflow.add_edge("fetch_weather", "fetch_places")
workflow.add_edge("fetch_places", "calculate_route")
workflow.add_edge("calculate_route", "calculate_cost")
workflow.add_edge("calculate_cost", "synthesizer")
workflow.add_edge("synthesizer", END)

app = workflow.compile()
