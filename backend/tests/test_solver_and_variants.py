import pytest

from backend.data.kerala_catalog import load_kerala_catalog
from backend.data.scenarios import get_scenario
from backend.planner.budget import validate_budget
from backend.planner.feasibility import validate_feasibility
from backend.planner.solver import solve_itinerary
from backend.planner.variants import generate_variants
from backend.schemas import TripRequest, TripVariant, ValidationStatus


def _assert_itinerary_invariants(itin, catalog_ids):
    assert itin.validation_status == ValidationStatus.VALID
    assert itin.within_budget is True
    if itin.max_budget_inr is not None:
        assert itin.total_estimated_inr <= itin.max_budget_inr
        assert itin.remaining_budget_inr == itin.max_budget_inr - itin.total_estimated_inr

    ct = itin.category_totals
    cat_sum = ct.accommodation_inr + ct.transport_inr + ct.dining_inr + ct.activities_inr
    assert cat_sum + itin.contingency_inr == itin.total_estimated_inr

    for item in itin.itemized_costs:
        assert item.candidate_id in catalog_ids
        assert item.subtotal_inr is not None and item.subtotal_inr >= 0

    b_res = validate_budget(itin)
    assert b_res.within_budget is True
    f_res = validate_feasibility(itin)
    assert f_res.feasible is True


def test_primary_kerala_family_50k_deterministic():
    req = get_scenario("family_kerala_50k")
    catalog_ids = {c.candidate_id for c in load_kerala_catalog()}

    itin_a, fail_a = solve_itinerary(req, variant=TripVariant.BALANCED)
    itin_b, fail_b = solve_itinerary(req, variant=TripVariant.BALANCED)

    assert fail_a is None and fail_b is None
    assert itin_a is not None and itin_b is not None
    _assert_itinerary_invariants(itin_a, catalog_ids)
    assert itin_a.total_estimated_inr == itin_b.total_estimated_inr
    assert [i.candidate_id for d in itin_a.days for i in d.items] == [
        i.candidate_id for d in itin_b.days for i in d.items
    ]


@pytest.mark.parametrize(
    "scenario_name",
    [
        "family_kerala_50k",
        "couple_kerala",
        "solo_traveler",
        "family_with_seniors",
        "tight_budget",
        "vegetarian_preference",
        "limited_mobility",
    ],
)
def test_supported_scenarios_satisfy_invariants(scenario_name):
    req = get_scenario(scenario_name)
    catalog_ids = {c.candidate_id for c in load_kerala_catalog()}
    variants = generate_variants(req)

    available_count = 0
    for variant, (itin, summary, failure) in variants.items():
        if summary.available:
            available_count += 1
            assert itin is not None
            _assert_itinerary_invariants(itin, catalog_ids)
        else:
            assert failure is not None
            assert summary.unavailable_reason is not None
    assert available_count >= 1


def test_infeasible_budget_and_missing_essentials_and_unsupported():
    # Impossible budget -> structured failure with alternatives
    inf_req = get_scenario("infeasible_budget")
    itin, fail = solve_itinerary(inf_req)
    assert itin is None
    assert fail is not None
    assert fail.reason_code == "PROVEN_BUDGET_INFEASIBLE"
    assert len(fail.alternatives) >= 1

    # Missing essentials -> MISSING_ESSENTIALS
    missing_req = TripRequest(destination="Kerala")
    itin_m, fail_m = solve_itinerary(missing_req)
    assert itin_m is None and fail_m is not None
    assert fail_m.reason_code == "MISSING_ESSENTIALS"

    # Unsupported destination -> UNSUPPORTED_DESTINATION
    unsup_req = TripRequest(destination="Tokyo", duration_days=4, adults=2, budget_inr=80000)
    itin_u, fail_u = solve_itinerary(unsup_req)
    assert itin_u is None and fail_u is not None
    assert fail_u.reason_code == "UNSUPPORTED_DESTINATION"


def test_tight_budget_variants_comfort_unavailable_or_within_cap():
    req = get_scenario("tight_budget")
    variants = generate_variants(req)
    for v, (itin, summary, _) in variants.items():
        if summary.available:
            assert itin is not None
            assert itin.total_estimated_inr <= req.budget_inr
