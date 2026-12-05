/**
 * Synchronized TypeScript contracts matching backend/schemas/*.py.
 */

export type BudgetScope = "destination_only" | "door_to_door" | "unspecified";
export type TravelPace = "relaxed" | "moderate" | "packed";
export type TripVariant = "budget" | "balanced" | "comfort";
export type CandidateCategory =
  | "accommodation"
  | "activity"
  | "dining"
  | "local_transport"
  | "intercity_transport";

export type PricingUnit =
  | "per_person"
  | "per_room"
  | "per_room_per_night"
  | "per_vehicle"
  | "per_group"
  | "per_trip"
  | "free"
  | "unknown";

export type PriceConfidence = "verified" | "estimated" | "fixture" | "unknown";

export type DataProvenance =
  | "verified_source"
  | "live_api"
  | "cached_api"
  | "curated_demonstration"
  | "geographic_estimate"
  | "unknown";

export type AvailabilityStatus =
  | "available_illustrative"
  | "live_verified"
  | "unknown"
  | "unavailable";

export type ValidationStatus = "unvalidated" | "valid" | "invalid" | "infeasible";
export type WalkingIntensity = "low" | "moderate" | "high" | "unknown";
export type CompanionSuitability =
  | "solo"
  | "couple"
  | "family_with_kids"
  | "seniors"
  | "group";

export type DietaryAttribute =
  | "vegetarian_available"
  | "vegan_available"
  | "halal_available"
  | "gluten_free_available"
  | "non_veg_specialty"
  | "unknown";

export interface TripRequest {
  destination: string;
  departure_city?: string | null;
  duration_days?: number | null;
  start_date?: string | null;
  end_date?: string | null;
  adults?: number | null;
  children: number;
  child_ages: number[];
  seniors: number;
  budget_inr?: number | null;
  budget_scope: BudgetScope;
  interests: string[];
  pace: TravelPace;
  accommodation_preferences: string[];
  transport_preferences: string[];
  dietary_restrictions: string[];
  mobility_requirements: string[];
  must_visit: string[];
  excluded_places: string[];
  explicit_assumptions: string[];
  clarification_needed: string[];
}

export interface TravelCandidate {
  candidate_id: string;
  category: CandidateCategory;
  name: string;
  destination: string;
  region: string;
  description: string;
  lat: number;
  lon: number;
  estimated_price_inr: number | null;
  pricing_unit: PricingUnit;
  price_confidence: PriceConfidence;
  provenance: DataProvenance;
  source_url?: string | null;
  data_freshness?: string | null;
  availability_status: AvailabilityStatus;
  estimated_duration_min?: number | null;
  opening_hours?: string | null;
  companion_suitability: CompanionSuitability[];
  dietary_attributes: DietaryAttribute[];
  wheelchair_accessible?: boolean | null;
  walking_intensity: WalkingIntensity;
  weather_sensitive?: boolean | null;
  interest_tags: string[];
  stay_type?: string | null;
  max_occupancy?: number | null;
  transport_mode?: string | null;
  origin_destination?: string | null;
  estimated_distance_km?: number | null;
  passenger_capacity?: number | null;
  luggage_notes?: string | null;
  estimation_method?: string | null;
  meal_types: string[];
}

export interface CostItem {
  candidate_id: string;
  label: string;
  category: CandidateCategory;
  pricing_unit: PricingUnit;
  unit_price_inr: number | null;
  quantity: number;
  subtotal_inr: number | null;
  price_confidence: PriceConfidence;
  assumptions: string[];
}

export interface CategoryTotals {
  accommodation_inr: number;
  transport_inr: number;
  dining_inr: number;
  activities_inr: number;
}

export interface ScheduledItem {
  item_id: string;
  candidate_id: string;
  category: CandidateCategory;
  title: string;
  destination: string;
  start_time: string;
  end_time: string;
  lat: number;
  lon: number;
  travel_duration_from_prev_min?: number | null;
  route_method?: string | null;
  cost_item: CostItem;
  explanation?: string | null;
}

export interface ItineraryDay {
  day_number: number;
  date_label?: string | null;
  primary_destination: string;
  weather_note?: string | null;
  items: ScheduledItem[];
  day_total_inr: number;
}

export interface Itinerary {
  itinerary_id: string;
  version: number;
  session_id?: string | null;
  variant: TripVariant;
  trip_request: TripRequest;
  days: ItineraryDay[];
  itemized_costs: CostItem[];
  category_totals: CategoryTotals;
  contingency_inr: number;
  total_estimated_inr: number;
  max_budget_inr?: number | null;
  remaining_budget_inr?: number | null;
  validation_status: ValidationStatus;
  within_budget?: boolean | null;
  feasibility_warnings: string[];
  explanations: string[];
  source_attribution: string[];
}

export interface ItineraryVariantSummary {
  variant: TripVariant;
  available: boolean;
  total_estimated_inr?: number | null;
  remaining_budget_inr?: number | null;
  unavailable_reason?: string | null;
  highlights: string[];
}

export interface WeatherCurrent {
  temperature_2m?: number | null;
  wind_speed_10m?: number | null;
  precipitation?: number | null;
  weather_code?: number | null;
  temperature_unit: string;
  wind_speed_unit: string;
}

export interface WeatherDailyDay {
  date: string;
  temperature_2m_max?: number | null;
  temperature_2m_min?: number | null;
  precipitation_probability_max?: number | null;
}

export interface WeatherData {
  available: boolean;
  source: string;
  data_status?: "live" | "cached" | "unavailable";
  latitude?: number | null;
  longitude?: number | null;
  timezone?: string | null;
  current?: WeatherCurrent | null;
  daily: WeatherDailyDay[];
  forecast_horizon_days: number;
  within_forecast_horizon: boolean;
  advisory_note?: string | null;
  error?: string | null;
  fetched_at: string;
}

export interface TripMemory {
  trip_request?: TripRequest | null;
  accepted_decisions: string[];
  rejected_candidates: string[];
  constraints: string[];
  open_questions: string[];
  selected_variant: TripVariant;
  last_itinerary_ref?: string | null;
  summary_notes: string;
  version: number;
}

export interface ClarificationQuestion {
  field_name: string;
  question: string;
  suggested_default?: string | null;
  options: string[];
}

export interface ClarificationRequest {
  message: string;
  questions: ClarificationQuestion[];
  editable_assumptions: Record<string, string>;
}

export interface TradeOffAlternative {
  title: string;
  description: string;
  estimated_savings_inr?: number | null;
  suggested_budget_inr?: number | null;
  suggested_duration_days?: number | null;
}

export interface StructuredPlanningFailure {
  reason_code: string;
  summary: string;
  violations: string[];
  alternatives: TradeOffAlternative[];
}

export type SSEEventType =
  | "status"
  | "clarification"
  | "token"
  | "itinerary"
  | "variants"
  | "memory"
  | "error"
  | "done";
