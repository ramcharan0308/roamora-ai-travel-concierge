from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="New Trip")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    memory_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    memory_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    selected_itinerary_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    selected_variant: Mapped[str] = mapped_column(String(32), nullable=False, default="balanced")
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_processing: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    turn_reservation_token: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    turn_lease_acquired_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    turn_lease_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage", back_populates="session", cascade="all, delete-orphan", passive_deletes=True
    )
    itineraries: Mapped[list["ItineraryRecord"]] = relationship(
        "ItineraryRecord", back_populates="session", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (Index("ix_chat_sessions_owner_updated", "owner_id", "updated_at"),)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False)
    token_estimate: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_summarized: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    summary_checkpoint_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    client_request_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    turn_status: Mapped[str] = mapped_column(String(24), nullable=False, default="completed")
    provider_metadata_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    session: Mapped[ChatSession] = relationship("ChatSession", back_populates="messages")

    __table_args__ = (
        Index("ix_chat_messages_session_seq", "session_id", "sequence_no"),
        UniqueConstraint("session_id", "client_request_id", "role", name="uq_message_idempotency"),
    )


class ItineraryRecord(Base):
    __tablename__ = "itineraries"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    variant: Mapped[str] = mapped_column(String(32), nullable=False)
    itinerary_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    total_estimated_inr: Mapped[int] = mapped_column(Integer, nullable=False)
    max_budget_inr: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False)
    parent_itinerary_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    session: Mapped[ChatSession] = relationship("ChatSession", back_populates="itineraries")

    __table_args__ = (
        UniqueConstraint("session_id", "version", "variant", name="uq_itinerary_session_version_variant"),
    )
