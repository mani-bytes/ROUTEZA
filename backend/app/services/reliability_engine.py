import math
import logging
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd

logger = logging.getLogger("madurai_transit.reliability")


class ReliabilityEngine:
    """Machine Learning & Statistical Reliability Engine for Public Transit in Tamil Nadu.
    
    Evaluates and predicts transit route reliability across rural and semi-urban corridors
    using empirical corridor characteristics, departure hour traffic dynamics, vehicle 
    transfer penalties, and statistical buffer indices (Buffer Index BI and Planning Time Index PTI).
    """

    # Functional classification baseline reliability coefficients
    CORRIDOR_BASE_RELIABILITY: Dict[str, float] = {
        "NATIONAL_HIGHWAY": 0.94,       # NH-44, NH-744, NH-38 (high maintenance, dedicated passing)
        "STATE_HIGHWAY": 0.90,          # SH-72, SH-73 (regular mofussil service)
        "MAJOR_DISTRICT_ROAD": 0.85,    # Inter-taluk connector roads
        "RURAL_FEEDER": 0.78,           # Village access road / unpaved links
        "AI_ESTIMATED": 0.74,           # AI-suggested corridor
        "GEOGRAPHIC_ESTIMATE": 0.68,    # Geometric road estimate
    }

    def __init__(self):
        self._prior_weights: np.ndarray = np.array([1.5, 0.08, 3.2, 2.5, 0.4], dtype=np.float64)
        self._linear_weights: np.ndarray = self._prior_weights.copy()
        self._model_mode: str = "PRIOR_CALIBRATED"
        self._training_samples: int = 0
        self._mae_min: Optional[float] = None
        self._last_recalibrated_at: Optional[str] = None
        self._initialize_default_model()

    def _initialize_default_model(self) -> None:
        """Initialize calibrated regression weights for transit delay variance prediction."""
        # Feature weights for [intercept, distance_km, transfers, peak_factor, stop_density]
        self._linear_weights = self._prior_weights.copy()
        self._model_mode = "PRIOR_CALIBRATED"
        self._training_samples = 0
        self._mae_min = None
        self._last_recalibrated_at = None

    def set_calibrated_weights(
        self,
        weights: np.ndarray,
        training_samples: int,
        mae_min: Optional[float],
        recalibrated_at: str,
        model_mode: str = "SELF_LEARNING_RECALIBRATED",
    ) -> None:
        """Update delay variance regression weights from real crowdsourced trip reports."""
        arr = np.asarray(weights, dtype=np.float64)
        if arr.shape != (5,) or not np.all(np.isfinite(arr)):
            logger.warning("Ignoring invalid calibrated weights shape/values.")
            return
        self._linear_weights = arr
        self._training_samples = int(training_samples)
        self._mae_min = round(float(mae_min), 2) if mae_min is not None else None
        self._last_recalibrated_at = recalibrated_at
        self._model_mode = model_mode

    def get_model_status(self) -> Dict[str, Any]:
        """Expose current reliability model calibration state transparently."""
        return {
            "model_mode": self._model_mode,
            "training_samples": self._training_samples,
            "mae_min": self._mae_min,
            "weights": {
                "intercept": round(float(self._linear_weights[0]), 4),
                "distance_km": round(float(self._linear_weights[1]), 4),
                "transfers": round(float(self._linear_weights[2]), 4),
                "peak_factor": round(float(self._linear_weights[3]), 4),
                "stop_density": round(float(self._linear_weights[4]), 4),
            },
            "last_recalibrated_at": self._last_recalibrated_at,
        }

    def calculate_route_reliability(
        self,
        candidate_route: Dict[str, Any],
        departure_time: str = "08:00"
    ) -> Dict[str, Any]:
        """Calculate the comprehensive reliability metric, delay variance, and buffer index for a route.
        
        Args:
            candidate_route: Dictionary containing route path, travel time, transfers, source, etc.
            departure_time: Departure time in "HH:MM" format (defaults to "08:00").
            
        Returns:
            Dictionary with reliability_score (0.0 to 1.0), reliability_rating,
            expected_delay_min, buffer_time_min, buffer_index, and explanation.
        """
        path = candidate_route.get("path") or candidate_route.get("route") or []
        travel_time_min = float(candidate_route.get("travel_time_min") or candidate_route.get("travel_time_minutes") or 45.0)
        transfers = int(candidate_route.get("transfers") or 0)
        distance_km = float(candidate_route.get("in_vehicle_distance_km") or candidate_route.get("distance_km") or (travel_time_min * 0.5))
        source = candidate_route.get("source", "VALIDATED_ROUTE")
        val_status = candidate_route.get("validation_status", "")

        # 1. Determine Corridor Classification Factor (Q_corridor)
        if "VERIFIED_TRANSIT_GRAPH" in val_status or source == "VALIDATED_ROUTE":
            # Check if corridor follows major National/State Highways (e.g. NH-744, NH-44, NH-38)
            path_str = " ".join(path).lower()
            if any(hub in path_str for hub in ["madurai", "thirumangalam", "rajapalayam", "krishnan kovil", "dindigul", "melur", "theni"]):
                corridor_factor = self.CORRIDOR_BASE_RELIABILITY["NATIONAL_HIGHWAY"]
                road_type = "National/State Highway Corridor"
            else:
                corridor_factor = self.CORRIDOR_BASE_RELIABILITY["STATE_HIGHWAY"]
                road_type = "State Transit Highway"
        elif "AI_SUGGESTED" in val_status or source == "AI_CALCULATED":
            corridor_factor = self.CORRIDOR_BASE_RELIABILITY["AI_ESTIMATED"]
            road_type = "AI-Assisted Corridor"
        else:
            corridor_factor = self.CORRIDOR_BASE_RELIABILITY["GEOGRAPHIC_ESTIMATE"]
            road_type = "Geographic Road Corridor"

        # 2. Vehicle Transfer Volatility Penalty (P_transfer)
        # In rural Tamil Nadu transit, each bus change incurs transfer dwell uncertainty
        transfer_penalty = math.exp(-0.16 * transfers)

        # 3. Temporal Congestion & Peak Surge Factor (C_time)
        is_peak = self._is_peak_hour(departure_time)
        time_factor = 0.94 if is_peak else 1.00

        # 4. Feeder Walking & Access Stability (A_feeder)
        access_dist = float(candidate_route.get("access_distance_km") or 0.5)
        if access_dist <= 1.0:
            access_factor = 1.0
        elif access_dist <= 3.0:
            access_factor = 0.96
        else:
            access_factor = 0.90

        # 5. Composite Reliability Score (0.0 to 1.0)
        raw_score = corridor_factor * transfer_penalty * time_factor * access_factor

        # Blend analytical prior with empirical crowdsourced on-time rate when available
        community_count = int(candidate_route.get("feedback_count") or 0)
        community_on_time = candidate_route.get("on_time_rate")
        if community_count > 0 and community_on_time is not None:
            # Smooth Bayesian-style confidence blend (caps at 65% empirical weight)
            emp_weight = min(0.65, community_count / (community_count + 4.0))
            raw_score = (1.0 - emp_weight) * raw_score + emp_weight * float(community_on_time)

        reliability_score = round(float(np.clip(raw_score, 0.20, 0.98)), 3)

        # 6. Statistical Delay & Buffer Index Calculation
        # Predict standard deviation of travel duration (minutes)
        stop_count = max(2, len(path))
        stop_density = stop_count / max(1.0, distance_km / 10.0)
        peak_numeric = 1.0 if is_peak else 0.0

        feat_vector = np.array([1.0, distance_km, transfers, peak_numeric, stop_density], dtype=np.float64)
        predicted_delay_std = float(np.dot(self._linear_weights, feat_vector))
        predicted_delay_std = max(2.0, round(predicted_delay_std, 1))

        # Expected average delay
        expected_delay_min = round(predicted_delay_std * 0.75, 1)

        # 95th Percentile Buffer Time (1.645 * sigma for normal distribution upper bound)
        buffer_time_min = round(1.645 * predicted_delay_std, 1)

        # Buffer Index (BI) = (T95 - T50) / T50
        buffer_index = round(buffer_time_min / max(travel_time_min, 15.0), 3)

        # Planning Time Index (PTI) = (T_nominal + buffer_time) / T_nominal
        planning_time_index = round((travel_time_min + buffer_time_min) / max(travel_time_min, 15.0), 2)

        # 7. Qualitative Rating & Recommendations
        if reliability_score >= 0.86:
            rating = "High Reliability"
            status_code = "HIGH"
            explanation = (
                f"Direct or low-transfer {road_type} with consistent historical headways. "
                f"Minimal connection risk; standard travel time applies."
            )
        elif reliability_score >= 0.72:
            rating = "Moderate Reliability"
            status_code = "MODERATE"
            explanation = (
                f"{road_type} with moderate headway variability. "
                f"Recommended buffer: +{int(buffer_time_min)} min for critical connections."
            )
        else:
            rating = "Fair Reliability"
            status_code = "FAIR"
            explanation = (
                f"Multi-stage or rural feeder route with higher arrival variance. "
                f"Recommended buffer: +{int(buffer_time_min)} min to prevent missed connections."
            )

        return {
            "reliability_score": reliability_score,
            "reliability_rating": rating,
            "reliability_status": status_code,
            "expected_delay_min": expected_delay_min,
            "buffer_time_min": buffer_time_min,
            "buffer_index": buffer_index,
            "planning_time_index": planning_time_index,
            "is_peak_hour": is_peak,
            "reliability_model_mode": self._model_mode,
            "reliability_explanation": explanation,
        }

    @staticmethod
    def _is_peak_hour(time_str: str) -> bool:
        """Determine if departure time falls during regional morning/evening commuter rush."""
        try:
            parts = time_str.strip().split(":")
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 else 0
            decimal_time = hour + (minute / 60.0)
            # Morning rush (07:30 to 10:00) or Evening rush (16:30 to 19:30)
            return (7.5 <= decimal_time <= 10.0) or (16.5 <= decimal_time <= 19.5)
        except Exception:
            return False

    def enrich_candidate_with_reliability(
        self,
        candidate_route: Dict[str, Any],
        departure_time: str = "08:00"
    ) -> Dict[str, Any]:
        """Attach reliability metrics directly into candidate route dictionary."""
        rel_metrics = self.calculate_route_reliability(candidate_route, departure_time)
        candidate_route["reliability_score"] = rel_metrics["reliability_score"]
        candidate_route["reliability_rating"] = rel_metrics["reliability_rating"]
        candidate_route["expected_delay_min"] = rel_metrics["expected_delay_min"]
        candidate_route["buffer_time_min"] = rel_metrics["buffer_time_min"]
        candidate_route["buffer_index"] = rel_metrics["buffer_index"]
        candidate_route["planning_time_index"] = rel_metrics["planning_time_index"]
        candidate_route["reliability_model_mode"] = rel_metrics["reliability_model_mode"]
        candidate_route["reliability_explanation"] = rel_metrics["reliability_explanation"]
        return candidate_route


# Global singleton
reliability_engine = ReliabilityEngine()

