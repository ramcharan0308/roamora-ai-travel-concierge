from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from .trip import Itinerary, TravelPace, TripRequest, TripVariant


class BudgetValidationResult(BaseModel):
    within_budget: bool
    total_estimated_inr: int = Field(..., ge=0)
    contingency_inr: int = Field(..., ge=0)
    max_budget_inr: Optional[int] = Field(default=None, gt=0)
    remaining_budget_inr: Optional[int] = None
    unknown_price_candidate_ids: List[str] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)


class FeasibilityResult(BaseModel):
    feasible: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    checked_rules: List[str] = Field(default_factory=list)


class ClarificationQuestion(BaseModel):
    field_name: str
    question: str
    suggested_default: Optional[str] = None
    options: List[str] = Field(default_factory=list)


class ClarificationRequest(BaseModel):
    message: str
    questions: List[ClarificationQuestion] = Field(default_factory=list)
    editable_assumptions: Dict[str, str] = Field(default_factory=dict)


class TradeOffAlternative(BaseModel):
    title: str
    description: str
    estimated_savings_inr: Optional[int] = Field(default=None, ge=0)
    suggested_budget_inr: Optional[int] = Field(default=None, gt=0)
    suggested_duration_days: Optional[int] = Field(default=None, ge=1)


class StructuredPlanningFailure(BaseModel):
    reason_code: str
    summary: str
    violations: List[str] = Field(default_factory=list)
    alternatives: List[TradeOffAlternative] = Field(default_factory=list)


class ItineraryEditRequest(BaseModel):
    instruction: str = Field(..., min_length=1, max_length=1000)
    target_days: List[int] = Field(default_factory=list)
    updated_budget_inr: Optional[int] = Field(default=None, gt=0)
    updated_pace: Optional[TravelPace] = None
    preserve_candidate_ids: List[str] = Field(default_factory=list)
    reject_candidate_ids: List[str] = Field(default_factory=list)


class TripMemory(BaseModel):
    trip_request: Optional[TripRequest] = None
    accepted_decisions: List[str] = Field(default_factory=list)
    rejected_candidates: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    open_questions: List[str] = Field(default_factory=list)
    selected_variant: TripVariant = TripVariant.BALANCED
    last_itinerary_ref: Optional[str] = None
    summary_notes: str = ""
    version: int = Field(default=1, ge=1)


class WeatherCurrent(BaseModel):
    temperature_2m: Optional[float] = None
    wind_speed_10m: Optional[float] = None
    precipitation: Optional[float] = None
    weather_code: Optional[int] = None
    temperature_unit: str = "°C"
    wind_speed_unit: str = "km/h"


class WeatherDailyDay(BaseModel):
    date: str
    temperature_2m_max: Optional[float] = None
    temperature_2m_min: Optional[float] = None
    precipitation_probability_max: Optional[int] = Field(default=None, ge=0, le=100)


class WeatherData(BaseModel):
    available: bool = False
    source: str = "open-meteo"
    data_status: str = Field(default="unavailable", description="live | cached | unavailable")
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = None
    current: Optional[WeatherCurrent] = None
    daily: List[WeatherDailyDay] = Field(default_factory=list)
    forecast_horizon_days: int = 3
    within_forecast_horizon: bool = True
    advisory_note: Optional[str] = None
    error: Optional[str] = None
    fetched_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class RouteEstimate(BaseModel):
    origin_name: str
    destination_name: str
    distance_km: float = Field(..., ge=0.0)
    duration_min: int = Field(..., ge=0)
    method: str = Field(..., description="verified_google_routes | estimated_geographic")
    encoded_polyline: Optional[str] = None
    note: Optional[str] = None
