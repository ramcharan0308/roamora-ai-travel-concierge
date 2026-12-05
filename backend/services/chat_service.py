from __future__ import annotations

import asyncio
from datetime import timedelta, timezone
import json
import logging
import os
import time
from typing import Any, AsyncGenerator, Dict, List, Optional
import uuid

logger = logging.getLogger("roamora.sse")

from fastapi import HTTPException
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.conversational_graph import process_travel_message
from backend.db.models import ChatMessage, ChatSession, ItineraryRecord, utcnow
from backend.db.session import get_session_factory
from backend.planner.solver import solve_itinerary
from backend.schemas.conversation import ConversationTurnInput, ConversationTurnResult
from backend.schemas.events import SSEEventType
from backend.schemas.memory import TripMemory
from backend.schemas.trip import Itinerary, ItineraryVariantSummary, TripVariant

from .context_manager import estimate_tokens, prepare_context_and_summarize


def _format_sse(event: SSEEventType, data: Dict[str, Any]) -> str:
    return f"event: {event.value}\ndata: {json.dumps(data, default=str)}\n\n"


async def create_chat_session(db: AsyncSession, owner_id: str, title: Optional[str] = None) -> ChatSession:
    session_id = f"sess-{uuid.uuid4().hex[:16]}"
    clean_title = (title or "New Trip").strip()[:200] or "New Trip"
    mem = TripMemory()
    obj = ChatSession(
        id=session_id,
        owner_id=owner_id,
        title=clean_title,
        status="active",
        memory_json=mem.model_dump(mode="json"),
        memory_version=mem.version,
        selected_variant=TripVariant.BALANCED.value,
        revision=1,
        is_processing=False,
    )
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj


async def list_chat_sessions(
    db: AsyncSession, owner_id: str, *, limit: int = 50, offset: int = 0
) -> List[ChatSession]:
    capped = max(1, min(limit, 100))
    stmt = (
        select(ChatSession)
        .where(ChatSession.owner_id == owner_id, ChatSession.status != "deleted")
        .order_by(ChatSession.updated_at.desc())
        .limit(capped)
        .offset(max(0, offset))
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_owned_session(db: AsyncSession, session_id: str, owner_id: str) -> ChatSession:
    stmt = select(ChatSession).where(
        ChatSession.id == session_id,
        ChatSession.owner_id == owner_id,
        ChatSession.status != "deleted",
    )
    res = await db.execute(stmt)
    obj = res.scalar_one_or_none()
    if obj is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return obj


async def get_session_detail_data(
    db: AsyncSession, session_id: str, owner_id: str, *, msg_limit: int = 100
) -> Dict[str, Any]:
    sess = await get_owned_session(db, session_id, owner_id)
    msg_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.sequence_no.asc())
        .limit(max(1, min(msg_limit, 500)))
    )
    msgs = list((await db.execute(msg_stmt)).scalars().all())

    itin_stmt = (
        select(ItineraryRecord)
        .where(ItineraryRecord.session_id == session_id)
        .order_by(ItineraryRecord.version.desc(), ItineraryRecord.created_at.desc())
    )
    itins = list((await db.execute(itin_stmt)).scalars().all())

    selected_itin = None
    variants_map: Dict[str, Any] = {}
    if itins:
        latest_ver = itins[0].version
        for rec in itins:
            if rec.id == sess.selected_itinerary_id:
                selected_itin = rec.itinerary_json
            if rec.version == latest_ver:
                variants_map[rec.variant] = {
                    "variant": rec.variant,
                    "available": True,
                    "total_estimated_inr": rec.total_estimated_inr,
                    "remaining_budget_inr": (rec.max_budget_inr - rec.total_estimated_inr) if rec.max_budget_inr else None,
                    "itinerary_id": rec.id,
                    "version": rec.version,
                }
        if selected_itin is None:
            selected_itin = itins[0].itinerary_json

    return {
        "session": sess,
        "messages": msgs,
        "selected_itinerary": selected_itin,
        "variants": variants_map,
        "itinerary_versions": [
            {
                "id": r.id,
                "version": r.version,
                "variant": r.variant,
                "total_estimated_inr": r.total_estimated_inr,
                "validation_status": r.validation_status,
                "created_at": r.created_at.isoformat(),
            }
            for r in itins
        ],
    }


async def rename_chat_session(db: AsyncSession, session_id: str, owner_id: str, title: str) -> ChatSession:
    sess = await get_owned_session(db, session_id, owner_id)
    cleaned = title.strip()
    if not cleaned or len(cleaned) > 200:
        raise HTTPException(status_code=422, detail="Title must be between 1 and 200 characters.")
    sess.title = cleaned
    sess.updated_at = utcnow()
    await db.commit()
    await db.refresh(sess)
    return sess


async def delete_chat_session(db: AsyncSession, session_id: str, owner_id: str) -> None:
    sess = await get_owned_session(db, session_id, owner_id)
    await db.execute(delete(ChatSession).where(ChatSession.id == sess.id, ChatSession.owner_id == owner_id))
    await db.commit()


async def select_session_variant(
    db: AsyncSession, session_id: str, owner_id: str, variant: TripVariant
) -> Dict[str, Any]:
    sess = await get_owned_session(db, session_id, owner_id)
    now = utcnow()
    exp = sess.turn_lease_expires_at
    if exp is not None and exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if sess.is_processing and (exp is None or exp > now):
        raise HTTPException(status_code=409, detail="Cannot switch variant while a planning turn is in progress.")
    stmt = (
        select(ItineraryRecord)
        .where(ItineraryRecord.session_id == session_id, ItineraryRecord.variant == variant.value)
        .order_by(ItineraryRecord.version.desc())
        .limit(1)
    )
    rec = (await db.execute(stmt)).scalar_one_or_none()
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Variant '{variant.value}' is not available for this session.")

    mem = TripMemory(**sess.memory_json)
    mem.selected_variant = variant
    mem.last_itinerary_ref = rec.id
    sess.selected_itinerary_id = rec.id
    sess.selected_variant = variant.value
    sess.memory_json = mem.model_dump(mode="json")
    sess.updated_at = utcnow()
    await db.commit()
    return rec.itinerary_json


async def stream_chat_turn(
    *,
    session_id: str,
    owner_id: str,
    content: str,
    client_request_id: str,
    llm_mode: Optional[str] = None,
    travel_data_mode: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """Execute and persist a conversational turn with real-time SSE progress events."""
    factory = get_session_factory()
    heartbeat_s = float(os.getenv("SSE_HEARTBEAT_SECONDS", "15"))

    # 1. Short transaction: verify ownership, check idempotency, acquire optimistic turn lock
    async with factory() as db:
        sess = await get_owned_session(db, session_id, owner_id)

        # Idempotency & conflict check: verify client_request_id
        existing_user = (
            await db.execute(
                select(ChatMessage).where(
                    ChatMessage.session_id == session_id,
                    ChatMessage.client_request_id == client_request_id,
                    ChatMessage.role == "user",
                )
            )
        ).scalar_one_or_none()
        if existing_user is not None and existing_user.content != content:
            yield _format_sse(
                SSEEventType.ERROR,
                {"code": "REQUEST_ID_CONFLICT", "message": "Request ID already used with different message content."},
            )
            return

        existing_stmt = select(ChatMessage).where(
            ChatMessage.session_id == session_id,
            ChatMessage.client_request_id == client_request_id,
            ChatMessage.role == "assistant",
            ChatMessage.turn_status == "completed",
        )
        existing_asst = (await db.execute(existing_stmt)).scalar_one_or_none()
        if existing_asst is not None:
            detail = await get_session_detail_data(db, session_id, owner_id)
            yield _format_sse(SSEEventType.STATUS, {"step": "idempotent_replay", "message": "Restored saved response."})
            if detail["selected_itinerary"]:
                yield _format_sse(SSEEventType.ITINERARY, detail["selected_itinerary"])
            yield _format_sse(SSEEventType.TOKEN, {"text": existing_asst.content})
            yield _format_sse(
                SSEEventType.DONE,
                {
                    "message_id": existing_asst.id,
                    "itinerary_id": sess.selected_itinerary_id,
                    "revision": sess.revision,
                    "idempotent_replay": True,
                },
            )
            return

        # Atomic lease-based turn reservation (recovers expired leases safely)
        now = utcnow()
        lease_ttl = timedelta(seconds=int(os.getenv("TURN_LEASE_SECONDS", "120")))
        reservation_token = f"turn-{uuid.uuid4().hex[:16]}"
        lock_stmt = (
            update(ChatSession)
            .where(
                ChatSession.id == session_id,
                ChatSession.owner_id == owner_id,
                or_(
                    ChatSession.is_processing == False,  # noqa: E712
                    ChatSession.turn_lease_expires_at < now,
                    ChatSession.turn_lease_expires_at.is_(None),
                ),
            )
            .values(
                is_processing=True,
                turn_reservation_token=reservation_token,
                turn_lease_acquired_at=now,
                turn_lease_expires_at=now + lease_ttl,
                revision=ChatSession.revision + 1,
                updated_at=now,
            )
            .execution_options(synchronize_session=False)
        )
        lock_res = await db.execute(lock_stmt)
        if lock_res.rowcount == 0:
            yield _format_sse(
                SSEEventType.ERROR,
                {"code": "SESSION_BUSY", "message": "Another turn is currently in progress for this session."},
            )
            return
        await db.commit()

        # Load context inside short read transaction
        msg_rows = list(
            (
                await db.execute(
                    select(ChatMessage)
                    .where(ChatMessage.session_id == session_id)
                    .order_by(ChatMessage.sequence_no.asc())
                )
            )
            .scalars()
            .all()
        )
        memory = TripMemory(**sess.memory_json) if sess.memory_json else TripMemory()
        current_itin: Optional[Itinerary] = None
        if sess.selected_itinerary_id:
            itin_row = (
                await db.execute(select(ItineraryRecord).where(ItineraryRecord.id == sess.selected_itinerary_id))
            ).scalar_one_or_none()
            if itin_row:
                current_itin = Itinerary(**itin_row.itinerary_json)

    # 2. Prepare bounded context & summarize older messages if needed (outside DB lock)
    turn_t0 = time.perf_counter()
    terminal_event = "unknown"
    try:
        yield _format_sse(SSEEventType.STATUS, {"step": "context", "message": "Understanding your trip context..."})
        ctx = await prepare_context_and_summarize(
            msg_rows, memory, current_itin, content, llm_mode=llm_mode
        )
        if ctx.did_summarize:
            yield _format_sse(
                SSEEventType.MEMORY,
                {
                    "summarized": True,
                    "summarized_count": len(ctx.summarized_message_ids),
                    "memory_version": ctx.updated_memory.version,
                },
            )

        # 3. Run LangGraph planner with incremental progress streaming & periodic heartbeats
        yield _format_sse(SSEEventType.STATUS, {"step": "planning", "message": "Orchestrating MCP travel tools and budget validation..."})
        progress_queue: asyncio.Queue = asyncio.Queue()
        task = asyncio.create_task(
            process_travel_message(
                ConversationTurnInput(
                    message=content,
                    memory=ctx.updated_memory,
                    current_itinerary=current_itin,
                    recent_messages=ctx.recent_messages,
                    llm_mode=llm_mode,
                    travel_data_mode=travel_data_mode,
                ),
                progress_queue=progress_queue,
            )
        )
        while not task.done() or not progress_queue.empty():
            if not progress_queue.empty():
                ev = progress_queue.get_nowait()
                yield _format_sse(SSEEventType.STATUS, {"step": ev.node, "message": ev.message})
                continue
            get_ev = asyncio.create_task(progress_queue.get())
            done_set, _ = await asyncio.wait({task, get_ev}, timeout=heartbeat_s, return_when=asyncio.FIRST_COMPLETED)
            if get_ev in done_set:
                ev = get_ev.result()
                yield _format_sse(SSEEventType.STATUS, {"step": ev.node, "message": ev.message})
            else:
                get_ev.cancel()
                try:
                    await get_ev
                except asyncio.CancelledError:
                    pass
                if not task.done():
                    yield ": heartbeat\n\n"

        result: ConversationTurnResult = await task

        # 4. Short atomic DB transaction with fencing verification
        async with factory() as db:
            # Verify session still exists AND our reservation token still owns the turn
            sess_check = (
                await db.execute(select(ChatSession).where(ChatSession.id == session_id, ChatSession.owner_id == owner_id))
            ).scalar_one_or_none()
            if sess_check is None:
                yield _format_sse(SSEEventType.ERROR, {"code": "SESSION_DELETED", "message": "Session was deleted."})
                return
            if sess_check.turn_reservation_token != reservation_token:
                yield _format_sse(SSEEventType.ERROR, {"code": "TURN_SUPERSEDED", "message": "Turn reservation expired or was superseded."})
                return

            max_seq = (
                await db.execute(select(func.coalesce(func.max(ChatMessage.sequence_no), 0)).where(ChatMessage.session_id == session_id))
            ).scalar_one()

            if ctx.summarized_message_ids:
                await db.execute(
                    update(ChatMessage)
                    .where(ChatMessage.id.in_(ctx.summarized_message_ids))
                    .values(is_summarized=True, summary_checkpoint_version=ctx.updated_memory.version)
                )

            user_msg_id = f"msg-{uuid.uuid4().hex[:16]}"
            asst_msg_id = f"msg-{uuid.uuid4().hex[:16]}"
            db.add(
                ChatMessage(
                    id=user_msg_id,
                    session_id=session_id,
                    role="user",
                    content=content,
                    sequence_no=max_seq + 1,
                    token_estimate=estimate_tokens(content),
                    client_request_id=client_request_id,
                    turn_status="completed",
                )
            )
            db.add(
                ChatMessage(
                    id=asst_msg_id,
                    session_id=session_id,
                    role="assistant",
                    content=result.assistant_response,
                    sequence_no=max_seq + 2,
                    token_estimate=estimate_tokens(result.assistant_response),
                    client_request_id=client_request_id,
                    turn_status="completed",
                    provider_metadata_json=result.metadata.model_dump(mode="json"),
                )
            )

            # Persist validated itinerary & available variants with monotonic version
            new_selected_itin_id = sess_check.selected_itinerary_id
            if result.validated_itinerary is not None:
                max_ver = (
                    await db.execute(select(func.coalesce(func.max(ItineraryRecord.version), 0)).where(ItineraryRecord.session_id == session_id))
                ).scalar_one()
                next_ver = max_ver + 1

                # Persist active itinerary
                active_itin = result.validated_itinerary.model_copy(
                    update={"version": next_ver, "session_id": session_id}
                )
                active_rec_id = active_itin.itinerary_id
                db.add(
                    ItineraryRecord(
                        id=active_rec_id,
                        session_id=session_id,
                        version=next_ver,
                        variant=active_itin.variant.value,
                        itinerary_json=active_itin.model_dump(mode="json"),
                        total_estimated_inr=active_itin.total_estimated_inr,
                        max_budget_inr=active_itin.max_budget_inr,
                        validation_status=active_itin.validation_status.value,
                        parent_itinerary_id=sess_check.selected_itinerary_id,
                    )
                )
                new_selected_itin_id = active_rec_id

                # Persist other available variants at the same version for instant switching
                if result.updated_trip_request:
                    for v_enum, v_sum in result.variants.items():
                        if v_sum.available and v_enum != active_itin.variant:
                            v_itin, _ = solve_itinerary(result.updated_trip_request, variant=v_enum, version=next_ver, session_id=session_id)
                            if v_itin is not None:
                                db.add(
                                    ItineraryRecord(
                                        id=v_itin.itinerary_id,
                                        session_id=session_id,
                                        version=next_ver,
                                        variant=v_enum.value,
                                        itinerary_json=v_itin.model_dump(mode="json"),
                                        total_estimated_inr=v_itin.total_estimated_inr,
                                        max_budget_inr=v_itin.max_budget_inr,
                                        validation_status=v_itin.validation_status.value,
                                        parent_itinerary_id=sess_check.selected_itinerary_id,
                                    )
                                )

            # Update session title concisely from trip_request if still default
            new_title = sess_check.title
            if new_title == "New Trip" and result.updated_trip_request:
                req = result.updated_trip_request
                days_str = f"{req.duration_days}-Day " if req.duration_days else ""
                new_title = f"{days_str}{req.destination} Trip"[:200]

            sess_check.title = new_title
            sess_check.memory_json = result.updated_memory.model_dump(mode="json")
            sess_check.memory_version = result.updated_memory.version
            sess_check.selected_itinerary_id = new_selected_itin_id
            sess_check.selected_variant = result.selected_variant.value
            sess_check.is_processing = False
            sess_check.turn_reservation_token = None
            sess_check.turn_lease_acquired_at = None
            sess_check.turn_lease_expires_at = None
            sess_check.updated_at = utcnow()
            await db.commit()
            final_rev = sess_check.revision

        # 5. Emit authoritative persisted SSE events
        if result.clarification is not None:
            yield _format_sse(SSEEventType.CLARIFICATION, result.clarification.model_dump(mode="json"))
        if result.validated_itinerary is not None:
            yield _format_sse(SSEEventType.ITINERARY, result.validated_itinerary.model_dump(mode="json"))
        if result.variants:
            yield _format_sse(
                SSEEventType.VARIANTS,
                {"variants": {k.value: v.model_dump(mode="json") for k, v in result.variants.items()}},
            )
        yield _format_sse(SSEEventType.MEMORY, result.updated_memory.model_dump(mode="json"))
        if result.failure is not None:
            yield _format_sse(
                SSEEventType.ERROR,
                {"code": result.failure.reason_code, "message": result.failure.summary, "failure": result.failure.model_dump(mode="json")},
            )
        yield _format_sse(SSEEventType.TOKEN, {"text": result.assistant_response})
        yield _format_sse(
            SSEEventType.DONE,
            {
                "message_id": asst_msg_id,
                "itinerary_id": new_selected_itin_id,
                "itinerary_version": result.validated_itinerary.version if result.validated_itinerary else None,
                "revision": final_rev,
                "edit_summary": result.edit_summary.model_dump(mode="json") if result.edit_summary else None,
            },
        )
        terminal_event = "failure" if result.failure else ("itinerary" if result.validated_itinerary else "done")
    except Exception as e:
        terminal_event = f"error:{type(e).__name__}"
        yield _format_sse(SSEEventType.ERROR, {"code": "TURN_FAILED", "message": f"Planning turn failed ({type(e).__name__})."})
    finally:
        logger.info(
            "sse_turn_end session_id=%s request_id=%s duration_ms=%.1f terminal=%s",
            session_id,
            client_request_id,
            (time.perf_counter() - turn_t0) * 1000,
            terminal_event,
        )
        # Release turn lock ONLY if our reservation_token still owns it (fencing)
        async with factory() as db_cleanup:
            await db_cleanup.execute(
                update(ChatSession)
                .where(
                    ChatSession.id == session_id,
                    ChatSession.turn_reservation_token == reservation_token,
                )
                .values(
                    is_processing=False,
                    turn_reservation_token=None,
                    turn_lease_acquired_at=None,
                    turn_lease_expires_at=None,
                    updated_at=utcnow(),
                )
                .execution_options(synchronize_session=False)
            )
            await db_cleanup.commit()
