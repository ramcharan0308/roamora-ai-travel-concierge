from datetime import date
import pytest
from pydantic import ValidationError

from backend.schemas import (
    BudgetScope,
    CandidateCategory,
    DataProvenance,
    Itinerary,
    PriceConfidence,
    PricingUnit,
    TravelCandidate,
    TripRequest,
    ValidationStatus,
)


def test_valid_trip_request_and_missing_essentials_stay_none():
    req = TripRequest(destination="Kerala", budget_inr=50000)
    assert req.destination == "Kerala"
    assert req.departure_city is None
    assert req.duration_days is None
    assert req.adults is None
    assert req.budget_scope == BudgetScope.UNSPECIFIED


def test_invalid_trip_requests():
    with pytest.raises(ValidationError):
        TripRequest(destination="   ")
    with pytest.raises(ValidationError):
        TripRequest(destination="Kerala", budget_inr=0)
    with pytest.raises(ValidationError):
        TripRequest(destination="Kerala", budget_inr=-500)
    with pytest.raises(ValidationError):
        TripRequest(destination="Kerala", duration_days=0)
    with pytest.raises(ValidationError):
        TripRequest(destination="Kerala", adults=0, children=2)
    with pytest.raises(ValidationError):
        TripRequest(destination="Kerala", children=1, child_ages=[5, 7])
    with pytest.raises(ValidationError):
        TripRequest(
            destination="Kerala",
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 8),
        )
    with pytest.raises(ValidationError):
        TripRequest(
            destination="Kerala",
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            duration_days=5,
        )
    with pytest.raises(ValidationError):
        TripRequest(destination="Kerala", must_visit=["Munnar"], excluded_places=["munnar"])


def test_travel_candidate_pricing_and_coordinates():
    # Unknown price must stay None, never 0
    unknown_item = TravelCandidate(
        candidate_id="act-test-01",
        category=CandidateCategory.ACTIVITY,
        name="Test Spot",
        destination="Kochi",
        region="Kerala",
        description="Test description",
        lat=9.96,
        lon=76.24,
        estimated_price_inr=None,
        pricing_unit=PricingUnit.UNKNOWN,
        price_confidence=PriceConfidence.UNKNOWN,
        provenance=DataProvenance.UNKNOWN,
    )
    assert unknown_item.estimated_price_inr is None
    assert unknown_item.wheelchair_accessible is None

    # Unknown pricing_unit with price=0 must fail
    with pytest.raises(ValidationError):
        TravelCandidate(
            candidate_id="act-test-02",
            category=CandidateCategory.ACTIVITY,
            name="Bad Unknown",
            destination="Kochi",
            region="Kerala",
            description="Test",
            lat=9.96,
            lon=76.24,
            estimated_price_inr=0,
            pricing_unit=PricingUnit.UNKNOWN,
            price_confidence=PriceConfidence.UNKNOWN,
            provenance=DataProvenance.UNKNOWN,
        )

    # Negative price or out-of-range coordinates must fail
    with pytest.raises(ValidationError):
        TravelCandidate(
            candidate_id="act-test-03",
            category=CandidateCategory.ACTIVITY,
            name="Neg Price",
            destination="Kochi",
            region="Kerala",
            description="Test",
            lat=9.96,
            lon=76.24,
            estimated_price_inr=-100,
            pricing_unit=PricingUnit.PER_PERSON,
            price_confidence=PriceConfidence.ESTIMATED,
            provenance=DataProvenance.CURATED_DEMONSTRATION,
        )

    with pytest.raises(ValidationError):
        TravelCandidate(
            candidate_id="act-test-04",
            category=CandidateCategory.ACTIVITY,
            name="Bad Lat",
            destination="Kochi",
            region="Kerala",
            description="Test",
            lat=95.0,
            lon=76.24,
            estimated_price_inr=0,
            pricing_unit=PricingUnit.FREE,
            price_confidence=PriceConfidence.FIXTURE,
            provenance=DataProvenance.CURATED_DEMONSTRATION,
        )


def test_unvalidated_itinerary_cannot_claim_within_budget():
    req = TripRequest(destination="Kerala", duration_days=5, adults=2, budget_inr=50000)
    with pytest.raises(ValidationError):
        Itinerary(
            itinerary_id="itin-1",
            trip_request=req,
            validation_status=ValidationStatus.UNVALIDATED,
            within_budget=True,
        )

    valid_itin = Itinerary(
        itinerary_id="itin-2",
        trip_request=req,
        validation_status=ValidationStatus.UNVALIDATED,
        within_budget=None,
    )
    roundtrip = Itinerary.model_validate_json(valid_itin.model_dump_json())
    assert roundtrip.itinerary_id == "itin-2"
    assert roundtrip.within_budget is None
