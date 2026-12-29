import pytest
from app.api.routes import get_root, get_health, get_preferences, get_locations
from app.services.data_loader import data_loader

def run_sync(coro):
    """Run an async coroutine synchronously without event loop socket blocking."""
    try:
        coro.send(None)
    except StopIteration as e:
        return e.value

class MockResponse:
    def __init__(self, status_code: int, data: dict):
        self.status_code = status_code
        self._data = data

    def json(self):
        return self._data

class DirectTestClient:
    def get(self, path: str):
        if path == "/":
            res = run_sync(get_root())
            return MockResponse(200, res.model_dump())
        elif path == "/health":
            res = run_sync(get_health())
            return MockResponse(200, res.model_dump())
        elif path == "/preferences":
            res = run_sync(get_preferences())
            return MockResponse(200, res.model_dump())
        elif path == "/locations":
            res = run_sync(get_locations())
            return MockResponse(200, res.model_dump())
        raise NotImplementedError(f"Route not mocked: {path}")

@pytest.fixture(scope="module")
def client():
    data_loader.load()
    return DirectTestClient()


def test_root_endpoint(client):
    """Test GET / returns API identity and version."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data
    assert "Madurai" in data["message"]


def test_health_endpoint(client):
    """Test GET /health returns ok status and service identifier."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "Madurai Transit Route Recommendation API"


def test_preferences_endpoint(client):
    """Test GET /preferences lists all supported routing modes."""
    response = client.get("/preferences")
    assert response.status_code == 200
    data = response.json()
    assert "preferences" in data
    expected_prefs = ["Fastest", "Most Reliable", "Cheapest", "Least Waiting", "Fewest Transfers", "Balanced"]
    assert data["preferences"] == expected_prefs


def test_locations_endpoint(client):
    """Test GET /locations returns available transit stops and count."""
    response = client.get("/locations")
    assert response.status_code == 200
    data = response.json()
    assert "total_locations" in data
    assert "locations" in data
    assert data["total_locations"] == 610
    assert len(data["locations"]) == 610
    assert any("Madurai" in loc for loc in data["locations"])
    assert any("Usilampatti" in loc for loc in data["locations"])
    assert any("Thirumangalam" in loc for loc in data["locations"])
