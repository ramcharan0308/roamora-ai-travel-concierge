from __future__ import annotations

from functools import lru_cache
from typing import Dict, List, Optional

from backend.schemas.trip import (
    AvailabilityStatus,
    CandidateCategory,
    CompanionSuitability,
    DataProvenance,
    DietaryAttribute,
    PriceConfidence,
    PricingUnit,
    TravelCandidate,
    WalkingIntensity,
)

CATALOG_VERIFICATION_DATE = "2026-12-04"

_DEMO_PROVENANCE = {
    "price_confidence": PriceConfidence.FIXTURE,
    "provenance": DataProvenance.CURATED_DEMONSTRATION,
    "data_freshness": f"curated_fixture_{CATALOG_VERIFICATION_DATE}",
    "availability_status": AvailabilityStatus.AVAILABLE_ILLUSTRATIVE,
    "source_url": None,
}


def _stay(
    cid: str,
    name: str,
    dest: str,
    lat: float,
    lon: float,
    price: int,
    stay_type: str,
    occ: int,
    desc: str,
    suit: List[CompanionSuitability],
    wheelchair: Optional[bool] = None,
    tags: Optional[List[str]] = None,
) -> dict:
    return {
        "candidate_id": cid,
        "category": CandidateCategory.ACCOMMODATION,
        "name": f"[Demo Profile] {name}",
        "destination": dest,
        "region": "Kerala",
        "description": desc,
        "lat": lat,
        "lon": lon,
        "estimated_price_inr": price,
        "pricing_unit": PricingUnit.PER_ROOM_PER_NIGHT,
        "stay_type": stay_type,
        "max_occupancy": occ,
        "companion_suitability": suit,
        "dietary_attributes": [DietaryAttribute.UNKNOWN],
        "wheelchair_accessible": wheelchair,
        "walking_intensity": WalkingIntensity.LOW,
        "weather_sensitive": False,
        "interest_tags": tags or [stay_type],
        **_DEMO_PROVENANCE,
    }


def _act(
    cid: str,
    name: str,
    dest: str,
    lat: float,
    lon: float,
    price: Optional[int],
    unit: PricingUnit,
    dur: int,
    desc: str,
    tags: List[str],
    suit: List[CompanionSuitability],
    walk: WalkingIntensity,
    weather_sens: bool,
    wheelchair: Optional[bool] = None,
    hours: Optional[str] = None,
) -> dict:
    return {
        "candidate_id": cid,
        "category": CandidateCategory.ACTIVITY,
        "name": name,
        "destination": dest,
        "region": "Kerala",
        "description": desc,
        "lat": lat,
        "lon": lon,
        "estimated_price_inr": price,
        "pricing_unit": unit,
        "estimated_duration_min": dur,
        "opening_hours": hours,
        "companion_suitability": suit,
        "dietary_attributes": [DietaryAttribute.UNKNOWN],
        "wheelchair_accessible": wheelchair,
        "walking_intensity": walk,
        "weather_sensitive": weather_sens,
        "interest_tags": tags,
        **_DEMO_PROVENANCE,
    }


def _dine(
    cid: str,
    name: str,
    dest: str,
    lat: float,
    lon: float,
    price: int,
    meals: List[str],
    desc: str,
    dietary: List[DietaryAttribute],
    suit: List[CompanionSuitability],
    wheelchair: Optional[bool] = None,
) -> dict:
    return {
        "candidate_id": cid,
        "category": CandidateCategory.DINING,
        "name": f"[Demo Profile] {name}",
        "destination": dest,
        "region": "Kerala",
        "description": desc,
        "lat": lat,
        "lon": lon,
        "estimated_price_inr": price,
        "pricing_unit": PricingUnit.PER_PERSON,
        "estimated_duration_min": 60,
        "meal_types": meals,
        "companion_suitability": suit,
        "dietary_attributes": dietary,
        "wheelchair_accessible": wheelchair,
        "walking_intensity": WalkingIntensity.LOW,
        "weather_sensitive": False,
        "interest_tags": ["food", "dining"] + meals,
        **_DEMO_PROVENANCE,
    }


def _trans(
    cid: str,
    cat: CandidateCategory,
    name: str,
    dest: str,
    orig_dest: str,
    lat: float,
    lon: float,
    price: int,
    unit: PricingUnit,
    mode: str,
    dist_km: float,
    dur_min: int,
    cap: Optional[int],
    luggage: str,
    desc: str,
) -> dict:
    return {
        "candidate_id": cid,
        "category": cat,
        "name": name,
        "destination": dest,
        "region": "Kerala",
        "description": desc,
        "lat": lat,
        "lon": lon,
        "estimated_price_inr": price,
        "pricing_unit": unit,
        "estimated_duration_min": dur_min,
        "transport_mode": mode,
        "origin_destination": orig_dest,
        "estimated_distance_km": dist_km,
        "passenger_capacity": cap,
        "luggage_notes": luggage,
        "estimation_method": "geographic_haversine_demo_estimate",
        "companion_suitability": [
            CompanionSuitability.SOLO,
            CompanionSuitability.COUPLE,
            CompanionSuitability.FAMILY_WITH_KIDS,
            CompanionSuitability.SENIORS,
            CompanionSuitability.GROUP,
        ],
        "dietary_attributes": [DietaryAttribute.UNKNOWN],
        "wheelchair_accessible": None,
        "walking_intensity": WalkingIntensity.LOW,
        "weather_sensitive": False,
        "interest_tags": ["transport", mode],
        "price_confidence": PriceConfidence.FIXTURE,
        "provenance": DataProvenance.GEOGRAPHIC_ESTIMATE,
        "data_freshness": f"curated_fixture_{CATALOG_VERIFICATION_DATE}",
        "availability_status": AvailabilityStatus.AVAILABLE_ILLUSTRATIVE,
        "source_url": None,
    }


_ALL_SUIT = [
    CompanionSuitability.SOLO,
    CompanionSuitability.COUPLE,
    CompanionSuitability.FAMILY_WITH_KIDS,
    CompanionSuitability.SENIORS,
    CompanionSuitability.GROUP,
]
_FAM_COUPLE = [
    CompanionSuitability.COUPLE,
    CompanionSuitability.FAMILY_WITH_KIDS,
    CompanionSuitability.SENIORS,
]


_RAW_KERALA_RECORDS: List[dict] = [
    # =========================================================================
    # ACCOMMODATION (27 candidates: 9 Kochi, 9 Munnar, 9 Alleppey)
    # =========================================================================
    # Kochi (9)
    _stay("stay-koc-01", "Fort Kochi Heritage Hostel & Private Rooms", "Kochi", 9.9658, 76.2421, 1400, "budget", 2, "Simple clean private rooms near Fort Kochi promenade.", [CompanionSuitability.SOLO, CompanionSuitability.COUPLE], False, ["budget", "heritage"]),
    _stay("stay-koc-02", "Princess Street Courtyard Homestay", "Kochi", 9.9672, 76.2435, 2200, "homestay", 3, "Family-run homestay with courtyard breakfast option.", _ALL_SUIT, False, ["homestay", "family"]),
    _stay("stay-koc-03", "Mattancherry Spice Quarter Inn", "Kochi", 9.9585, 76.2591, 2400, "budget", 3, "Walkable base near Jew Town and spice markets.", _ALL_SUIT, None, ["budget", "culture"]),
    _stay("stay-koc-04", "Ernakulam Central Family Suites", "Kochi", 9.9816, 76.2999, 3200, "mid_range", 4, "Spacious 4-guest family suite with elevator access.", _ALL_SUIT, True, ["family", "accessible"]),
    _stay("stay-koc-05", "Marine Drive Harbour View Hotel", "Kochi", 9.9772, 76.2775, 3800, "mid_range", 3, "Mid-range waterfront hotel with easy cab pickup.", _ALL_SUIT, True, ["mid_range", "waterfront"]),
    _stay("stay-koc-06", "Vypeen Island Coastal Cottages", "Kochi", 9.9912, 76.2248, 3500, "family_hotel", 4, "Quiet coastal cottages accessible via short ferry or bridge.", _FAM_COUPLE, None, ["beach", "family"]),
    _stay("stay-koc-07", "Fort Kochi Colonial Boutique Stay", "Kochi", 9.9661, 76.2412, 5400, "resort", 3, "Restored heritage-style rooms with pool and garden.", _FAM_COUPLE, True, ["comfort", "heritage"]),
    _stay("stay-koc-08", "Willingdon Island Waterfront Resort", "Kochi", 9.9554, 76.2671, 6800, "resort", 4, "Full-service harbour resort with kids pool and step-free lobby.", _ALL_SUIT, True, ["resort", "comfort"]),
    _stay("stay-koc-09", "Cherai Beach Family Villa", "Kochi", 10.1416, 76.1783, 4200, "family_hotel", 4, "Beachfront family villa 45 mins north of Fort Kochi.", _FAM_COUPLE, None, ["beach", "relaxation"]),

    # Munnar (9)
    _stay("stay-mun-01", "Munnar Town Backpacker & Family Lodge", "Munnar", 10.0889, 77.0595, 1600, "budget", 2, "Basic hillside lodge close to Munnar bus stand.", [CompanionSuitability.SOLO, CompanionSuitability.COUPLE], False, ["budget"]),
    _stay("stay-mun-02", "Chithirapuram Tea Valley Homestay", "Munnar", 10.0442, 77.0418, 2500, "homestay", 4, "Home-cooked Kerala breakfast and valley views.", _ALL_SUIT, False, ["homestay", "nature"]),
    _stay("stay-mun-03", "Pallivasal Cardamom Grove Cottages", "Munnar", 10.0568, 77.0561, 2900, "family_hotel", 4, "Quiet cottage cluster surrounded by spice gardens.", _FAM_COUPLE, None, ["family", "nature"]),
    _stay("stay-mun-04", "Old Munnar Riverside Hotel", "Munnar", 10.0861, 77.0623, 3400, "mid_range", 3, "Central mid-range hotel with ground-floor room requests.", _ALL_SUIT, True, ["mid_range", "accessible"]),
    _stay("stay-mun-05", "Devikulam Misty Hills Stay", "Munnar", 10.0624, 77.1032, 3900, "family_hotel", 4, "Family-friendly rooms near tea estates.", _FAM_COUPLE, None, ["family", "tea_gardens"]),
    _stay("stay-mun-06", "Anachal Pine Ridge Suites", "Munnar", 10.0321, 77.0322, 4300, "mid_range", 4, "Spacious family suites with parking for private cabs.", _ALL_SUIT, True, ["mid_range", "family"]),
    _stay("stay-mun-07", "Lockhart Tea Estate Bungalow", "Munnar", 10.0491, 77.1229, 5800, "resort", 4, "Scenic tea-plantation stay with guided estate walks.", _FAM_COUPLE, False, ["comfort", "tea_gardens"]),
    _stay("stay-mun-08", "Suryanelli Cloud Mist Resort", "Munnar", 10.0255, 77.1751, 6900, "resort", 4, "Hilltop resort with valley-view balconies.", [CompanionSuitability.COUPLE, CompanionSuitability.FAMILY_WITH_KIDS], False, ["resort", "comfort"]),
    _stay("stay-mun-09", "Adimali Spice Hills Family Resort", "Munnar", 10.0117, 76.9533, 4600, "resort", 4, "Accessible resort on the Kochi-Munnar approach road.", _ALL_SUIT, True, ["resort", "accessible"]),

    # Alleppey (9)
    _stay("stay-all-01", "Alleppey Beachside Budget Guesthouse", "Alleppey", 9.4926, 76.3189, 1500, "budget", 2, "Simple guesthouse a short walk from Alleppey Beach.", [CompanionSuitability.SOLO, CompanionSuitability.COUPLE], False, ["budget", "beach"]),
    _stay("stay-all-02", "Punnamada Canal View Homestay", "Alleppey", 9.5032, 76.3471, 2400, "homestay", 4, "Backwater-facing homestay with canoe access.", _ALL_SUIT, False, ["homestay", "backwaters"]),
    _stay("stay-all-03", "Vembanad Lakefront Family Rooms", "Alleppey", 9.5284, 76.3512, 3100, "family_hotel", 4, "Lakefront rooms with lawn space for children.", _FAM_COUPLE, True, ["family", "backwaters"]),
    _stay("stay-all-04", "Alappuzha Town Heritage Inn", "Alleppey", 9.4981, 76.3388, 3300, "mid_range", 3, "Ground-floor accessible rooms near boat jetty.", _ALL_SUIT, True, ["mid_range", "accessible"]),
    _stay("stay-all-05", "Marari Palm Grove Cottages", "Alleppey", 9.6012, 76.2981, 4400, "family_hotel", 4, "Peaceful cottages near Marari Beach.", _FAM_COUPLE, None, ["beach", "relaxation"]),
    _stay("stay-all-06", "Kuttanad Paddy & Canal Retreat", "Alleppey", 9.4618, 76.3911, 4900, "resort", 4, "Backwater village resort with boat transfers.", _FAM_COUPLE, False, ["resort", "backwaters"]),
    _stay("stay-all-07", "Shared Day-Cruise + Land Stay Package", "Alleppey", 9.5011, 76.3442, 4200, "houseboat", 4, "Budget-friendly land room paired with shared backwater cruise.", _ALL_SUIT, False, ["houseboat", "budget"]),
    _stay("stay-all-08", "Private 2-Bedroom Family Houseboat (Overnight)", "Alleppey", 9.5045, 76.3498, 9500, "houseboat", 4, "Illustrative private 2-bedroom overnight houseboat with meals.", _FAM_COUPLE, False, ["houseboat", "comfort"]),
    _stay("stay-all-09", "Kumarakom-Border Backwater Resort", "Alleppey", 9.5612, 76.4125, 7200, "resort", 4, "Full-service backwater resort with pool and step-free paths.", _ALL_SUIT, True, ["resort", "comfort"]),

    # =========================================================================
    # ACTIVITIES & ATTRACTIONS (36 candidates: 12 Kochi, 12 Munnar, 12 Alleppey)
    # =========================================================================
    # Kochi (12)
    _act("act-koc-01", "Fort Kochi Chinese Fishing Nets Promenade", "Kochi", 9.9686, 76.2428, 0, PricingUnit.FREE, 60, "Iconic coastal promenade with cantilevered fishing nets.", ["sightseeing", "family", "beach"], _ALL_SUIT, WalkingIntensity.LOW, True, True, "Open 24 hours (indicative)"),
    _act("act-koc-02", "St. Francis Church & Vasco da Gama Square Walk", "Kochi", 9.9665, 76.2442, 0, PricingUnit.FREE, 45, "Historic church and shaded heritage square.", ["culture", "heritage", "sightseeing"], _ALL_SUIT, WalkingIntensity.LOW, False, True),
    _act("act-koc-03", "Mattancherry Palace (Dutch Palace)", "Kochi", 9.9583, 76.2594, 50, PricingUnit.PER_PERSON, 75, "16th-century palace showcasing Kerala murals.", ["culture", "heritage"], _ALL_SUIT, WalkingIntensity.LOW, False, None),
    _act("act-koc-04", "Jew Town & Spice Market Stroll", "Kochi", 9.9574, 76.2602, 0, PricingUnit.FREE, 90, "Pedestrian lane with antique shops and spice warehouses.", ["culture", "sightseeing"], _ALL_SUIT, WalkingIntensity.MODERATE, True, False),
    _act("act-koc-05", "Kerala Kathakali Evening Performance", "Kochi", 9.9639, 76.2429, 500, PricingUnit.PER_PERSON, 90, "Traditional classical dance-drama and makeup demonstration.", ["culture", "family", "relaxation"], _ALL_SUIT, WalkingIntensity.LOW, False, True),
    _act("act-koc-06", "Marine Drive Sunset Ferry Ride", "Kochi", 9.9781, 76.2752, 150, PricingUnit.PER_PERSON, 60, "Calm public/shared harbour boat ride at sunset.", ["sightseeing", "family", "backwaters"], _ALL_SUIT, WalkingIntensity.LOW, True, None),
    _act("act-koc-07", "Kerala Folklore Museum Visit", "Kochi", 9.9331, 76.2989, 250, PricingUnit.PER_PERSON, 90, "Architectural museum displaying Kerala folk art and artifacts.", ["culture", "heritage", "family"], _ALL_SUIT, WalkingIntensity.MODERATE, False, False),
    _act("act-koc-08", "Cherai Beach Afternoon & Shallow Swim", "Kochi", 10.1419, 76.1781, 0, PricingUnit.FREE, 150, "Wide sandy beach suitable for families.", ["beach", "relaxation", "family"], _ALL_SUIT, WalkingIntensity.LOW, True, None),
    _act("act-koc-09", "Fort Kochi Guided Heritage Cycle Tour", "Kochi", 9.9668, 76.2430, 900, PricingUnit.PER_PERSON, 120, "Morning guided cycling loop through Fort Kochi.", ["adventure", "heritage"], [CompanionSuitability.SOLO, CompanionSuitability.COUPLE], WalkingIntensity.HIGH, True, False),
    _act("act-koc-10", "Subhash Bose Park Waterfront Lawn", "Kochi", 9.9736, 76.2784, 0, PricingUnit.FREE, 60, "Shaded public park ideal for children and seniors.", ["family", "relaxation", "nature"], _ALL_SUIT, WalkingIntensity.LOW, True, True),
    _act("act-koc-11", "Indo-Portuguese Museum", "Kochi", 9.9635, 76.2414, 100, PricingUnit.PER_PERSON, 60, "Compact museum inside Bishop's House garden.", ["culture", "heritage"], _ALL_SUIT, WalkingIntensity.LOW, False, None),
    _act("act-koc-12", "Mangalavanam Bird Sanctuary Walk", "Kochi", 9.9885, 76.2725, 0, PricingUnit.FREE, 60, "Small urban mangrove sanctuary in Ernakulam.", ["nature", "wildlife"], _ALL_SUIT, WalkingIntensity.LOW, True, None),

    # Munnar (12)
    _act("act-mun-01", "Eravikulam National Park (Rajamalai)", "Munnar", 10.1972, 77.0589, 200, PricingUnit.PER_PERSON, 180, "Protected Nilgiri tahr habitat with park shuttle bus.", ["wildlife", "nature", "family"], _ALL_SUIT, WalkingIntensity.MODERATE, True, None),
    _act("act-mun-02", "Kannan Devan Tea Museum", "Munnar", 10.0972, 77.0528, 150, PricingUnit.PER_PERSON, 90, "Tea processing history and tasting demo.", ["culture", "family", "sightseeing"], _ALL_SUIT, WalkingIntensity.LOW, False, True),
    _act("act-mun-03", "Mattupetty Dam & Boating Lake", "Munnar", 10.1066, 77.1243, 300, PricingUnit.PER_PERSON, 120, "Scenic reservoir with optional pedal/motor boating.", ["nature", "family", "sightseeing"], _ALL_SUIT, WalkingIntensity.LOW, True, True),
    _act("act-mun-04", "Echo Point Lakeside Stop", "Munnar", 10.1235, 77.1456, 50, PricingUnit.PER_PERSON, 45, "Popular family stop along Kundala Lake.", ["sightseeing", "family", "nature"], _ALL_SUIT, WalkingIntensity.LOW, True, True),
    _act("act-mun-05", "Kundala Dam & Shaded Garden", "Munnar", 10.1432, 77.1976, 50, PricingUnit.PER_PERSON, 60, "Arch dam and calm lakeside garden.", ["nature", "relaxation", "family"], _ALL_SUIT, WalkingIntensity.LOW, True, True),
    _act("act-mun-06", "Top Station Panoramic Viewpoint", "Munnar", 10.1267, 77.2462, 50, PricingUnit.PER_PERSON, 90, "High-altitude viewpoint overlooking the Western Ghats.", ["sightseeing", "nature"], _FAM_COUPLE, WalkingIntensity.MODERATE, True, False),
    _act("act-mun-07", "Pothamedu Tea Plantation Viewpoint", "Munnar", 10.0674, 77.0491, 0, PricingUnit.FREE, 45, "Roadside viewpoint over rolling tea plantations.", ["sightseeing", "nature"], _ALL_SUIT, WalkingIntensity.LOW, True, True),
    _act("act-mun-08", "Blossom Hydel Park", "Munnar", 10.0752, 77.0574, 40, PricingUnit.PER_PERSON, 90, "Riverside garden with gentle paths and kids play area.", ["family", "relaxation", "nature"], _ALL_SUIT, WalkingIntensity.LOW, True, True),
    _act("act-mun-09", "Attukad Waterfalls Viewpoint", "Munnar", 10.0475, 77.0442, 0, PricingUnit.FREE, 60, "Scenic waterfall viewpoint between Munnar and Pallivasal.", ["nature", "sightseeing"], _ALL_SUIT, WalkingIntensity.MODERATE, True, False),
    _act("act-mun-10", "Spice Garden Guided Walk", "Munnar", 10.0365, 77.0321, 200, PricingUnit.PER_PERSON, 75, "Educational walk through cardamom, pepper, and vanilla plants.", ["nature", "family", "culture"], _ALL_SUIT, WalkingIntensity.LOW, True, None),
    _act("act-mun-11", "Kolukkumalai Jeep Sunrise Excursion", "Munnar", 10.0792, 77.2211, 2500, PricingUnit.PER_VEHICLE, 210, "Rugged off-road jeep ride to high-elevation tea estate.", ["adventure", "nature"], [CompanionSuitability.SOLO, CompanionSuitability.COUPLE], WalkingIntensity.HIGH, True, False),
    _act("act-mun-12", "Carmelagiri Elephant Park", "Munnar", 10.1008, 77.1045, 400, PricingUnit.PER_PERSON, 60, "Short nature park stop on the Mattupetty road.", ["family", "wildlife"], _FAM_COUPLE, WalkingIntensity.LOW, True, None),

    # Alleppey (12)
    _act("act-all-01", "Alleppey Backwater Shikara Boat Cruise (3 hrs)", "Alleppey", 9.5019, 76.3452, 1800, PricingUnit.PER_VEHICLE, 180, "Shaded motorized shikara through narrow canals; family-friendly.", ["backwaters", "family", "relaxation"], _ALL_SUIT, WalkingIntensity.LOW, True, None),
    _act("act-all-02", "Kuttanad Village Canoe Paddle (2 hrs)", "Alleppey", 9.4721, 76.3821, 900, PricingUnit.PER_VEHICLE, 120, "Quiet country-boat ride past paddy fields and village homes.", ["backwaters", "nature", "culture"], _FAM_COUPLE, WalkingIntensity.LOW, True, False),
    _act("act-all-03", "Alleppey Beach & Historic Pier Sunset", "Alleppey", 9.4922, 76.3177, 0, PricingUnit.FREE, 90, "Open sandy beach with paved promenade.", ["beach", "family", "relaxation"], _ALL_SUIT, WalkingIntensity.LOW, True, True),
    _act("act-all-04", "Marari Beach Half-Day Relaxation", "Alleppey", 9.6004, 76.2974, 0, PricingUnit.FREE, 180, "Calm palm-fringed beach ideal for families.", ["beach", "relaxation", "family"], _ALL_SUIT, WalkingIntensity.LOW, True, None),
    _act("act-all-05", "Punnamada Lake Public Ferry Ride", "Alleppey", 9.5038, 76.3461, 40, PricingUnit.PER_PERSON, 90, "Low-cost state water transport ferry across backwater canals.", ["backwaters", "sightseeing"], _ALL_SUIT, WalkingIntensity.LOW, True, None),
    _act("act-all-06", "Vembanad Lake Sunset Viewing", "Alleppey", 9.5311, 76.3532, 0, PricingUnit.FREE, 60, "Lakeside promenade overlooking Vembanad Lake.", ["nature", "relaxation"], _ALL_SUIT, WalkingIntensity.LOW, True, True),
    _act("act-all-07", "Ambalapuzha Sri Krishna Temple Visit", "Alleppey", 9.3833, 76.3688, 0, PricingUnit.FREE, 60, "Historic Kerala-style temple famous for traditional architecture.", ["culture", "heritage"], _ALL_SUIT, WalkingIntensity.LOW, False, None),
    _act("act-all-08", "Pathiramanal Island Birding Boat Trip", "Alleppey", 9.6186, 76.3847, 1200, PricingUnit.PER_VEHICLE, 150, "Boat excursion to small migratory bird island on Vembanad.", ["wildlife", "nature", "backwaters"], _FAM_COUPLE, WalkingIntensity.MODERATE, True, False),
    _act("act-all-09", "Revi Karunakaran Memorial Museum", "Alleppey", 9.4979, 76.3292, 200, PricingUnit.PER_PERSON, 75, "Indoor private museum of porcelain, ivory, and crystal.", ["culture", "heritage"], _ALL_SUIT, WalkingIntensity.LOW, False, True),
    _act("act-all-10", "Coir Craft & Village Workshop Demo", "Alleppey", 9.5142, 76.3321, 150, PricingUnit.PER_PERSON, 60, "Demonstration of traditional coconut-fiber coir spinning.", ["culture", "family"], _ALL_SUIT, WalkingIntensity.LOW, False, None),
    _act("act-all-11", "Ayurvedic Family Wellness Massage (Intro)", "Alleppey", 9.4955, 76.3251, 1200, PricingUnit.PER_PERSON, 75, "Relaxing traditional Kerala wellness session.", ["relaxation"], [CompanionSuitability.COUPLE, CompanionSuitability.SENIORS, CompanionSuitability.SOLO], WalkingIntensity.LOW, False, True),
    _act("act-all-12", "Alleppey Lighthouse & Sea View", "Alleppey", 9.4932, 76.3204, 50, PricingUnit.PER_PERSON, 45, "Historic coastal lighthouse with panoramic sea views.", ["sightseeing", "heritage"], _ALL_SUIT, WalkingIntensity.MODERATE, True, False),

    # =========================================================================
    # DINING (18 candidates: 6 Kochi, 6 Munnar, 6 Alleppey)
    # =========================================================================
    # Kochi (6)
    _dine("dine-koc-01", "Fort Kochi Appam & Stew Breakfast Cafe", "Kochi", 9.9655, 76.2432, 220, ["breakfast"], "Traditional Kerala appam, puttu, and vegetable stew.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.VEGAN_AVAILABLE], _ALL_SUIT, True),
    _dine("dine-koc-02", "Ernakulam Pure Veg Sadya Kitchen", "Kochi", 9.9792, 76.2865, 280, ["lunch", "dinner"], "Traditional vegetarian banana-leaf sadya and South Indian meals.", [DietaryAttribute.VEGETARIAN_AVAILABLE], _ALL_SUIT, True),
    _dine("dine-koc-03", "Princess Street Family Bistro", "Kochi", 9.9669, 76.2425, 420, ["lunch", "dinner"], "Casual family dining with Kerala curries and mild kid-friendly dishes.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.NON_VEG_SPECIALTY], _ALL_SUIT, None),
    _dine("dine-koc-04", "Harbour Seafood & Veg Grill", "Kochi", 9.9681, 76.2448, 550, ["dinner"], "Coastal seafood and vegetarian platters near the fishing nets.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.NON_VEG_SPECIALTY], _FAM_COUPLE, True),
    _dine("dine-koc-05", "Mattancherry Tea & Snacks Corner", "Kochi", 9.9589, 76.2598, 160, ["breakfast", "lunch"], "Light dosas, banana fritters, and chai.", [DietaryAttribute.VEGETARIAN_AVAILABLE], _ALL_SUIT, None),
    _dine("dine-koc-06", "Marine Drive Family Thali House", "Kochi", 9.9778, 76.2768, 320, ["lunch", "dinner"], "Accessible ground-floor dining with veg and non-veg thalis.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.HALAL_AVAILABLE], _ALL_SUIT, True),

    # Munnar (6)
    _dine("dine-mun-01", "Munnar Hilltop Dosa & Idli Spot", "Munnar", 10.0882, 77.0602, 180, ["breakfast"], "Fresh hot idli, masala dosa, and filter coffee.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.VEGAN_AVAILABLE], _ALL_SUIT, True),
    _dine("dine-mun-02", "Old Munnar Pure Veg Mess", "Munnar", 10.0869, 77.0615, 240, ["lunch", "dinner"], "Wholesome vegetarian Kerala & Tamil meals.", [DietaryAttribute.VEGETARIAN_AVAILABLE], _ALL_SUIT, None),
    _dine("dine-mun-03", "Tea Valley Family Kitchen", "Munnar", 10.0781, 77.0585, 380, ["lunch", "dinner"], "Warm soups, parottas, veg curries, and kid-friendly options.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.NON_VEG_SPECIALTY], _ALL_SUIT, True),
    _dine("dine-mun-04", "Chithirapuram Spice Bistro", "Munnar", 10.0455, 77.0425, 450, ["dinner"], "Cardamom-infused regional dishes with calm family seating.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.NON_VEG_SPECIALTY], _FAM_COUPLE, None),
    _dine("dine-mun-05", "Mattupetty Road Bakery & Cafe", "Munnar", 10.0951, 77.0681, 200, ["breakfast", "lunch"], "Quick sandwiches, puffs, and tea en route to dams.", [DietaryAttribute.VEGETARIAN_AVAILABLE], _ALL_SUIT, True),
    _dine("dine-mun-06", "Devikulam Homestead Dining", "Munnar", 10.0631, 77.1011, 350, ["lunch", "dinner"], "Simple home-style Kerala rice, sambar, and stir-fries.", [DietaryAttribute.VEGETARIAN_AVAILABLE], _ALL_SUIT, None),

    # Alleppey (6)
    _dine("dine-all-01", "Alappuzha Puttu & Kadala Morning Cafe", "Alleppey", 9.4972, 76.3361, 190, ["breakfast"], "Classic puttu, kadala curry, and appam.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.VEGAN_AVAILABLE], _ALL_SUIT, True),
    _dine("dine-all-02", "Kuttanad Vegetarian Sadya House", "Alleppey", 9.4988, 76.3375, 290, ["lunch"], "Authentic vegetarian Kerala sadya served on banana leaf.", [DietaryAttribute.VEGETARIAN_AVAILABLE], _ALL_SUIT, True),
    _dine("dine-all-03", "Punnamada Backwater Family Restaurant", "Alleppey", 9.5025, 76.3455, 450, ["lunch", "dinner"], "Canal-side dining with both veg curries and karimeen fish.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.NON_VEG_SPECIALTY], _ALL_SUIT, True),
    _dine("dine-all-04", "Beach Road Family Grill & Curries", "Alleppey", 9.4931, 76.3198, 400, ["dinner"], "Relaxed evening restaurant near Alleppey Beach.", [DietaryAttribute.VEGETARIAN_AVAILABLE, DietaryAttribute.NON_VEG_SPECIALTY], _FAM_COUPLE, None),
    _dine("dine-all-05", "Marari Coconut Grove Cafe", "Alleppey", 9.6009, 76.2988, 320, ["breakfast", "lunch"], "Fresh coconut water, dosa, and light coastal meals.", [DietaryAttribute.VEGETARIAN_AVAILABLE], _ALL_SUIT, None),
    _dine("dine-all-06", "Alleppey Town Pure Veg Tiffin", "Alleppey", 9.4995, 76.3342, 210, ["breakfast", "dinner"], "Budget-friendly vegetarian South Indian tiffin.", [DietaryAttribute.VEGETARIAN_AVAILABLE], _ALL_SUIT, True),

    # =========================================================================
    # TRANSPORT (12 candidates: Intercity + Local)
    # =========================================================================
    _trans("tr-ic-01", CandidateCategory.INTERCITY_TRANSPORT, "Kochi to Munnar Private AC Sedan", "Munnar", "Kochi -> Munnar", 10.0889, 77.0595, 3400, PricingUnit.PER_VEHICLE, "private_cab", 128.0, 240, 4, "Fits 2 large + 2 cabin bags", "Illustrative private sedan transfer from Kochi to Munnar."),
    _trans("tr-ic-02", CandidateCategory.INTERCITY_TRANSPORT, "Kochi to Munnar Private AC Innova/SUV", "Munnar", "Kochi -> Munnar", 10.0889, 77.0595, 4600, PricingUnit.PER_VEHICLE, "private_suv", 128.0, 240, 6, "Fits 4 large bags + stroller", "Illustrative family SUV transfer from Kochi to Munnar."),
    _trans("tr-ic-03", CandidateCategory.INTERCITY_TRANSPORT, "Kochi to Munnar KSRTC Express Bus", "Munnar", "Kochi -> Munnar", 10.0889, 77.0595, 220, PricingUnit.PER_PERSON, "public_bus", 128.0, 285, 45, "Overhead rack / under-bus bay", "Illustrative state bus fare per seat from Ernakulam to Munnar."),
    _trans("tr-ic-04", CandidateCategory.INTERCITY_TRANSPORT, "Munnar to Alleppey Private AC Sedan", "Alleppey", "Munnar -> Alleppey", 9.4981, 76.3388, 4200, PricingUnit.PER_VEHICLE, "private_cab", 172.0, 285, 4, "Fits 2 large + 2 cabin bags", "Illustrative private sedan transfer descending from Munnar to Alleppey."),
    _trans("tr-ic-05", CandidateCategory.INTERCITY_TRANSPORT, "Munnar to Alleppey Private AC Innova/SUV", "Alleppey", "Munnar -> Alleppey", 9.4981, 76.3388, 5500, PricingUnit.PER_VEHICLE, "private_suv", 172.0, 285, 6, "Fits 4 large bags", "Illustrative family SUV transfer from Munnar to Alleppey."),
    _trans("tr-ic-06", CandidateCategory.INTERCITY_TRANSPORT, "Munnar to Alleppey KSRTC Bus", "Alleppey", "Munnar -> Alleppey", 9.4981, 76.3388, 280, PricingUnit.PER_PERSON, "public_bus", 172.0, 340, 45, "Under-bus luggage bay", "Illustrative public bus connection from Munnar to Alleppey."),
    _trans("tr-ic-07", CandidateCategory.INTERCITY_TRANSPORT, "Alleppey to Kochi Private AC Sedan", "Kochi", "Alleppey -> Kochi", 9.9658, 76.2421, 2000, PricingUnit.PER_VEHICLE, "private_cab", 58.0, 95, 4, "Fits 2 large + 2 cabin bags", "Illustrative return sedan transfer from Alleppey to Kochi."),
    _trans("tr-ic-08", CandidateCategory.INTERCITY_TRANSPORT, "Alleppey to Kochi Express Train (2S/CC)", "Kochi", "Alleppey -> Kochi", 9.9658, 76.2421, 120, PricingUnit.PER_PERSON, "train", 58.0, 75, None, "Overhead luggage racks", "Illustrative rail fare between Alappuzha and Ernakulam."),
    _trans("tr-ic-09", CandidateCategory.INTERCITY_TRANSPORT, "Alleppey to Kochi KSRTC Fast Passenger", "Kochi", "Alleppey -> Kochi", 9.9658, 76.2421, 110, PricingUnit.PER_PERSON, "public_bus", 58.0, 105, 45, "Cabin/rack space", "Illustrative highway bus between Alappuzha and Kochi."),
    _trans("tr-loc-01", CandidateCategory.LOCAL_TRANSPORT, "Kochi Local Full-Day Auto/Cab Loop", "Kochi", "Kochi Local", 9.9668, 76.2430, 1200, PricingUnit.PER_VEHICLE, "local_cab", 25.0, 480, 4, "Day-pack space", "Illustrative full-day local transport within Fort Kochi & Ernakulam."),
    _trans("tr-loc-02", CandidateCategory.LOCAL_TRANSPORT, "Munnar Local Sightseeing Cab (8 hrs)", "Munnar", "Munnar Local", 10.0889, 77.0595, 2200, PricingUnit.PER_VEHICLE, "local_cab", 55.0, 480, 4, "Day-pack space", "Illustrative 8-hour local cab covering Mattupetty, Echo Point, and Tea Museum."),
    _trans("tr-loc-03", CandidateCategory.LOCAL_TRANSPORT, "Alleppey Local Auto & Jetty Transfers", "Alleppey", "Alleppey Local", 9.4981, 76.3388, 600, PricingUnit.PER_VEHICLE, "auto_rickshaw", 15.0, 240, 3, "Light day bags", "Illustrative local auto-rickshaw transfers to boat jetty and beach."),
]


@lru_cache(maxsize=1)
def load_kerala_catalog() -> List[TravelCandidate]:
    """Validate and return all Kerala demonstration candidates."""
    validated: List[TravelCandidate] = []
    seen_ids = set()
    for raw in _RAW_KERALA_RECORDS:
        candidate = TravelCandidate(**raw)
        if candidate.candidate_id in seen_ids:
            raise ValueError(f"Duplicate candidate_id detected: {candidate.candidate_id}")
        seen_ids.add(candidate.candidate_id)
        validated.append(candidate)
    return validated


def filter_candidates(
    *,
    destination: Optional[str] = None,
    category: Optional[CandidateCategory] = None,
    max_price_inr: Optional[int] = None,
    min_price_inr: Optional[int] = None,
    interests: Optional[List[str]] = None,
    companion: Optional[CompanionSuitability] = None,
    dietary: Optional[DietaryAttribute] = None,
    wheelchair_accessible: Optional[bool] = None,
    max_walking_intensity: Optional[WalkingIntensity] = None,
    meal_type: Optional[str] = None,
) -> List[TravelCandidate]:
    """Filter validated Kerala candidates using explicit criteria."""
    catalog = load_kerala_catalog()
    walking_rank = {
        WalkingIntensity.LOW: 1,
        WalkingIntensity.MODERATE: 2,
        WalkingIntensity.HIGH: 3,
        WalkingIntensity.UNKNOWN: 99,
    }

    results: List[TravelCandidate] = []
    for item in catalog:
        if destination and item.destination.lower() != destination.strip().lower():
            continue
        if category and item.category != category:
            continue
        if max_price_inr is not None:
            if item.estimated_price_inr is None or item.estimated_price_inr > max_price_inr:
                continue
        if min_price_inr is not None:
            if item.estimated_price_inr is None or item.estimated_price_inr < min_price_inr:
                continue
        if interests:
            wanted = {i.lower() for i in interests}
            have = {t.lower() for t in item.interest_tags}
            if not (wanted & have):
                continue
        if companion and companion not in item.companion_suitability:
            continue
        if dietary and dietary not in item.dietary_attributes:
            continue
        if wheelchair_accessible is True and item.wheelchair_accessible is not True:
            continue
        if max_walking_intensity is not None:
            if walking_rank[item.walking_intensity] > walking_rank[max_walking_intensity]:
                continue
        if meal_type and meal_type.lower() not in [m.lower() for m in item.meal_types]:
            continue
        results.append(item)
    return results


def get_catalog_stats() -> Dict[str, Dict[str, int]]:
    """Return candidate counts grouped by category and destination."""
    catalog = load_kerala_catalog()
    by_category: Dict[str, int] = {}
    by_destination: Dict[str, int] = {}
    for item in catalog:
        by_category[item.category.value] = by_category.get(item.category.value, 0) + 1
        by_destination[item.destination] = by_destination.get(item.destination, 0) + 1
    return {"by_category": by_category, "by_destination": by_destination, "total": {"all": len(catalog)}}
