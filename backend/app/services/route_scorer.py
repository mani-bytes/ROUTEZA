from typing import List, Dict, Any, Tuple
import pandas as pd
import numpy as np
from fastapi import HTTPException, status

from app.utils.normalization import inverse_minmax, direct_minmax
from app.services.reliability_engine import reliability_engine


PREFERENCE_WEIGHTS: Dict[str, Dict[str, float]] = {
    "Fastest": {
        "travel_time_min": 0.60,
        "transfers": 0.10,
        "walking_distance_km": 0.15,
        "reliability_score": 0.15,
    },
    "Most Reliable": {
        "reliability_score": 0.60,
        "travel_time_min": 0.15,
        "transfers": 0.15,
        "walking_distance_km": 0.10,
    },
    "Cheapest": {
        "fare": 0.60,
        "travel_time_min": 0.10,
        "transfers": 0.05,
        "walking_distance_km": 0.10,
        "reliability_score": 0.15,
    },
    "Least Waiting": {
        "waiting_time_min": 0.60,
        "travel_time_min": 0.10,
        "transfers": 0.10,
        "walking_distance_km": 0.10,
        "reliability_score": 0.10,
    },
    "Fewest Transfers": {
        "transfers": 0.60,
        "travel_time_min": 0.15,
        "walking_distance_km": 0.10,
        "reliability_score": 0.15,
    },
    "Balanced": {
        "travel_time_min": 0.28,
        "fare": 0.18,
        "waiting_time_min": 0.14,
        "transfers": 0.12,
        "walking_distance_km": 0.10,
        "reliability_score": 0.18,
    },
}

SUPPORTED_PREFERENCES: List[str] = list(PREFERENCE_WEIGHTS.keys())

# Criteria where higher value is better
HIGHER_IS_BETTER_CRITERIA = {"reliability_score", "reliability"}


class RouteScorer:
    """Service to score and rank candidate routes based on multi-criteria preference weighting
    incorporating travel time, transfers, fares, waiting times, walking distance, and route reliability.
    """

    @staticmethod
    def get_supported_preferences() -> List[str]:
        """Return list of supported user routing preferences."""
        return list(SUPPORTED_PREFERENCES)

    @classmethod
    def score_routes(
        cls,
        candidate_routes: List[Dict[str, Any]],
        preference: str = "Fastest",
        departure_time: str = "08:00"
    ) -> Tuple[List[Dict[str, Any]], str]:
        """Score and rank candidate routes against user preference.
        
        Args:
            candidate_routes: List of candidate route dictionaries.
            preference: User's routing preference.
            departure_time: Travel departure time string (HH:MM).
            
        Returns:
            Tuple of (ranked_routes_list, scoring_mode_string).
            
        Raises:
            HTTPException: 400 for invalid preference.
        """
        # 1. Validate preference
        if preference not in PREFERENCE_WEIGHTS:
            supported = ", ".join(SUPPORTED_PREFERENCES)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid preference '{preference}'. Supported preferences: {supported}"
            )

        if not candidate_routes:
            return [], preference

        # 2. Ensure each candidate has reliability computed
        for cand in candidate_routes:
            if "reliability_score" not in cand or cand["reliability_score"] is None:
                reliability_engine.enrich_candidate_with_reliability(cand, departure_time=departure_time)

        df = pd.DataFrame(candidate_routes)

        # 3. Determine available criteria across candidate routes
        base_weights = PREFERENCE_WEIGHTS[preference]
        available_weights = {
            c: w
            for c, w in base_weights.items()
            if c in df.columns and pd.to_numeric(df[c], errors="coerce").notna().any()
        }

        # 4. Determine scoring mode (detect fallback when dominant criterion is missing)
        scoring_mode = cls._resolve_scoring_mode(preference, available_weights)

        # 5. Renormalize weights
        total_weight = sum(available_weights.values())
        if total_weight > 0:
            renormalized_weights = {c: w / total_weight for c, w in available_weights.items()}
        else:
            renormalized_weights = {}

        # 6. Compute composite score
        scores = pd.Series(0.0, index=df.index)
        for criterion, norm_weight in renormalized_weights.items():
            if criterion in HIGHER_IS_BETTER_CRITERIA:
                norm_scores = direct_minmax(df[criterion]).fillna(0.0)
            else:
                norm_scores = inverse_minmax(df[criterion]).fillna(0.0)
            scores += norm_weight * norm_scores

        df["score"] = scores.round(4)

        # 7. Rank and sort routes
        # Primary: score descending.
        # Secondary tie-breakers:
        # If Most Reliable: reliability_score DESC, then travel_time_min ASC.
        # Otherwise: travel_time_min ASC, then transfers ASC.
        sort_columns = ["score"]
        ascending_flags = [False]

        if preference == "Most Reliable" and "reliability_score" in df.columns:
            sort_columns.append("reliability_score")
            ascending_flags.append(False)

        if "travel_time_min" in df.columns:
            sort_columns.append("travel_time_min")
            ascending_flags.append(True)

        if "transfers" in df.columns:
            sort_columns.append("transfers")
            ascending_flags.append(True)

        df = df.sort_values(by=sort_columns, ascending=ascending_flags, na_position="last").reset_index(drop=True)
        df["rank"] = df.index + 1

        ranked_routes = df.to_dict(orient="records")

        # Clean NaN/null values for clean JSON serialization
        for r in ranked_routes:
            for k in ["travel_time_min", "fare", "waiting_time_min", "walking_distance_km", "in_vehicle_distance_km"]:
                if k in r and (r[k] is None or pd.isna(r[k])):
                    r[k] = None

        return ranked_routes, scoring_mode

    @staticmethod
    def _resolve_scoring_mode(preference: str, available_weights: Dict[str, float]) -> str:
        """Resolve scoring mode text, annotating fallback when required criteria are unavailable."""
        if preference == "Cheapest" and "fare" not in available_weights:
            return "Cheapest (fallback: fare unavailable)"
        if preference == "Least Waiting" and "waiting_time_min" not in available_weights:
            return "Least Waiting (fallback: waiting time unavailable)"
        if preference == "Fastest" and "travel_time_min" not in available_weights:
            return "Fastest (fallback: travel time unavailable)"
        if preference == "Fewest Transfers" and "transfers" not in available_weights:
            return "Fewest Transfers (fallback: transfers unavailable)"
        if preference == "Most Reliable" and "reliability_score" not in available_weights:
            return "Most Reliable (fallback: reliability unavailable)"
        return preference


# Global instance
route_scorer = RouteScorer()
