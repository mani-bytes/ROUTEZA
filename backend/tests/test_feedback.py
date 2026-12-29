from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.services.feedback_service import FeedbackService, make_corridor_key
from app.services.reliability_engine import ReliabilityEngine
from app.services.route_scorer import route_scorer

client = TestClient(app)


def test_corridor_key_normalization():
    assert make_corridor_key("Vadipatti (TP)", "Poolampatti") == "vadipatti__poolampatti"
    assert make_corridor_key("Madurai (M Corp.)", "Usilampatti (M)") == "madurai__usilampatti"


def test_feedback_starts_empty_and_uses_prior_model(tmp_path: Path):
    engine = ReliabilityEngine()
    svc = FeedbackService(storage_path=tmp_path / "fb.json", engine=engine)

    stats = svc.get_summary_stats("Madurai", "Usilampatti")
    assert stats["total_reports"] == 0
    assert stats["corridor_stats"]["community_verified"] is False
    assert stats["calibration_status"]["model_mode"] == "PRIOR_CALIBRATED"
    assert stats["calibration_status"]["training_samples"] == 0


def test_feedback_enriches_metrics_and_triggers_self_learning(tmp_path: Path):
    engine = ReliabilityEngine()
    svc = FeedbackService(storage_path=tmp_path / "fb.json", engine=engine)

    # Submit 3 realistic reports on the same corridor to unlock Ridge recalibration
    reports = [
        {"origin": "Madurai", "destination": "Usilampatti", "fare_paid_inr": 30, "waiting_time_min": 8, "actual_travel_time_min": 55, "expected_travel_time_min": 50, "transfers": 0, "distance_km": 38, "status": "on_time"},
        {"origin": "Madurai", "destination": "Usilampatti", "fare_paid_inr": 35, "waiting_time_min": 12, "actual_travel_time_min": 68, "expected_travel_time_min": 50, "transfers": 0, "distance_km": 38, "status": "delayed"},
        {"origin": "Madurai", "destination": "Usilampatti", "fare_paid_inr": 32, "waiting_time_min": 10, "actual_travel_time_min": 52, "expected_travel_time_min": 50, "transfers": 0, "distance_km": 38, "status": "on_time"},
    ]
    for r in reports:
        res = svc.submit_report(r)
        assert res["success"] is True

    corridor = svc.get_corridor_stats("Madurai", "Usilampatti")
    assert corridor["report_count"] == 3
    assert corridor["community_verified"] is True
    assert corridor["median_fare_inr"] == 32.0
    assert corridor["avg_waiting_time_min"] == 10.0
    assert corridor["on_time_rate"] == round(2 / 3, 3)

    cal = engine.get_model_status()
    assert cal["model_mode"] == "SELF_LEARNING_RECALIBRATED"
    assert cal["training_samples"] == 3
    assert cal["mae_min"] is not None

    # Enrich candidate route missing fare and waiting time
    candidates = [{
        "route_id": "CAND-01",
        "path": ["Madurai", "Usilampatti"],
        "travel_time_min": 50.0,
        "fare": None,
        "waiting_time_min": None,
        "transfers": 0,
        "in_vehicle_distance_km": 38.0,
        "metrics_status": {},
    }]
    enriched = svc.enrich_candidates_with_feedback(candidates, "Madurai", "Usilampatti")
    assert enriched[0]["fare"] == 32.0
    assert enriched[0]["fare_source"] == "COMMUNITY_VERIFIED"
    assert enriched[0]["waiting_time_min"] == 10.0
    assert enriched[0]["waiting_time_source"] == "COMMUNITY_VERIFIED"
    assert enriched[0]["feedback_count"] == 3
    assert enriched[0]["reliability_model_mode"] == "SELF_LEARNING_RECALIBRATED"

    # Enrich via isolated calibrated engine and verify Cheapest scoring unlocks without fallback
    engine.enrich_candidate_with_reliability(enriched[0], departure_time="08:00")
    ranked, mode = route_scorer.score_routes(enriched, preference="Cheapest", departure_time="08:00")
    assert mode == "Cheapest"
    assert ranked[0]["reliability_model_mode"] == "SELF_LEARNING_RECALIBRATED"


def test_feedback_api_endpoints_and_validation(tmp_path: Path, monkeypatch):
    # Isolate global feedback_service storage for this API test
    import app.api.routes as routes_mod
    test_engine = ReliabilityEngine()
    test_svc = FeedbackService(storage_path=tmp_path / "api_fb.json", engine=test_engine)
    monkeypatch.setattr(routes_mod, "feedback_service", test_svc)

    # Initial stats
    r_stats = client.get("/feedback/stats?from=Madurai&to=Usilampatti")
    assert r_stats.status_code == 200
    assert r_stats.json()["total_reports"] == 0

    # Validation rejects negative fare
    r_bad = client.post("/feedback/trip", json={"origin": "Madurai", "destination": "Usilampatti", "fare_paid_inr": -10})
    assert r_bad.status_code == 422

    # Valid submission
    r_ok = client.post("/feedback/trip", json={
        "origin": "Madurai",
        "destination": "Usilampatti",
        "fare_paid_inr": 35,
        "waiting_time_min": 9,
        "actual_travel_time_min": 54,
        "expected_travel_time_min": 50,
        "transfers": 0,
        "distance_km": 38,
        "status": "on_time",
    })
    assert r_ok.status_code == 201
    body = r_ok.json()
    assert body["success"] is True
    assert body["corridor_stats"]["report_count"] == 1
    assert body["corridor_stats"]["median_fare_inr"] == 35.0

    # Recalibrate endpoint works
    r_cal = client.post("/feedback/recalibrate")
    assert r_cal.status_code == 200
    assert "model_mode" in r_cal.json()
