from backend.data import OFFLINE_SCENARIOS, filter_candidates, get_catalog_stats, get_scenario, load_kerala_catalog
from backend.schemas import (
    CandidateCategory,
    CompanionSuitability,
    DataProvenance,
    DietaryAttribute,
    WalkingIntensity,
)


def test_kerala_catalog_loads_and_has_expected_coverage():
    catalog = load_kerala_catalog()
    stats = get_catalog_stats()

    assert len(catalog) >= 90
    assert len({c.candidate_id for c in catalog}) == len(catalog)
    assert set(stats["by_destination"].keys()) == {"Kochi", "Munnar", "Alleppey"}

    assert 25 <= stats["by_category"][CandidateCategory.ACCOMMODATION.value] <= 30
    assert 35 <= stats["by_category"][CandidateCategory.ACTIVITY.value] <= 40
    assert stats["by_category"][CandidateCategory.DINING.value] >= 15
    assert (
        stats["by_category"][CandidateCategory.INTERCITY_TRANSPORT.value]
        + stats["by_category"][CandidateCategory.LOCAL_TRANSPORT.value]
    ) >= 10

    for item in catalog:
        assert 8.0 <= item.lat <= 13.0
        assert 74.0 <= item.lon <= 78.0
        assert item.provenance in (DataProvenance.CURATED_DEMONSTRATION, DataProvenance.GEOGRAPHIC_ESTIMATE)


def test_kerala_catalog_filters():
    munnar_stays = filter_candidates(
        destination="Munnar",
        category=CandidateCategory.ACCOMMODATION,
        max_price_inr=3500,
    )
    assert len(munnar_stays) >= 3
    assert all(s.destination == "Munnar" and (s.estimated_price_inr or 0) <= 3500 for s in munnar_stays)

    veg_alleppey = filter_candidates(
        destination="Alleppey",
        category=CandidateCategory.DINING,
        dietary=DietaryAttribute.VEGETARIAN_AVAILABLE,
    )
    assert len(veg_alleppey) >= 4

    accessible_low_walk = filter_candidates(
        destination="Kochi",
        wheelchair_accessible=True,
        max_walking_intensity=WalkingIntensity.LOW,
    )
    assert len(accessible_low_walk) >= 3

    family_backwaters = filter_candidates(
        interests=["backwaters"],
        companion=CompanionSuitability.FAMILY_WITH_KIDS,
    )
    assert len(family_backwaters) >= 4


def test_offline_demonstration_scenarios():
    expected_keys = {
        "family_kerala_50k",
        "couple_kerala",
        "solo_traveler",
        "family_with_seniors",
        "tight_budget",
        "infeasible_budget",
        "vegetarian_preference",
        "limited_mobility",
    }
    assert expected_keys.issubset(set(OFFLINE_SCENARIOS.keys()))
    primary = get_scenario("family_kerala_50k")
    assert primary.duration_days == 5
    assert primary.budget_inr == 50000
    assert primary.adults == 2
    assert primary.children == 2
