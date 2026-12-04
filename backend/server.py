import json
import os
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from pydantic import BaseModel
import uvicorn

try:
    from backend.graph import app as graph_app
    from backend.llm_factory import extract_text_content, get_llm
    from backend.mcp_server.server import mcp
except ImportError:
    from graph import app as graph_app
    from llm_factory import extract_text_content, get_llm
    from mcp_server.server import mcp


app = FastAPI(
    title="Roamora — Intelligent AI Travel Concierge",
    description="Less planning. More exploring.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TripRequest(BaseModel):
    destination: str


class ChatRequest(BaseModel):
    message: str
    context: Dict[str, Any]


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/api/chat")
async def chat(request: ChatRequest):
    try:
        llm = get_llm()
        context_str = json.dumps(request.context, default=str)
        prompt = f"""
    You are a helpful Travel Assistant for a specific trip.
    
    Current Itinerary Context:
    {context_str}
    
    User Question: {request.message}
    
    Answer the user's question based ONLY on the provided itinerary context.
    If the answer is not in the context, say "I don't have that information in the current plan."
    Be concise and friendly.
    """
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        return {"response": extract_text_content(response.content)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/plan_trip")
async def api_plan_trip(request: TripRequest):
    try:
        initial_state = {"destination": request.destination}
        result = await graph_app.ainvoke(initial_state)
        return {
            "destination": request.destination,
            "coordinates": result.get("coordinates"),
            "final_itinerary": result.get("final_itinerary"),
            "structured_itinerary": result.get("structured_itinerary"),
            "weather": result.get("weather"),
            "places": result.get("places"),
            "restaurants": result.get("restaurants"),
            "route": result.get("route"),
            "costs": result.get("costs"),
            "mcp_trace": result.get("mcp_trace", []),
            "mcp_degraded": result.get("mcp_degraded", False),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
