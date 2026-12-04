from __future__ import annotations

from enum import Enum
from typing import Dict, Optional

from pydantic import BaseModel, Field

from .memory import ClarificationRequest, StructuredPlanningFailure, TripMemory
from .trip import Itinerary, ItineraryVariantSummary, TripVariant


class SSEEventType(str, Enum):
    STATUS = "status"
    CLARIFICATION = "clarification"
    TOKEN = "token"
    ITINERARY = "itinerary"
    VARIANTS = "variants"
    MEMORY = "memory"
    ERROR = "error"
    DONE = "done"


class SSEStatusPayload(BaseModel):
    step: str
    message: str


class SSEClarificationPayload(BaseModel):
    clarification: ClarificationRequest


class SSETokenPayload(BaseModel):
    text: str


class SSEItineraryPayload(BaseModel):
    itinerary: Itinerary


class SSEVariantsPayload(BaseModel):
    variants: Dict[TripVariant, ItineraryVariantSummary] = Field(default_factory=dict)


class SSEMemoryPayload(BaseModel):
    memory: TripMemory


class SSEErrorPayload(BaseModel):
    code: str
    message: str
    failure: Optional[StructuredPlanningFailure] = None


class SSEDonePayload(BaseModel):
    message_id: str
    itinerary_version: Optional[int] = None


class SSEEvent(BaseModel):
    event: SSEEventType
    data: dict
