from backend.data.kerala_catalog import load_kerala_catalog
from backend.data.scenarios import get_scenario
from backend.planner.feasibility import validate_feasibility
from backend.planner.solver import solve_itinerary
from backend.schemas import (
    CandidateCategory,
    CostItem,
    Itinerary,
    ItineraryDay,
    PriceConfidence,
    PricingUnit,
    ScheduledItem,
    TripVariant,
    WeatherCurrent,
    WeatherDailyDay,
    WeatherData,
)


def test_overlapping_activities_and_missing_stay_and_meals_detected():
    req = get_scenario("couple_kerala")
    req_2d = req.model_copy(update={"duration_days": 2})
    dummy_cost = CostItem(
        candidate_id="act-koc-01",
        label="A1",
        category=CandidateCategory.ACTIVITY,
        pricing_unit=PricingUnit.FREE,
        unit_price_inr=0,
        quantity=1,
        subtotal_inr=0,
        price_confidence=PriceConfidence.FIXTURE,
    )
    day1 = ItineraryDay(
        day_number=1,
        primary_destination="Kochi",
        items=[
            ScheduledItem(
                item_id="1", candidate_id="act-koc-01", category=CandidateCategory.ACTIVITY,
                title="Stop 1", destination="Kochi", start_time="10:00", end_time="12:00",
                lat=9.96, lon=76.24, cost_item=dummy_cost,
            ),
            ScheduledItem(
                item_id="2", candidate_id="act-koc-02", category=CandidateCategory.ACTIVITY,
                title="Stop 2", destination="Kochi", start_time="11:30", end_time="13:00",
                lat=9.96, lon=76.24, cost_item=dummy_cost,
            ),
        ],
    )
    day2 = ItineraryDay(day_number=2, primary_destination="Kochi", items=[])
    itin = Itinerary(itinerary_id="bad-1", trip_request=req_2d, days=[day1, day2])
    res = validate_feasibility(itin)
    assert res.feasible is False
    assert any("Overlap" in e for e in res.errors)
    assert any("Missing overnight accommodation" in e for e in res.errors)
    assert any("meal" in e.lower() for e in res.errors)


def test_weather_sensitivity_and_out_of_horizon_warnings():
    req = get_scenario("family_kerala_50k")
    weather_fixture = {
        "Kochi": WeatherData(
            available=True,
            within_forecast_horizon=True,
            current=WeatherCurrent(temperature_2m=27.0, weather_code=61),
            daily=[WeatherDailyDay(date="2026-12-04", temperature_2m_max=30.0, temperature_2m_min=24.0, precipitation_probability_max=80)],
        ),
        "Munnar": WeatherData(
            available=True,
            within_forecast_horizon=False,
            advisory_note="Outside 3-day horizon",
        ),
    }
    itin, fail = solve_itinerary(req, variant=TripVariant.BALANCED, weather_by_dest=weather_fixture)
    assert fail is None
    assert itin is not None
    assert any("Rain risk" in w or "Outside" in w for w in itin.feasibility_warnings)


def test_limited_mobility_and_vegetarian_and_exclusions():
    catalog = {c.candidate_id: c for c in load_kerala_catalog()}

    mob_req = get_scenario("limited_mobility")
    itin_mob, fail_mob = solve_itinerary(mob_req, variant=TripVariant.BALANCED)
    assert fail_mob is None and itin_mob is not None
    for day in itin_mob.days:
        for item in day.items:
            if item.category in (CandidateCategory.ACCOMMODATION, CandidateCategory.ACTIVITY, CandidateCategory.DINING):
                assert catalog[item.candidate_id].wheelchair_accessible is True

    veg_req = get_scenario("vegetarian_preference")
    itin_veg, fail_veg = solve_itinerary(veg_req, variant=TripVariant.BALANCED)
    assert fail_veg is None and itin_veg is not None
    for day in itin_veg.days:
        for item in day.items:
            if item.category == CandidateCategory.DINING:
                assert any(d.value == "vegetarian_available" for d in catalog[item.candidate_id].dietary_attributes)


def test_location_continuity_and_local_transport_completeness():
    req = get_scenario("family_kerala_50k")
    itin, fail = solve_itinerary(req, variant=TripVariant.BALANCED)
    assert fail is None and itin is not None

    # Verify Day 2, 4, 5 breakfast is in departure city before intercity transfer
    for d_idx, dep_city, arr_city in [(2, "Kochi", "Munnar"), (4, "Munnar", "Alleppey"), (5, "Alleppey", "Kochi")]:
        day = itin.days[d_idx - 1]
        bfast = next(i for i in day.items if i.item_id.endswith("-bfast"))
        ic = next(i for i in day.items if i.category == CandidateCategory.INTERCITY_TRANSPORT)
        assert bfast.destination == dep_city
        assert bfast.end_time <= ic.start_time
        assert ic.destination == arr_city
        assert any(i.category == CandidateCategory.LOCAL_TRANSPORT for i in day.items)

    # Inject a location continuity violation (Day 2 breakfast in Munnar before transfer)
    bad_itin = itin.model_copy(deep=True)
    bad_itin.days[1].items[0].destination = "Munnar"
    res = validate_feasibility(bad_itin)
    assert res.feasible is False
    assert any("Location continuity violation" in e for e in res.errors)

    # Inject missing local transport on Day 1 (>1.5 km span)
    no_tr_itin = itin.model_copy(deep=True)
    no_tr_itin.days[0].items = [i for i in no_tr_itin.days[0].items if i.category != CandidateCategory.LOCAL_TRANSPORT]
    res_tr = validate_feasibility(no_tr_itin)
    assert res_tr.feasible is False
    assert any("without local transport" in e for e in res_tr.errors)
