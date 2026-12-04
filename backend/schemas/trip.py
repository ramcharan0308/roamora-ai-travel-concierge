from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator


class BudgetScope(str, Enum):
    DESTINATION_ONLY = "destination_only"
    DOOR_TO_DOOR = "door_to_door"
    UNSPECIFIED = "unspecified"


class TravelPace(str, Enum):
    RELAXED = "relaxed"
    MODERATE = "moderate"
    PACKED = "packed"


class TripVariant(str, Enum):
    BUDGET = "budget"
    BALANCED = "balanced"
    COMFORT = "comfort"


class CandidateCategory(str, Enum):
    ACCOMMODATION = "accommodation"
    ACTIVITY = "activity"
    DINING = "dining"
    LOCAL_TRANSPORT = "local_transport"
    INTERCITY_TRANSPORT = "intercity_transport"


class PricingUnit(str, Enum):
    PER_PERSON = "per_person"
    PER_ROOM = "per_room"
    PER_ROOM_PER_NIGHT = "per_room_per_night"
    PER_VEHICLE = "per_vehicle"
    PER_GROUP = "per_group"
    PER_TRIP = "per_trip"
    FREE = "free"
    UNKNOWN = "unknown"


class PriceConfidence(str, Enum):
    VERIFIED = "verified"
    ESTIMATED = "estimated"
    FIXTURE = "fixture"
    UNKNOWN = "unknown"


class DataProvenance(str, Enum):
    VERIFIED_SOURCE = "verified_source"
    LIVE_API = "live_api"
    CACHED_API = "cached_api"
    CURATED_DEMONSTRATION = "curated_demonstration"
    GEOGRAPHIC_ESTIMATE = "geographic_estimate"
    UNKNOWN = "unknown"


class AvailabilityStatus(str, Enum):
    AVAILABLE_ILLUSTRATIVE = "available_illustrative"
    LIVE_VERIFIED = "live_verified"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


class ValidationStatus(str, Enum):
    UNVALIDATED = "unvalidated"
    VALID = "valid"
    INVALID = "invalid"
    INFEASIBLE = "infeasible"


class WalkingIntensity(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    UNKNOWN = "unknown"


class CompanionSuitability(str, Enum):
    SOLO = "solo"
    COUPLE = "couple"
    FAMILY_WITH_KIDS = "family_with_kids"
    SENIORS = "seniors"
    GROUP = "group"


class DietaryAttribute(str, Enum):
    VEGETARIAN_AVAILABLE = "vegetarian_available"
    VEGAN_AVAILABLE = "vegan_available"
    HALAL_AVAILABLE = "halal_available"
    GLUTEN_FREE_AVAILABLE = "gluten_free_available"
    NON_VEG_SPECIALTY = "non_veg_specialty"
    UNKNOWN = "unknown"


class TripRequest(BaseModel):
    """Structured user trip request; missing essentials remain explicitly None."""

    destination: str = Field(..., min_length=1, max_length=120)
    departure_city: Optional[str] = Field(default=None, max_length=120)
    duration_days: Optional[int] = Field(default=None, ge=1, le=30)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    adults: Optional[int] = Field(default=None, ge=0, le=20)
    children: int = Field(default=0, ge=0, le=20)
    child_ages: List[int] = Field(default_factory=list)
    seniors: int = Field(default=0, ge=0, le=20)
    budget_inr: Optional[int] = Field(default=None, gt=0, le=10_000_000)
    budget_scope: BudgetScope = BudgetScope.UNSPECIFIED
    interests: List[str] = Field(default_factory=list)
    pace: TravelPace = TravelPace.MODERATE
    accommodation_preferences: List[str] = Field(default_factory=list)
    transport_preferences: List[str] = Field(default_factory=list)
    dietary_restrictions: List[str] = Field(default_factory=list)
    mobility_requirements: List[str] = Field(default_factory=list)
    must_visit: List[str] = Field(default_factory=list)
    excluded_places: List[str] = Field(default_factory=list)
    explicit_assumptions: List[str] = Field(default_factory=list)
    clarification_needed: List[str] = Field(default_factory=list)

    @field_validator("destination", "departure_city")
    @classmethod
    def strip_text(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Location string cannot be empty or whitespace.")
        return cleaned

    @field_validator("child_ages")
    @classmethod
    def validate_child_ages(cls, ages: List[int]) -> List[int]:
        for age in ages:
            if age < 0 or age > 17:
                raise ValueError(f"Child age must be between 0 and 17, got {age}.")
        return ages

    @model_validator(mode="after")
    def validate_trip_consistency(self) -> "TripRequest":
        if self.adults is not None or self.seniors > 0 or self.children > 0:
            adult_or_senior = (self.adults or 0) + self.seniors
            if adult_or_senior < 1:
                raise ValueError("At least 1 adult or senior traveler is required when party size is specified.")

        if self.child_ages and len(self.child_ages) > self.children:
            raise ValueError("Length of child_ages cannot exceed children count.")

        if self.start_date and self.end_date:
            if self.end_date < self.start_date:
                raise ValueError("end_date cannot be earlier than start_date.")
            computed_days = (self.end_date - self.start_date).days + 1
            if self.duration_days is not None and self.duration_days != computed_days:
                raise ValueError(
                    f"duration_days ({self.duration_days}) does not match date range ({computed_days} days)."
                )

        overlap = set(p.lower() for p in self.must_visit) & set(p.lower() for p in self.excluded_places)
        if overlap:
            raise ValueError(f"Places cannot be both must_visit and excluded: {sorted(overlap)}")

        return self


class TravelCandidate(BaseModel):
    """Grounded candidate item from curated dataset or live API."""

    candidate_id: str = Field(..., min_length=3, max_length=100, pattern=r"^[a-z0-9][a-z0-9\-_]+$")
    category: CandidateCategory
    name: str = Field(..., min_length=1, max_length=160)
    destination: str = Field(..., min_length=1, max_length=80)
    region: str = Field(..., min_length=1, max_length=80)
    description: str = Field(..., min_length=1, max_length=600)
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)

    estimated_price_inr: Optional[int] = Field(default=None, ge=0)
    pricing_unit: PricingUnit
    price_confidence: PriceConfidence
    provenance: DataProvenance
    source_url: Optional[HttpUrl] = None
    data_freshness: Optional[str] = Field(default=None, max_length=80)
    availability_status: AvailabilityStatus = AvailabilityStatus.UNKNOWN

    estimated_duration_min: Optional[int] = Field(default=None, gt=0, le=1440)
    opening_hours: Optional[str] = Field(default=None, max_length=120)
    companion_suitability: List[CompanionSuitability] = Field(default_factory=list)
    dietary_attributes: List[DietaryAttribute] = Field(default_factory=lambda: [DietaryAttribute.UNKNOWN])
    wheelchair_accessible: Optional[bool] = None
    walking_intensity: WalkingIntensity = WalkingIntensity.UNKNOWN
    weather_sensitive: Optional[bool] = None
    interest_tags: List[str] = Field(default_factory=list)

    # Optional category-specific metadata
    stay_type: Optional[str] = Field(default=None, max_length=60)
    max_occupancy: Optional[int] = Field(default=None, ge=1, le=20)
    transport_mode: Optional[str] = Field(default=None, max_length=60)
    origin_destination: Optional[str] = Field(default=None, max_length=120)
    estimated_distance_km: Optional[float] = Field(default=None, gt=0)
    passenger_capacity: Optional[int] = Field(default=None, ge=1, le=60)
    luggage_notes: Optional[str] = Field(default=None, max_length=160)
    estimation_method: Optional[str] = Field(default=None, max_length=120)
    meal_types: List[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_pricing_integrity(self) -> "TravelCandidate":
        if self.pricing_unit == PricingUnit.FREE:
            if self.estimated_price_inr not in (0, None):
                raise ValueError("Free candidates must have estimated_price_inr == 0 or None.")
            self.estimated_price_inr = 0
        elif self.pricing_unit == PricingUnit.UNKNOWN:
            if self.estimated_price_inr is not None:
                raise ValueError("Unknown pricing_unit must have estimated_price_inr == None (never 0).")
        else:
            if self.estimated_price_inr is None:
                raise ValueError(f"Pricing unit '{self.pricing_unit.value}' requires a non-null integer INR price.")
        return self


class CostEstimateContract(BaseModel):
    """Input contract for Phase 3 deterministic cost calculation."""

    candidate_id: str
    pricing_unit: PricingUnit
    unit_price_inr: Optional[int] = Field(default=None, ge=0)
    price_confidence: PriceConfidence
    quantity: int = Field(default=1, ge=1)
    nights: int = Field(default=1, ge=1)
    rooms_assumed: Optional[int] = Field(default=None, ge=1)
    vehicles_assumed: Optional[int] = Field(default=None, ge=1)
    pricing_assumptions: List[str] = Field(default_factory=list)


class CostItem(BaseModel):
    """Itemized cost line in integer INR."""

    candidate_id: str
    label: str
    category: CandidateCategory
    pricing_unit: PricingUnit
    unit_price_inr: Optional[int] = Field(default=None, ge=0)
    quantity: int = Field(default=1, ge=1)
    subtotal_inr: Optional[int] = Field(default=None, ge=0)
    price_confidence: PriceConfidence
    assumptions: List[str] = Field(default_factory=list)


class CategoryTotals(BaseModel):
    accommodation_inr: int = Field(default=0, ge=0)
    transport_inr: int = Field(default=0, ge=0)
    dining_inr: int = Field(default=0, ge=0)
    activities_inr: int = Field(default=0, ge=0)


class ScheduledItem(BaseModel):
    item_id: str
    candidate_id: str
    category: CandidateCategory
    title: str
    destination: str
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    travel_duration_from_prev_min: Optional[int] = Field(default=None, ge=0)
    route_method: Optional[str] = None
    cost_item: CostItem
    explanation: Optional[str] = None


class ItineraryDay(BaseModel):
    day_number: int = Field(..., ge=1, le=30)
    date_label: Optional[str] = None
    primary_destination: str
    weather_note: Optional[str] = None
    items: List[ScheduledItem] = Field(default_factory=list)
    day_total_inr: int = Field(default=0, ge=0)


class Itinerary(BaseModel):
    """Authoritative itinerary contract; unvalidated plans cannot claim within_budget=True."""

    itinerary_id: str
    version: int = Field(default=1, ge=1)
    session_id: Optional[str] = None
    variant: TripVariant = TripVariant.BALANCED
    trip_request: TripRequest
    days: List[ItineraryDay] = Field(default_factory=list)
    itemized_costs: List[CostItem] = Field(default_factory=list)
    category_totals: CategoryTotals = Field(default_factory=CategoryTotals)
    contingency_inr: int = Field(default=0, ge=0)
    total_estimated_inr: int = Field(default=0, ge=0)
    max_budget_inr: Optional[int] = Field(default=None, gt=0)
    remaining_budget_inr: Optional[int] = None
    validation_status: ValidationStatus = ValidationStatus.UNVALIDATED
    within_budget: Optional[bool] = None
    feasibility_warnings: List[str] = Field(default_factory=list)
    explanations: List[str] = Field(default_factory=list)
    source_attribution: List[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def enforce_validation_guard(self) -> "Itinerary":
        if self.validation_status == ValidationStatus.UNVALIDATED and self.within_budget is True:
            raise ValueError("Unvalidated itineraries cannot be marked within_budget=True.")
        return self


class ItineraryVariantSummary(BaseModel):
    variant: TripVariant
    available: bool
    total_estimated_inr: Optional[int] = Field(default=None, ge=0)
    remaining_budget_inr: Optional[int] = None
    unavailable_reason: Optional[str] = None
    highlights: List[str] = Field(default_factory=list)
