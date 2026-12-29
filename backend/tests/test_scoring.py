import pytest
import pandas as pd
import numpy as np

from app.utils.normalization import inverse_minmax
from app.services.route_scorer import RouteScorer, PREFERENCE_WEIGHTS, SUPPORTED_PREFERENCES
from app.services.route_generator import RouteGenerator
from app.services.data_loader import data_loader


@pytest.fixture(scope="module", autouse=True)
def ensure_data_loaded():
    if not data_loader.is_loaded:
        data_loader.load()


def test_missing_fare_handling_fallback():
    """Test that selecting 'Cheapest' when fare is unavailable returns fallback scoring mode."""
    candidates = [
        {
            "route_id": "CAND-01",
            "path": ["Madurai", "Usilampatti"],
            "transit_route_ids": ["TNSTC-USI-01"],
            "travel_time_min": 95.0,
            "fare": None,
            "waiting_time_min": None,
            "transfers": 0,
            "walking_distance_km": None,
        }
    ]
    ranked, scoring_mode = RouteScorer.score_routes(candidates, preference="Cheapest")
    assert scoring_mode == "Cheapest (fallback: fare unavailable)"
    assert ranked[0]["score"] == 1.0
    assert ranked[0]["rank"] == 1
    assert ranked[0]["fare"] is None


def test_missing_waiting_time_handling_fallback():
    """Test that selecting 'Least Waiting' when waiting time is unavailable returns fallback scoring mode."""
    candidates = [
        {
            "route_id": "CAND-01",
            "path": ["Madurai", "Usilampatti"],
            "transit_route_ids": ["TNSTC-USI-01"],
            "travel_time_min": 95.0,
            "fare": None,
            "waiting_time_min": None,
            "transfers": 0,
            "walking_distance_km": None,
        }
    ]
    ranked, scoring_mode = RouteScorer.score_routes(candidates, preference="Least Waiting")
    assert scoring_mode == "Least Waiting (fallback: waiting time unavailable)"
    assert ranked[0]["score"] == 1.0
    assert ranked[0]["rank"] == 1
    assert ranked[0]["waiting_time_min"] is None


def test_preference_scoring_multiple_candidates():
    """Test multi-candidate preference scoring and ranking logic."""
    mock_candidates = [
        {
            "route_id": "CAND-01",
            "path": ["A", "B"],
            "transit_route_ids": ["R1"],
            "travel_time_min": 50.0,
            "fare": None,
            "waiting_time_min": None,
            "transfers": 0,
            "walking_distance_km": None,
        },
        {
            "route_id": "CAND-02",
            "path": ["A", "C", "B"],
            "transit_route_ids": ["R2", "R3"],
            "travel_time_min": 120.0,
            "fare": None,
            "waiting_time_min": None,
            "transfers": 1,
            "walking_distance_km": None,
        },
    ]

    # Under Fastest: CAND-01 has shorter time (50 vs 120) and fewer transfers (0 vs 1)
    ranked_fastest, mode_fastest = RouteScorer.score_routes(mock_candidates, preference="Fastest")
    assert mode_fastest == "Fastest"
    assert ranked_fastest[0]["route_id"] == "CAND-01"
    assert ranked_fastest[0]["rank"] == 1
    assert ranked_fastest[0]["score"] == 1.0
    assert ranked_fastest[1]["route_id"] == "CAND-02"
    assert ranked_fastest[1]["rank"] == 2
    assert ranked_fastest[1]["score"] == 0.0

    # Under Fewest Transfers: CAND-01 has 0 transfers, CAND-02 has 1
    ranked_transfers, mode_transfers = RouteScorer.score_routes(mock_candidates, preference="Fewest Transfers")
    assert mode_transfers == "Fewest Transfers"
    assert ranked_transfers[0]["route_id"] == "CAND-01"
    assert ranked_transfers[0]["rank"] == 1


def test_candidate_route_generation_deduplication():
    """Test candidate route generation with network traversal, limits, and deduplication."""
    generator = RouteGenerator(loader=data_loader)
    
    # Batlagundu -> Kodaikanal has multiple paths in the network
    result = generator.generate_candidate_routes(
        from_location="Batlagundu",
        to_location="Kodaikanal",
        max_hops=8,
        max_candidates=10
    )
    candidates = result["candidates"] if isinstance(result, dict) else result
    
    assert len(candidates) > 1
    assert len(candidates) <= 10

    # Ensure no duplicates: check unique (path, route_ids)
    comb_keys = set()
    for c in candidates:
        key = (tuple(c["path"]), tuple(c["transit_route_ids"]))
        assert key not in comb_keys, f"Duplicate candidate route detected: {key}"
        comb_keys.add(key)
        
        # Verify no cycles in the path
        assert len(c["path"]) == len(set(c["path"])), f"Cyclic path detected: {c['path']}"


def test_normalization_equal_values():
    """Test that inverse_minmax handles equal values cleanly without division by zero."""
    series = pd.Series([95.0, 95.0, 95.0])
    result = inverse_minmax(series)
    assert len(result) == 3
    assert (result == 1.0).all()

    # Empty / NaN series test
    nan_series = pd.Series([None, np.nan, "text"])
    nan_result = inverse_minmax(nan_series)
    assert nan_result.isna().all()


def test_reliability_criterion_and_most_reliable_preference():
    """Verify that reliability is incorporated into scoring weights and Most Reliable preference functions."""
    assert "Most Reliable" in SUPPORTED_PREFERENCES
    assert "reliability_score" in PREFERENCE_WEIGHTS["Most Reliable"]
    assert PREFERENCE_WEIGHTS["Most Reliable"]["reliability_score"] >= 0.50

    candidates = [
        {
            "route_id": "CAND-01",
            "path": ["Krishnan Kovil", "Madurai"],
            "transit_route_ids": ["TNSTC-NH744-01"],
            "travel_time_min": 75.0,
            "transfers": 0,
            "walking_distance_km": 0.0,
            "reliability_score": 0.92,
            "reliability_rating": "High Reliability",
            "expected_delay_min": 4.5,
            "buffer_time_min": 8.0,
            "buffer_index": 0.107,
            "planning_time_index": 1.11,
        },
        {
            "route_id": "CAND-02",
            "path": ["Krishnan Kovil", "T.Kallupatti", "Thirumangalam", "Madurai"],
            "transit_route_ids": ["TNSTC-NH744-04", "TNSTC-NH744-03", "TNSTC-NH44-01"],
            "travel_time_min": 83.0,
            "transfers": 2,
            "walking_distance_km": 0.0,
            "reliability_score": 0.64,
            "reliability_rating": "Fair Reliability",
            "expected_delay_min": 14.0,
            "buffer_time_min": 24.0,
            "buffer_index": 0.289,
            "planning_time_index": 1.29,
        },
    ]

    ranked, mode = RouteScorer.score_routes(candidates, preference="Most Reliable")
    assert mode == "Most Reliable"
    assert ranked[0]["route_id"] == "CAND-01"
    assert ranked[0]["rank"] == 1
    assert ranked[0]["reliability_score"] == 0.92
    assert ranked[0]["reliability_rating"] == "High Reliability"
