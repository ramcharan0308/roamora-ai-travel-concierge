from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from .memory import ClarificationRequest, StructuredPlanningFailure, TripMemory
from .trip import BudgetScope, Itinerary, ItineraryVariantSummary, TravelPace, TripRequest, TripVariant


class IntentType(str, Enum):
    NEW_TRIP = "NEW_TRIP"
    CLARIFICATION_RESPONSE = "CLARIFICATION_RESPONSE"
    EDIT_ITINERARY = "EDIT_ITINERARY"
    UPDATE_PREFERENCES = "UPDATE_PREFERENCES"
    ASK_ITINERARY_QUESTION = "ASK_ITINERARY_QUESTION"
    COMPARE_VARIANTS = "COMPARE_VARIANTS"
    SELECT_VARIANT = "SELECT_VARIANT"
    REGENERATE_PLAN = "REGENERATE_PLAN"
    GENERAL_TRAVEL_QUESTION = "GENERAL_TRAVEL_QUESTION"
    UNSUPPORTED_REQUEST = "UNSUPPORTED_REQUEST"


class ParsedIntent(BaseModel):
    intent: IntentType
    destination: Optional[str] = None
    departure_city: Optional[str] = None
    duration_days: Optional[int] = Field(default=None, ge=1, le=30)
    budget_inr: Optional[int] = Field(default=None, gt=0, le=10_000_000)
    budget_scope: Optional[BudgetScope] = None
    adults: Optional[int] = Field(default=None, ge=0, le=20)
    children: Optional[int] = Field(default=None, ge=0, le=20)
    child_ages: List[int] = Field(default_factory=list)
    seniors: Optional[int] = Field(default=None, ge=0, le=20)
    interests: List[str] = Field(default_factory=list)
    pace: Optional[TravelPace] = None
    dietary_restrictions: List[str] = Field(default_factory=list)
    mobility_requirements: List[str] = Field(default_factory=list)
    must_visit: List[str] = Field(default_factory=list)
    excluded_places: List[str] = Field(default_factory=list)
    selected_variant: Optional[TripVariant] = None
    edit_type: Optional[str] = None
    target_day: Optional[int] = Field(default=None, ge=1, le=30)
    target_category: Optional[str] = None
    target_candidate_hint: Optional[str] = None
    assume_defaults_requested: bool = False


class LLMDayProposal(BaseModel):
    day_number: int = Field(..., ge=1, le=30)
    stay_candidate_id: Optional[str] = None
    intercity_transport_id: Optional[str] = None
    local_transport_id: Optional[str] = None
    activity_candidate_ids: List[str] = Field(default_factory=list)
    meal_candidate_ids: List[str] = Field(default_factory=list)


class LLMCandidateProposal(BaseModel):
    """Narrow LLM proposal schema containing only candidate IDs (never prices or coordinates)."""

    days: List[LLMDayProposal] = Field(default_factory=list)


class ExecutionMetadata(BaseModel):
    provider_used: str
    model_used: str
    fallback_used: bool = False
    deterministic_fallback: bool = False
    degraded_reason: Optional[str] = None
    repair_attempts: int = 0
    mcp_tool_calls: int = 0


class ProgressEvent(BaseModel):
    node: str
    message: str
    duration_ms: int = 0
    status: str = "completed"


class EditSummary(BaseModel):
    previous_version: Optional[int] = None
    updated_version: Optional[int] = None
    previous_total_inr: Optional[int] = None
    updated_total_inr: Optional[int] = None
    cost_delta_inr: Optional[int] = None
    affected_days: List[int] = Field(default_factory=list)
    category_deltas_inr: Dict[str, int] = Field(default_factory=dict)
    changed_items: List[str] = Field(default_factory=list)
    preserved_decisions: List[str] = Field(default_factory=list)
    new_warnings: List[str] = Field(default_factory=list)


class ConversationTurnInput(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    memory: Optional[TripMemory] = None
    current_itinerary: Optional[Itinerary] = None
    recent_messages: List[Dict[str, str]] = Field(default_factory=list)
    llm_mode: Optional[str] = None
    travel_data_mode: Optional[str] = None
    mcp_server_url: Optional[str] = None


class ConversationTurnResult(BaseModel):
    assistant_response: str
    intent: IntentType
    clarification: Optional[ClarificationRequest] = None
    updated_trip_request: Optional[TripRequest] = None
    updated_memory: TripMemory
    validated_itinerary: Optional[Itinerary] = None
    variants: Dict[TripVariant, ItineraryVariantSummary] = Field(default_factory=dict)
    selected_variant: TripVariant = TripVariant.BALANCED
    edit_summary: Optional[EditSummary] = None
    failure: Optional[StructuredPlanningFailure] = None
    metadata: ExecutionMetadata
    progress_events: List[ProgressEvent] = Field(default_factory=list)
    mcp_trace: List[Dict[str, Any]] = Field(default_factory=list)
