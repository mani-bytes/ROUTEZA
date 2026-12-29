from fastapi.testclient import TestClient

from app.main import app
from app.services.chatbot_service import chatbot_service

client = TestClient(app)


def test_chat_extracts_preference_time_and_route():
    assert chatbot_service._extract_preference("Best reliable bus from Madurai to Usilampatti") == "Most Reliable"
    assert chatbot_service._extract_preference("direct bus with fewest transfers") == "Fewest Transfers"
    assert chatbot_service._extract_time("leaving at 8 AM") == "08:00"
    assert chatbot_service._extract_time("depart 6:30 pm") == "18:30"
    assert chatbot_service._extract_time("bus route 77B to Madurai") is None


def test_chat_route_lookup_offline_fallback(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    res = chatbot_service.chat("Best reliable route from Krishnan Kovil to Madurai at 8 AM")
    assert res["success"] is True
    assert res["source"] == "DETERMINISTIC_FALLBACK"
    assert res["suggested_route"] is not None
    assert "Krishnan Kovil" in res["suggested_route"]["from"]
    assert "Madurai" in res["suggested_route"]["to"]
    assert res["suggested_route"]["preference"] == "Most Reliable"
    assert res["suggested_route"]["time"] == "08:00"


def test_chat_tamil_glossary_offline_fallback(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    res = chatbot_service.chat("What does வழியாக mean?")
    assert res["success"] is True
    assert res["source"] == "DETERMINISTIC_FALLBACK"
    assert "Via" in res["reply"]


def test_chat_api_validation_and_response(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    r_bad = client.post("/chat", json={"message": ""})
    assert r_bad.status_code == 422

    r_ok = client.post("/chat", json={
        "message": "How many community reports are logged?",
        "history": [],
        "language": "en",
    })
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["success"] is True
    assert "reply" in body and len(body["reply"]) > 10
    assert len(body["quick_actions"]) >= 1
