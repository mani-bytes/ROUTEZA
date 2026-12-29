import json
import logging
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from app.config import settings
from app.services.reliability_engine import reliability_engine, ReliabilityEngine

logger = logging.getLogger("madurai_transit.feedback")

# Minimum real rider reports before switching from prior weights to self-learning Ridge weights
MIN_REPORTS_FOR_CALIBRATION = 3
# L2 shrinkage strength toward prior baseline weights
RIDGE_LAMBDA = 3.0


def normalize_location_token(name: str) -> str:
    """Normalize a Census location or hub name into a stable lookup token."""
    cleaned = re.sub(r"\([^)]*\)", "", str(name or "").strip().lower())
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned).strip()
    return cleaned


def make_corridor_key(origin: str, destination: str) -> str:
    """Build directional corridor key for origin -> destination aggregation."""
    return f"{normalize_location_token(origin)}__{normalize_location_token(destination)}"


class FeedbackService:
    """Crowdsourced trip feedback store & self-learning reliability calibrator.

    Persists genuine rider-submitted trip observations (actual fare paid, waiting time,
    actual travel duration, arrival punctuality, crowding level) to local JSON storage
    under backend/.cache/trip_feedback.json (starting empty with zero fabricated records).

    When real observations accumulate (>= 3 reports), recalibrates the ReliabilityEngine
    delay-variance regression weights using Ridge regression with shrinkage toward the
    analytical prior weights:
        theta* = (X^T X + lambda * I)^-1 (X^T y + lambda * theta_0)
    """

    def __init__(
        self,
        storage_path: Optional[Path] = None,
        engine: Optional[ReliabilityEngine] = None,
    ):
        self._storage_path = Path(storage_path) if storage_path else (settings.CACHE_DIR / "trip_feedback.json")
        self._engine = engine if engine is not None else reliability_engine
        self._lock = threading.Lock()
        self._reports: List[Dict[str, Any]] = []
        self._load_reports()
        self.recalibrate_reliability_model()

    def _load_reports(self) -> None:
        """Load persisted feedback reports from disk (empty list if none exist)."""
        try:
            if self._storage_path.is_file():
                raw = json.loads(self._storage_path.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    self._reports = raw
                    logger.info(f"Loaded {len(self._reports)} crowdsourced trip feedback reports.")
                    return
        except Exception as exc:
            logger.warning(f"Failed to read feedback store {self._storage_path}: {exc}")
        self._reports = []

    def _save_reports(self) -> None:
        """Persist feedback reports safely to disk."""
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self._storage_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(self._reports, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp_path.replace(self._storage_path)

    def submit_report(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Record a rider's actual trip report and trigger reliability recalibration."""
        origin = str(payload.get("origin", "")).strip()
        destination = str(payload.get("destination", "")).strip()
        corridor_key = make_corridor_key(origin, destination)

        actual_time = payload.get("actual_travel_time_min")
        expected_time = payload.get("expected_travel_time_min")
        delay_min: Optional[float] = None
        if actual_time is not None and expected_time is not None:
            delay_min = round(float(actual_time) - float(expected_time), 1)

        # Infer status if not explicitly passed
        status_val = str(payload.get("status") or "").strip().lower()
        if status_val not in {"on_time", "delayed", "very_delayed"}:
            if delay_min is None:
                status_val = "on_time"
            elif delay_min <= 5.0:
                status_val = "on_time"
            elif delay_min <= 15.0:
                status_val = "delayed"
            else:
                status_val = "very_delayed"

        report = {
            "report_id": f"FB-{uuid.uuid4().hex[:8].upper()}",
            "corridor_key": corridor_key,
            "origin": origin,
            "destination": destination,
            "fare_paid_inr": round(float(payload["fare_paid_inr"]), 1) if payload.get("fare_paid_inr") is not None else None,
            "waiting_time_min": round(float(payload["waiting_time_min"]), 1) if payload.get("waiting_time_min") is not None else None,
            "actual_travel_time_min": round(float(actual_time), 1) if actual_time is not None else None,
            "expected_travel_time_min": round(float(expected_time), 1) if expected_time is not None else None,
            "delay_min": delay_min,
            "transfers": int(payload.get("transfers") or 0),
            "distance_km": round(float(payload["distance_km"]), 2) if payload.get("distance_km") is not None else None,
            "stop_count": int(payload.get("stop_count") or 2),
            "departure_time": str(payload.get("departure_time") or "08:00"),
            "status": status_val,
            "crowding": str(payload.get("crowding") or "medium").lower(),
            "notes": (str(payload.get("notes") or "").strip()[:240] or None),
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        }

        with self._lock:
            self._reports.append(report)
            self._save_reports()
            calibration = self.recalibrate_reliability_model()
            corridor_stats = self._compute_corridor_stats_unlocked(origin, destination)

        return {
            "success": True,
            "report_id": report["report_id"],
            "corridor_key": corridor_key,
            "corridor_stats": corridor_stats,
            "calibration_status": calibration,
            "message": (
                f"Thank you! Report saved for {origin} -> {destination}. "
                f"Corridor now has {corridor_stats['report_count']} community report(s)."
            ),
        }

    def get_corridor_stats(self, origin: str, destination: str) -> Dict[str, Any]:
        """Return empirical community stats for a specific corridor."""
        with self._lock:
            return self._compute_corridor_stats_unlocked(origin, destination)

    def _compute_corridor_stats_unlocked(self, origin: str, destination: str) -> Dict[str, Any]:
        key = make_corridor_key(origin, destination)
        matching = [r for r in self._reports if r.get("corridor_key") == key]
        n = len(matching)
        if n == 0:
            return {
                "corridor_key": key,
                "origin": origin,
                "destination": destination,
                "report_count": 0,
                "community_verified": False,
                "median_fare_inr": None,
                "avg_waiting_time_min": None,
                "avg_actual_travel_time_min": None,
                "mean_delay_min": None,
                "delay_std_min": None,
                "on_time_rate": None,
                "last_reported_at": None,
            }

        fares = [r["fare_paid_inr"] for r in matching if r.get("fare_paid_inr") is not None]
        waits = [r["waiting_time_min"] for r in matching if r.get("waiting_time_min") is not None]
        actuals = [r["actual_travel_time_min"] for r in matching if r.get("actual_travel_time_min") is not None]
        delays = [r["delay_min"] for r in matching if r.get("delay_min") is not None]

        on_time_count = sum(
            1 for r in matching
            if r.get("status") == "on_time" or (r.get("delay_min") is not None and r["delay_min"] <= 5.0)
        )

        return {
            "corridor_key": key,
            "origin": origin,
            "destination": destination,
            "report_count": n,
            "community_verified": True,
            "median_fare_inr": round(float(np.median(fares)), 1) if fares else None,
            "avg_waiting_time_min": round(float(np.mean(waits)), 1) if waits else None,
            "avg_actual_travel_time_min": round(float(np.mean(actuals)), 1) if actuals else None,
            "mean_delay_min": round(float(np.mean(delays)), 1) if delays else None,
            "delay_std_min": round(float(np.std(delays)), 1) if len(delays) >= 2 else None,
            "on_time_rate": round(float(on_time_count / n), 3),
            "last_reported_at": matching[-1].get("submitted_at"),
        }

    def get_summary_stats(
        self,
        origin: Optional[str] = None,
        destination: Optional[str] = None,
        recent_limit: int = 10,
    ) -> Dict[str, Any]:
        """Return global feedback statistics, optional corridor slice, and ML calibration state."""
        with self._lock:
            corridors = sorted({r.get("corridor_key", "") for r in self._reports if r.get("corridor_key")})
            corridor_stats = (
                self._compute_corridor_stats_unlocked(origin, destination)
                if origin and destination
                else None
            )
            recent = list(reversed(self._reports[-max(1, min(recent_limit, 50)):]))
            return {
                "total_reports": len(self._reports),
                "corridors_covered": len(corridors),
                "corridor_stats": corridor_stats,
                "calibration_status": self._engine.get_model_status(),
                "recent_reports": recent,
            }

    def recalibrate_reliability_model(self) -> Dict[str, Any]:
        """Refit ReliabilityEngine delay-variance weights using Ridge regression with prior shrinkage."""
        valid_rows = [
            r for r in self._reports
            if r.get("delay_min") is not None
        ]

        if len(valid_rows) < MIN_REPORTS_FOR_CALIBRATION:
            self._engine._initialize_default_model()
            return self._engine.get_model_status()

        X_rows: List[List[float]] = []
        y_vals: List[float] = []

        for r in valid_rows:
            dist = float(r.get("distance_km") or ((r.get("expected_travel_time_min") or 30.0) * 0.5))
            transfers = float(r.get("transfers") or 0)
            is_peak = 1.0 if ReliabilityEngine._is_peak_hour(str(r.get("departure_time") or "08:00")) else 0.0
            stop_count = max(2, int(r.get("stop_count") or 2))
            stop_density = stop_count / max(1.0, dist / 10.0)

            X_rows.append([1.0, dist, transfers, is_peak, stop_density])
            # Predict positive delay dispersion proxy (clamped to keep std meaningful)
            delay_mag = max(1.0, abs(float(r["delay_min"])))
            y_vals.append(delay_mag)

        X = np.asarray(X_rows, dtype=np.float64)
        y = np.asarray(y_vals, dtype=np.float64)
        theta_0 = self._engine._prior_weights.copy()

        reg_matrix = RIDGE_LAMBDA * np.eye(X.shape[1], dtype=np.float64)
        XtX = X.T @ X + reg_matrix
        Xty = X.T @ y + RIDGE_LAMBDA * theta_0

        try:
            theta_hat = np.linalg.solve(XtX, Xty)
            # Keep physically plausible bounds so predictions remain stable
            theta_hat[0] = float(np.clip(theta_hat[0], 0.5, 10.0))
            theta_hat[1] = float(np.clip(theta_hat[1], 0.01, 0.50))
            theta_hat[2] = float(np.clip(theta_hat[2], 0.5, 12.0))
            theta_hat[3] = float(np.clip(theta_hat[3], 0.0, 10.0))
            theta_hat[4] = float(np.clip(theta_hat[4], 0.0, 3.0))

            preds = X @ theta_hat
            mae = float(np.mean(np.abs(preds - y)))
            ts = datetime.now(timezone.utc).isoformat()

            self._engine.set_calibrated_weights(
                weights=theta_hat,
                training_samples=len(valid_rows),
                mae_min=mae,
                recalibrated_at=ts,
                model_mode="SELF_LEARNING_RECALIBRATED",
            )
            logger.info(
                f"Recalibrated ReliabilityEngine from {len(valid_rows)} real trip report(s) (MAE={mae:.2f}m)."
            )
        except np.linalg.LinAlgError as exc:
            logger.warning(f"Calibration matrix solve failed: {exc}")

        return self._engine.get_model_status()

    def enrich_candidates_with_feedback(
        self,
        candidates: List[Dict[str, Any]],
        origin: str,
        destination: str,
    ) -> List[Dict[str, Any]]:
        """Attach community-verified fare, waiting time, and on-time rate to candidate routes.

        Only upgrades missing/unverified metrics; never overwrites verified tabular fares.
        """
        stats = self.get_corridor_stats(origin, destination)
        model_status = self._engine.get_model_status()
        n = stats["report_count"]

        for cand in candidates:
            metrics_status = dict(cand.get("metrics_status") or {})
            cand["feedback_count"] = n
            cand["reliability_model_mode"] = model_status["model_mode"]
            cand["on_time_rate"] = stats["on_time_rate"]
            cand["avg_reported_delay_min"] = stats["mean_delay_min"]

            if n > 0:
                if cand.get("fare") is None and stats["median_fare_inr"] is not None:
                    cand["fare"] = stats["median_fare_inr"]
                    cand["fare_source"] = "COMMUNITY_VERIFIED"
                    metrics_status["fare"] = "community_verified"
                elif cand.get("fare") is not None and "fare_source" not in cand:
                    cand["fare_source"] = "VERIFIED_DATASET"

                if cand.get("waiting_time_min") is None and stats["avg_waiting_time_min"] is not None:
                    cand["waiting_time_min"] = stats["avg_waiting_time_min"]
                    cand["waiting_time_minutes"] = stats["avg_waiting_time_min"]
                    cand["waiting_time_source"] = "COMMUNITY_VERIFIED"
                    metrics_status["waiting_time"] = "community_verified"
                elif cand.get("waiting_time_min") is not None and "waiting_time_source" not in cand:
                    cand["waiting_time_source"] = "VERIFIED_DATASET"

                # Force reliability recompute so blended empirical on-time rate applies
                cand["reliability_score"] = None

            cand["metrics_status"] = metrics_status

        return candidates


# Global singleton
feedback_service = FeedbackService()
