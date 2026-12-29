import json
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.services.ai_route_engine import ai_route_engine
from app.services.data_loader import data_loader


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


# ==============================================================================
# SECTION 7: 12 REQUIRED VERIFICATION TESTS
# ==============================================================================

def test_1_known_graph_connected_journey(client):
    """TEST 1: A known graph-connected journey (Madurai -> Usilampatti)."""
    payload = {
        "from": "Madurai",
        "to": "Usilampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["source"] == "VALIDATED_ROUTE"
    assert data["level"] == "LEVEL 1: VALIDATED ROUTE"
    assert len(data["routes"]) >= 1

    top = data["routes"][0]
    assert top["path"] == ["Madurai", "Usilampatti"]
    assert top["travel_time_min"] is not None
    assert top["transfers"] == 0
    assert top["validation_status"] == "VERIFIED_TRANSIT_GRAPH"
    assert "geometry" in top
    assert isinstance(top["geometry"], list)
    assert len(top["geometry"]) >= 2


def test_2_valid_multihop_journey(client):
    """TEST 2: A valid multi-hop journey (Kidaripatti -> Usilampatti (M))."""
    payload = {
        "from": "Kidaripatti",
        "to": "Usilampatti (M)",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert len(data["routes"]) >= 1
    top = data["routes"][0]
    assert len(top["path"]) >= 2
    assert "waypoints" in top
    assert len(top["waypoints"]) >= 2
    assert "stages" in top
    assert len(top["stages"]) >= 1
    assert top["transfers"] >= 0


def test_3_unavailable_graph_route(client):
    """TEST 3: An unavailable direct graph route uses Level 2 AI-assisted or Level 3 estimation."""
    payload = {
        "from": "Sivakasi",
        "to": "Madurai",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Route falls back beyond direct local graph path
    assert data["level"] in ("LEVEL 2: AI-ASSISTED ROUTE", "LEVEL 3: AI-GEOGRAPHIC ESTIMATE")
    assert len(data["routes"]) >= 1
    top = data["routes"][0]
    assert top["travel_time_min"] is not None
    # Public bus timetables unverified for AI/geographic fallback
    assert top["fare"] is None


def test_4_gemini_returning_invalid_json(client):
    """TEST 4: Gemini returning invalid JSON falls back gracefully without crashing."""
    invalid_gemini_text = "Sorry, as an AI I cannot produce the requested route in JSON format today."

    with patch.object(ai_route_engine, "_call_gemini_sdk", return_value=invalid_gemini_text):
        with patch.object(settings, "GEMINI_API_KEY", "mock-test-key"):
            payload = {
                "from": "Kidaripatti",
                "to": "Poolampatti",
                "date": "2026-10-10",
                "time": "08:00",
                "preference": "Fastest",
            }
            # System must not 500 error; falls back gracefully
            response = client.post("/recommend", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert len(data["routes"]) >= 1
            assert data["level"] in ("LEVEL 2: AI-ASSISTED ROUTE", "LEVEL 3: AI-GEOGRAPHIC ESTIMATE")


def test_5_gemini_api_timeout_or_quota_failure(client):
    """TEST 5: Gemini API timeout or quota failure (429) triggers clean fallback."""
    with patch.object(ai_route_engine, "_call_gemini_sdk", side_effect=Exception("429 ResourceExhausted: Quota exceeded")):
        with patch.object(settings, "GEMINI_API_KEY", "mock-test-key"):
            payload = {
                "from": "Vadipatti (TP)",
                "to": "Poolampatti",
                "date": "2026-10-10",
                "time": "08:00",
                "preference": "Fastest",
            }
            response = client.post("/recommend", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert len(data["routes"]) >= 1
            # Check warnings note the fallback or limitations
            assert len(data["warnings"]) >= 1


def test_6_unknown_or_unresolved_locations(client):
    """TEST 6: Unknown locations return clean 404 error rather than hallucinating paths."""
    payload = {
        "from": "NonExistentPlaceXYZ",
        "to": "Madurai",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 404
    data = response.json()
    assert "not found" in data["detail"].lower()


def test_7_missing_coordinates(client):
    """TEST 7: Locations with missing coordinates never generate fake coordinates."""
    # Test strict coordinate resolver
    lat, lon, has_coords = data_loader.get_location_coordinates("CompletelyFakeStop12345")
    assert lat is None
    assert lon is None
    assert has_coords is False

    # Simulate unresolved location with missing anchor coordinates
    mock_loc_rec = {
        "location_id": "L9999",
        "location_name": "GhostVillage",
        "location_type": "VILLAGE",
        "latitude": None,
        "longitude": None,
        "subdistrict_code": None,
    }
    with patch.object(data_loader, "get_geographic_anchor", return_value=(None, None, "UNRESOLVED_MISSING_COORDINATES")):
        with patch.object(data_loader, "resolve_location", return_value=mock_loc_rec):
            res = ai_route_engine.calculate_ai_routes("GhostVillage", "GhostVillage")
            # Must explain missing coordinates instead of fabricating numbers like 9.9252
            assert res["candidates"] == []
            assert "missing" in res["calculation_explanation"].lower() or "unavailable" in res["calculation_explanation"].lower()
            assert res["origin"]["latitude"] is None
            assert res["origin"]["longitude"] is None


def test_8_missing_fare_and_waiting_time_information(client):
    """TEST 8: Missing fare and waiting-time information is explicitly null/unavailable without fabrication."""
    payload = {
        "from": "Vadipatti (TP)",
        "to": "Poolampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()

    for route in data["routes"]:
        # Fare and waiting time must not be fabricated
        assert route["fare"] is None
        assert route["waiting_time_min"] is None
        assert route["metrics_status"]["fare"] == "unavailable"
        assert route["metrics_status"]["waiting_time"] == "unavailable"


def test_9_geographic_estimate_versus_verified_transit_labelling(client):
    """TEST 9: Geographic estimate vs verified transit route labelling is unambiguous."""
    # 1. Verified Transit Route
    res_verified = client.post("/recommend", json={
        "from": "Madurai",
        "to": "Usilampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }).json()
    assert res_verified["level"] == "LEVEL 1: VALIDATED ROUTE"
    assert res_verified["source"] == "VALIDATED_ROUTE"

    # 2. Level 3 Geographic Estimate
    geo_estimate = ai_route_engine._generate_geographic_estimate(
        origin_rec={"location_name": "VillageA", "location_type": "VILLAGE", "location_id": "L1"},
        dest_rec={"location_name": "VillageB", "location_type": "VILLAGE", "location_id": "L2"},
        o_lat=9.9252, o_lon=78.1198,
        d_lat=9.9698, d_lon=77.7963,
        straight_dist=35.0,
        max_candidates=1
    )
    assert geo_estimate["level"] == "LEVEL 3: GEOGRAPHIC ESTIMATE"
    assert geo_estimate["source"] == "GEOGRAPHIC_ESTIMATE"
    assert "not a confirmed public bus journey" in geo_estimate["calculation_explanation"].lower()
    assert geo_estimate["candidates"][0]["validation_status"] == "GEOGRAPHIC_ROAD_ESTIMATE"


def test_10_preference_based_ranking(client):
    """TEST 10: Preference-based ranking applies fallback when dominant metric is unavailable."""
    # Cheapest preference when fare is unavailable
    payload = {
        "from": "Vadipatti (TP)",
        "to": "Poolampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Cheapest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["preference"] == "Cheapest"
    # Fallback must be explicitly annotated
    assert "fallback" in data["scoring_mode"].lower()
    assert "fare unavailable" in data["scoring_mode"].lower()


def test_11_map_geometry_and_coordinate_validation(client):
    """TEST 11: Map geometry and coordinate validation for Leaflet compatibility."""
    payload = {
        "from": "Madurai",
        "to": "Usilampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()

    top_route = data["routes"][0]
    assert "geometry" in top_route
    geom = top_route["geometry"]
    assert isinstance(geom, list)
    assert len(geom) >= 2

    # Each geometry point must be [latitude, longitude] within realistic Madurai bounds (approx 8.5 to 11.0 lat, 76.5 to 79.5 lon)
    for pt in geom:
        assert len(pt) == 2
        lat, lon = pt[0], pt[1]
        assert 8.0 <= lat <= 12.0
        assert 76.0 <= lon <= 80.0

    # Also test rejection of hallucinated stops from AI
    mock_gemini_resp = {
        "candidates": [
            {
                "title": "Hallucinated Option",
                "strategy": "Fastest",
                "path": ["Madurai", "NonExistentStopAtlantis", "Usilampatti"],
                "transfers": 1,
                "reason": "Imaginary route"
            }
        ]
    }
    with patch.object(ai_route_engine, "_call_gemini_sdk", return_value=json.dumps(mock_gemini_resp)):
        validated = ai_route_engine._query_gemini_and_validate(
            context={},
            origin_rec={"location_name": "Madurai"},
            dest_rec={"location_name": "Usilampatti"},
            o_lat=9.9252, o_lon=78.1198,
            d_lat=9.9698, d_lon=77.7963,
        )
        # The candidate with hallucinated stop must be rejected!
        assert len(validated) == 0


def test_12_invalid_input(client):
    """TEST 12: Invalid input handling."""
    # A. Identical origin and destination (400)
    res1 = client.post("/recommend", json={
        "from": "Madurai",
        "to": "Madurai",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest"
    })
    assert res1.status_code == 400

    # B. Unsupported preference (400)
    res2 = client.post("/recommend", json={
        "from": "Madurai",
        "to": "Usilampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "SuperSonic"
    })
    assert res2.status_code == 400

    # C. Missing required fields (422)
    res3 = client.post("/recommend", json={
        "from": "Madurai"
    })
    assert res3.status_code == 422
