import math
import pytest

from backend.planner.budget import allocate_budget, validate_budget
from backend.planner.pricing import (
    calculate_item_cost,
    calculate_itinerary_cost,
    rooms_required,
    vehicles_required,
)
from backend.schemas import (
    CandidateCategory,
    DataProvenance,
    Itinerary,
    PriceConfidence,
    PricingUnit,
    TravelCandidate,
    TripRequest,
    ValidationStatus,
)


def _cand(cid: str, cat: CandidateCategory, price, unit: PricingUnit, conf=PriceConfidence.FIXTURE, occ=None, cap=None):
    return TravelCandidate(
        candidate_id=cid,
        category=cat,
        name=f"Cand {cid}",
        destination="Kochi",
        region="Kerala",
        description="Test candidate",
        lat=9.96,
        lon=76.24,
        estimated_price_inr=price,
        pricing_unit=unit,
        price_confidence=conf,
        provenance=DataProvenance.CURATED_DEMONSTRATION,
        max_occupancy=occ,
        passenger_capacity=cap,
    )


@pytest.mark.parametrize(
    "adults,children,seniors,max_occ,expected_rooms",
    [
        (2, 0, 0, 2, 1),
        (2, 2, 0, 4, 1),
        (2, 2, 0, 2, 2),
        (2, 1, 2, 3, 2),
    ],
)
def test_rooms_required_scaling(adults, children, seniors, max_occ, expected_rooms):
    req = TripRequest(destination="Kerala", adults=adults, children=children, seniors=seniors, duration_days=5, budget_inr=50000)
    assert rooms_required(req, max_occ) == expected_rooms


@pytest.mark.parametrize(
    "adults,children,cap,expected_veh",
    [(1, 0, 4, 1), (2, 2, 4, 1), (4, 2, 4, 2), (4, 2, 6, 1)],
)
def test_vehicles_required_scaling(adults, children, cap, expected_veh):
    req = TripRequest(destination="Kerala", adults=adults, children=children, duration_days=5, budget_inr=50000)
    assert vehicles_required(req, cap) == expected_veh


def test_pricing_units_and_unknown_never_zero():
    req = TripRequest(destination="Kerala", adults=2, children=2, duration_days=5, budget_inr=50000)

    stay = _cand("stay-1", CandidateCategory.ACCOMMODATION, 2500, PricingUnit.PER_ROOM_PER_NIGHT, occ=2)
    stay_cost = calculate_item_cost(stay, req, nights=4)
    assert stay_cost.subtotal_inr == 2500 * 2 * 4  # 2 rooms * 4 nights

    act_pp = _cand("act-1", CandidateCategory.ACTIVITY, 200, PricingUnit.PER_PERSON)
    assert calculate_item_cost(act_pp, req).subtotal_inr == 800  # 4 travelers

    act_free = _cand("act-2", CandidateCategory.ACTIVITY, 0, PricingUnit.FREE)
    assert calculate_item_cost(act_free, req).subtotal_inr == 0

    act_unk = _cand("act-3", CandidateCategory.ACTIVITY, None, PricingUnit.UNKNOWN, conf=PriceConfidence.UNKNOWN)
    unk_cost = calculate_item_cost(act_unk, req)
    assert unk_cost.subtotal_inr is None

    veh = _cand("tr-1", CandidateCategory.INTERCITY_TRANSPORT, 4600, PricingUnit.PER_VEHICLE, cap=6)
    assert calculate_item_cost(veh, req).subtotal_inr == 4600

    grp = _cand("grp-1", CandidateCategory.ACTIVITY, 1500, PricingUnit.PER_GROUP)
    assert calculate_item_cost(grp, req).subtotal_inr == 1500


def test_contingency_exact_and_no_double_counting():
    req = TripRequest(destination="Kerala", adults=2, duration_days=3, budget_inr=20000)
    c1 = calculate_item_cost(_cand("stay-01", CandidateCategory.ACCOMMODATION, 2000, PricingUnit.PER_ROOM_PER_NIGHT, PriceConfidence.FIXTURE, occ=2), req, nights=2)
    c2 = calculate_item_cost(_cand("act-01", CandidateCategory.ACTIVITY, 500, PricingUnit.PER_PERSON, PriceConfidence.VERIFIED), req)
    totals, cont, total, rem, unk = calculate_itinerary_cost([c1, c2], 20000, contingency_pct=0.15)
    assert totals.accommodation_inr == 4000
    assert totals.activities_inr == 1000
    # Contingency applies only to uncertain (non-verified) subtotal (4000 * 0.15 = 600)
    assert cont == math.ceil(4000 * 0.15)
    assert total == 4000 + 1000 + cont
    assert rem == 20000 - total
    assert unk == []


def test_validate_budget_exact_and_one_rupee_over():
    req = TripRequest(destination="Kerala", adults=1, duration_days=2, budget_inr=1150)
    c1 = calculate_item_cost(_cand("dine-01", CandidateCategory.DINING, 1000, PricingUnit.PER_PERSON, PriceConfidence.ESTIMATED), req)
    # 1000 + 15% (150) = 1150 -> exact fit
    itin_exact = Itinerary(itinerary_id="i1", trip_request=req, itemized_costs=[c1], max_budget_inr=1150, validation_status=ValidationStatus.UNVALIDATED)
    res_exact = validate_budget(itin_exact, contingency_pct=0.15)
    assert res_exact.within_budget is True
    assert res_exact.remaining_budget_inr == 0

    # 1 rupee over -> fail
    itin_over = Itinerary(itinerary_id="i2", trip_request=req, itemized_costs=[c1], max_budget_inr=1149, validation_status=ValidationStatus.UNVALIDATED)
    res_over = validate_budget(itin_over, contingency_pct=0.15)
    assert res_over.within_budget is False
    assert res_over.remaining_budget_inr == -1


def test_validate_budget_rejects_unknown_price_item():
    req = TripRequest(destination="Kerala", adults=2, duration_days=2, budget_inr=50000)
    unk = calculate_item_cost(_cand("unk-01", CandidateCategory.ACTIVITY, None, PricingUnit.UNKNOWN, PriceConfidence.UNKNOWN), req)
    itin = Itinerary(itinerary_id="i3", trip_request=req, itemized_costs=[unk], max_budget_inr=50000)
    res = validate_budget(itin)
    assert res.within_budget is False
    assert "unk-01" in res.unknown_price_candidate_ids


def test_budget_allocation_targets():
    req = TripRequest(destination="Kerala", adults=2, children=2, duration_days=5, budget_inr=50000)
    alloc = allocate_budget(req, contingency_pct=0.15)
    assert alloc["spendable_target"] + alloc["contingency_reserve"] == 50000
    assert alloc["accommodation"] > alloc["activities"]
