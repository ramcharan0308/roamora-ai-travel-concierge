from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.session import get_db_session
from backend.schemas.trip import TripVariant
from backend.services.chat_service import (
    create_chat_session,
    delete_chat_session,
    get_session_detail_data,
    list_chat_sessions,
    rename_chat_session,
    select_session_variant,
    stream_chat_turn,
)
from backend.services.rate_limit import enforce_rate_limit
from backend.services.session_ownership import (
    attach_owner_cookie,
    resolve_owner,
    verify_csrf_origin,
)

router = APIRouter(prefix="/api/chat/sessions", tags=["chat-sessions"])


class CreateSessionRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)


class RenameSessionRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)


class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=int(os.getenv("MAX_MESSAGE_LENGTH", "2000")))
    client_request_id: Optional[str] = Field(default=None, min_length=1, max_length=128)
    llm_mode: Optional[str] = None
    travel_data_mode: Optional[str] = None


class SelectVariantRequest(BaseModel):
    variant: TripVariant


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_session_endpoint(
    request: Request,
    response: Response,
    body: Optional[CreateSessionRequest] = None,
    db: AsyncSession = Depends(get_db_session),
) -> Dict[str, Any]:
    verify_csrf_origin(request)
    owner_id, is_new = resolve_owner(request)
    enforce_rate_limit(request, "create_session", owner_id=owner_id, default_limit=30)
    response.headers["Cache-Control"] = "no-store"
    if is_new:
        attach_owner_cookie(response, owner_id)

    sess = await create_chat_session(db, owner_id, title=body.title if body else None)
    return {
        "session_id": sess.id,
        "title": sess.title,
        "status": sess.status,
        "selected_variant": sess.selected_variant,
        "created_at": sess.created_at.isoformat(),
        "updated_at": sess.updated_at.isoformat(),
    }


@router.get("")
async def list_sessions_endpoint(
    request: Request,
    response: Response,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db_session),
) -> List[Dict[str, Any]]:
    owner_id, is_new = resolve_owner(request)
    response.headers["Cache-Control"] = "no-store"
    if is_new:
        attach_owner_cookie(response, owner_id)
    sessions = await list_chat_sessions(db, owner_id, limit=limit, offset=offset)
    return [
        {
            "session_id": s.id,
            "title": s.title,
            "status": s.status,
            "selected_variant": s.selected_variant,
            "selected_itinerary_id": s.selected_itinerary_id,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in sessions
    ]


@router.get("/{session_id}")
async def get_session_endpoint(
    session_id: str,
    request: Request,
    response: Response,
    msg_limit: int = 100,
    db: AsyncSession = Depends(get_db_session),
) -> Dict[str, Any]:
    owner_id, _ = resolve_owner(request)
    response.headers["Cache-Control"] = "no-store"
    data = await get_session_detail_data(db, session_id, owner_id, msg_limit=msg_limit)
    sess = data["session"]
    return {
        "session_id": sess.id,
        "title": sess.title,
        "status": sess.status,
        "revision": sess.revision,
        "selected_variant": sess.selected_variant,
        "selected_itinerary_id": sess.selected_itinerary_id,
        "memory": sess.memory_json,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "sequence_no": m.sequence_no,
                "turn_status": m.turn_status,
                "is_summarized": m.is_summarized,
                "created_at": m.created_at.isoformat(),
            }
            for m in data["messages"]
        ],
        "selected_itinerary": data["selected_itinerary"],
        "variants": data["variants"],
        "itinerary_versions": data["itinerary_versions"],
    }


@router.patch("/{session_id}")
async def rename_session_endpoint(
    session_id: str,
    body: RenameSessionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> Dict[str, Any]:
    verify_csrf_origin(request)
    owner_id, _ = resolve_owner(request)
    sess = await rename_chat_session(db, session_id, owner_id, body.title)
    return {
        "session_id": sess.id,
        "title": sess.title,
        "updated_at": sess.updated_at.isoformat(),
    }


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session_endpoint(
    session_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> Response:
    verify_csrf_origin(request)
    owner_id, _ = resolve_owner(request)
    await delete_chat_session(db, session_id, owner_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{session_id}/messages")
async def send_message_sse_endpoint(
    session_id: str,
    body: SendMessageRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> StreamingResponse:
    verify_csrf_origin(request)
    owner_id, _ = resolve_owner(request)
    enforce_rate_limit(request, "chat_message", owner_id=owner_id, default_limit=40)
    # Pre-check ownership so 404 returns cleanly before opening SSE stream
    from backend.services.chat_service import get_owned_session
    await get_owned_session(db, session_id, owner_id)

    allow_override = os.getenv("ALLOW_CLIENT_MODE_OVERRIDE", "true").lower() == "true"
    eff_llm_mode = body.llm_mode if allow_override else None
    eff_data_mode = body.travel_data_mode if allow_override else None

    req_id = body.client_request_id or f"req-{uuid.uuid4().hex[:16]}"
    generator = stream_chat_turn(
        session_id=session_id,
        owner_id=owner_id,
        content=body.content,
        client_request_id=req_id,
        llm_mode=eff_llm_mode,
        travel_data_mode=eff_data_mode,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-store, no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{session_id}/variants/select")
async def select_variant_endpoint(
    session_id: str,
    body: SelectVariantRequest,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> Dict[str, Any]:
    verify_csrf_origin(request)
    owner_id, _ = resolve_owner(request)
    itin = await select_session_variant(db, session_id, owner_id, body.variant)
    return {"selected_variant": body.variant.value, "itinerary": itin}


@router.get("/{session_id}/itineraries")
async def list_itineraries_endpoint(
    session_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> List[Dict[str, Any]]:
    owner_id, _ = resolve_owner(request)
    data = await get_session_detail_data(db, session_id, owner_id)
    return data["itinerary_versions"]
