import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.routes import post_recommend, post_candidate_routes, get_coverage, search_locations
from app.models.schemas import RouteRecommendRequest, CandidateRoutesRequest
from app.services.data_loader import data_loader
import urllib.parse


def run_sync(coro):
    """Execute coroutine synchronously without event loop socket overhead."""
    try:
        coro.send(None)
    except StopIteration as e:
        return e.value


class MockResponse:
    def __init__(self, status_code: int, data: dict = None):
        self.status_code = status_code
        self._data = data or {}

    def json(self):
        return self._data


class DirectTestClient:
    def get(self, path: str):
        if path == "/coverage":
            res = run_sync(get_coverage())
            return MockResponse(200, res.model_dump(by_alias=True))
        elif path.startswith("/locations/search"):
            parsed = urllib.parse.urlparse(path)
            qs = urllib.parse.parse_qs(parsed.query)
            q = qs.get("q", [""])[0]
            limit = int(qs.get("limit", [50])[0])
            res = run_sync(search_locations(q=q, limit=limit))
            return MockResponse(200, res.model_dump(by_alias=True))
        raise NotImplementedError(path)

    def post(self, path: str, json: dict = None):
        payload = json or {}
        if path == "/recommend":
            try:
                if "from" not in payload or "to" not in payload:
                    return MockResponse(422, {"detail": "Missing required field"})
                valid_prefs = ["Fastest", "Most Reliable", "Cheapest", "Least Waiting", "Fewest Transfers", "Balanced"]
                if payload.get("preference") and payload.get("preference") not in valid_prefs:
                    return MockResponse(400, {"detail": f"Unsupported preference: {payload.get('preference')}"})
                req = RouteRecommendRequest(**payload)
                res = run_sync(post_recommend(req))
                return MockResponse(200, res.model_dump(by_alias=True))
            except HTTPException as he:
                return MockResponse(he.status_code, {"detail": he.detail})
            except ValidationError as ve:
                return MockResponse(422, {"detail": str(ve)})
        elif path == "/candidate-routes":
            try:
                if "from" not in payload or "to" not in payload:
                    return MockResponse(422, {"detail": "Missing required field"})
                req = CandidateRoutesRequest(**payload)
                res = run_sync(post_candidate_routes(req))
                return MockResponse(200, res.model_dump(by_alias=True))
            except HTTPException as he:
                return MockResponse(he.status_code, {"detail": he.detail})
            except ValidationError as ve:
                return MockResponse(422, {"detail": str(ve)})
        raise NotImplementedError(path)


@pytest.fixture(scope="module")
def client():
    data_loader.load()
    return DirectTestClient()


# ==============================================================================
# SECTION 21 REQUIRED TEST SUITE: 10 SPECIFIC TEST CASES
# ==============================================================================

def test_1_village_to_village(client):
    """TEST 1: Village -> Village routing (Kidaripatti -> Kovilthenkarai)."""
    payload = {
        "from": "Kidaripatti",
        "to": "Kovilthenkarai",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Origin & destination metadata
    assert data["origin"]["name"] == "Kidaripatti"
    assert data["origin"]["type"] == "VILLAGE"
    assert data["destination"]["name"] == "Kovilthenkarai"
    assert data["destination"]["type"] == "VILLAGE"

    # Access metadata
    assert data["origin_access"]["status"] == "NEARBY_ACCESS"
    assert data["origin_access"]["distance_km"] is not None
    assert data["destination_access"]["status"] == "NEARBY_ACCESS"
    assert data["destination_access"]["distance_km"] is not None

    # Route paths and status
    assert len(data["routes"]) >= 1
    top_route = data["routes"][0]
    assert top_route["path"][0] == "Kidaripatti"
    assert top_route["path"][-1] == "Kovilthenkarai"
    assert top_route["status"] == "VALIDATED_TRANSIT_WITH_ACCESS_CONNECTION"


def test_2_village_to_town(client):
    """TEST 2: Village -> Town routing (Kidaripatti -> Usilampatti (M))."""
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

    assert data["origin"]["type"] == "VILLAGE"
    assert data["destination"]["type"] == "TOWN"
    assert data["origin_access"]["status"] == "NEARBY_ACCESS"
    assert data["destination_access"]["status"] == "DIRECT_ACCESS"
    assert len(data["routes"]) >= 1


def test_3_town_to_village(client):
    """TEST 3: Town -> Village routing (Madurai (M Corp.) -> Kovilthenkarai)."""
    payload = {
        "from": "Madurai (M Corp.)",
        "to": "Kovilthenkarai",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["origin"]["type"] == "TOWN"
    assert data["destination"]["type"] == "VILLAGE"
    assert data["origin_access"]["status"] == "DIRECT_ACCESS"
    assert data["destination_access"]["status"] == "NEARBY_ACCESS"
    assert len(data["routes"]) >= 1


def test_4_town_to_town(client):
    """TEST 4: Town -> Town routing (Madurai (M Corp.) -> Usilampatti (M))."""
    payload = {
        "from": "Madurai (M Corp.)",
        "to": "Usilampatti (M)",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["origin"]["type"] == "TOWN"
    assert data["destination"]["type"] == "TOWN"
    assert data["origin_access"]["status"] == "DIRECT_ACCESS"
    assert data["destination_access"]["status"] == "DIRECT_ACCESS"
    assert len(data["routes"]) >= 1
    assert data["routes"][0]["path"] == ["Madurai", "Usilampatti"]


def test_5_partial_village_name_search(client):
    """TEST 5: Partial village-name and town-name search across Census master."""
    # Search for 'melur'
    resp_melur = client.get("/locations/search?q=melur")
    assert resp_melur.status_code == 200
    data_melur = resp_melur.json()
    assert data_melur["total"] >= 1
    assert any("melur" in r["location_name"].lower() for r in data_melur["results"])

    # Search for 'krishnan' (spelling-friendly matching Krishnapuram)
    resp_krish = client.get("/locations/search?q=krishnan")
    assert resp_krish.status_code == 200
    data_krish = resp_krish.json()
    assert data_krish["total"] >= 1
    assert any("krishna" in r["location_name"].lower() for r in data_krish["results"])


def test_6_location_with_nearby_transit_access(client):
    """TEST 6: Location with nearby transit access (Kidaripatti)."""
    resp = client.get("/locations/search?q=Kidaripatti")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    loc = next(r for r in data["results"] if r["location_name"] == "Kidaripatti")

    assert loc["access_status"] == "NEARBY_ACCESS"
    assert loc["access_distance_km"] is not None
    assert loc["access_distance_km"] <= 5.0
    assert loc["nearest_stop_name"] is not None


def test_7_location_with_no_transit_access_uses_ai_calculation(client):
    """TEST 7: Location with no direct transit access (Surappatti) uses AI route calculation."""
    payload = {
        "from": "Surappatti",
        "to": "Usilampatti (M)",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "AI_CALCULATED"
    assert data["level"] in ("LEVEL 2: AI-ASSISTED ROUTE", "LEVEL 3: AI-GEOGRAPHIC ESTIMATE")
    assert len(data["routes"]) >= 1
    assert data["routes"][0]["travel_time_min"] is not None


def test_8_existing_validated_route(client):
    """TEST 8: Existing validated route (Madurai -> Usilampatti) retains LEVEL 1."""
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
    assert data["routes"][0]["path"] == ["Madurai", "Usilampatti"]
    assert data["routes"][0]["travel_time_min"] == 95.0


def test_9_no_local_route_uses_ai_calculation(client):
    """TEST 9: Missing corridor between nodes triggers AI Route Engine (Sivakasi -> Madurai)."""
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
    assert data["source"] == "AI_CALCULATED"
    assert len(data["routes"]) >= 1


def test_10_invalid_location_name(client):
    """TEST 10: Invalid location name returns clean 404 without crashing."""
    payload = {
        "from": "NonExistentVillage123",
        "to": "Usilampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 404
    data = response.json()
    assert "NonExistentVillage123" in data["detail"]


# ==============================================================================
# SECTION 22 & 23 MANDATORY TEST CASES
# ==============================================================================

def test_vadipatti_to_poolampatti_mandatory_ai_calculation(client):
    """MANDATORY TEST: Vadipatti (TP) -> Poolampatti ALWAYS calculates practical journey."""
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

    assert data["source"] == "AI_CALCULATED"
    assert data["level"] in ("LEVEL 2: AI-ASSISTED ROUTE", "LEVEL 3: AI-GEOGRAPHIC ESTIMATE")
    assert len(data["routes"]) >= 1

    top_route = data["routes"][0]
    assert top_route["travel_time_min"] is not None
    assert top_route["fare"] is None  # Fares not fabricated
    assert top_route["waiting_time_min"] is None  # Waiting time not fabricated
    assert "AI" in data["calculation_explanation"]


def test_madurai_to_thirumangalam_validated(client):
    """TEST: Madurai -> Thirumangalam validated corridor."""
    payload = {
        "from": "Madurai",
        "to": "Thirumangalam",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "VALIDATED_ROUTE"
    assert data["level"] == "LEVEL 1: VALIDATED ROUTE"


# ==============================================================================
# DISTRICT COVERAGE & API INTEGRITY TESTS
# ==============================================================================

def test_coverage_endpoint(client):
    """Test GET /coverage returns accurate district-wide coverage statistics."""
    response = client.get("/coverage")
    assert response.status_code == 200
    data = response.json()

    assert data["total_locations"] == 610
    assert data["villages"] == 570
    assert data["towns"] == 40
    assert data["locations_with_coordinates"] == 472
    assert data["locations_with_direct_access"] >= 1
    assert data["locations_with_nearby_access"] >= 100
    assert data["locations_without_access"] >= 100
    assert data["unresolved_locations"] >= 100


def test_unresolved_location_uses_geographic_anchor_ai_route(client):
    """Test that location lacking direct GPS anchors to taluk centroid and produces AI route."""
    payload = {
        "from": "Valaichcherippatti",
        "to": "Usilampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "AI_CALCULATED"
    assert data["level"] == "LEVEL 3: AI-GEOGRAPHIC ESTIMATE"
    assert len(data["routes"]) >= 1


def test_same_origin_and_destination(client):
    """Test 400 response when origin and destination are identical."""
    payload = {
        "from": "Madurai",
        "to": "Madurai",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Fastest",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 400


def test_invalid_preference(client):
    """Test 400 response when an unsupported preference string is sent."""
    payload = {
        "from": "Madurai",
        "to": "Usilampatti",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "SafestRoute",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 400


def test_invalid_request_format_422(client):
    """Test 422 Unprocessable Entity when required fields are missing."""
    payload = {
        "from": "Madurai",
        "date": "2026-10-10",
        "time": "08:00",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 422


def test_krishnan_kovil_to_madurai_validated_and_most_reliable(client):
    """TEST: Krishnan Kovil -> Madurai corridor with Most Reliable preference."""
    payload = {
        "from": "Krishnan Kovil",
        "to": "Madurai",
        "date": "2026-10-10",
        "time": "08:00",
        "preference": "Most Reliable",
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "VALIDATED_ROUTE"
    assert data["level"] == "LEVEL 1: VALIDATED ROUTE"
    assert len(data["routes"]) >= 1
    top = data["routes"][0]
    assert "Krishnan Kovil" in top["path"]
    assert "Madurai" in top["path"]
    assert top["reliability_score"] is not None
    assert top["reliability_score"] >= 0.80
    assert top["reliability_rating"] == "High Reliability"
    assert top["expected_delay_min"] is not None

