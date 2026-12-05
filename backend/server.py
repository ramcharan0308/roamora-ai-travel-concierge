from contextlib import asynccontextmanager
import hmac
import json
import os
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel
import uvicorn

try:
    from backend.api.chat_sessions import router as chat_sessions_router
    from backend.db.migrate import run_migrations_on_startup
    from backend.db.session import close_db
    from backend.graph import app as graph_app
    from backend.llm_factory import extract_text_content, get_llm
    from backend.mcp_server.server import mcp
    from backend.services.rate_limit import enforce_rate_limit
except ImportError:
    from api.chat_sessions import router as chat_sessions_router
    from db.migrate import run_migrations_on_startup
    from db.session import close_db
    from graph import app as graph_app
    from llm_factory import extract_text_content, get_llm
    from mcp_server.server import mcp
    from services.rate_limit import enforce_rate_limit


@asynccontextmanager
async def lifespan(_app: FastAPI):
    run_migrations_on_startup()
    yield
    await close_db()


app = FastAPI(
    title="Roamora — Intelligent AI Travel Concierge",
    description="Less planning. More exploring.",
    lifespan=lifespan,
)

_cors_origins = [
    o.strip()
    for o in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if o.strip() and o.strip() != "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Origin"],
)


@app.middleware("http")
async def verify_proxy_secret_middleware(request: Request, call_next):
    expected = os.getenv("ROAMORA_PROXY_SECRET", "").strip()
    if expected and request.url.path.startswith("/api/"):
        provided = request.headers.get("x-roamora-proxy-secret", "")
        if not provided or not hmac.compare_digest(provided, expected):
            return JSONResponse(status_code=403, content={"detail": "Direct backend access is not permitted."})
    return await call_next(request)


app.include_router(chat_sessions_router)


class TripRequest(BaseModel):
    destination: str


class ChatRequest(BaseModel):
    message: str
    context: Dict[str, Any]


@app.get("/")
async def root_info():
    return {
        "service": "Roamora API",
        "status": "running",
        "health": "/health",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


def _legacy_endpoints_enabled() -> bool:
    if os.getenv("ROAMORA_ENV", "").strip().lower() == "production":
        return os.getenv("ENABLE_LEGACY_ENDPOINTS", "false").strip().lower() == "true"
    return True


@app.post("/api/chat")
async def chat(request: ChatRequest, raw_request: Request):
    if not _legacy_endpoints_enabled():
        raise HTTPException(status_code=404, detail="Legacy endpoint is disabled in production.")
    enforce_rate_limit(raw_request, "legacy_ai", default_limit=20)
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
async def api_plan_trip(request: TripRequest, raw_request: Request):
    if not _legacy_endpoints_enabled():
        raise HTTPException(status_code=404, detail="Legacy endpoint is disabled in production.")
    enforce_rate_limit(raw_request, "legacy_ai", default_limit=20)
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
