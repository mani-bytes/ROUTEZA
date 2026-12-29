import difflib
import logging
from typing import Dict, Any, List, Optional, Tuple

from app.services.data_loader import data_loader
from app.services.ocr_service import TAMIL_DESTINATION_DICTIONARY

logger = logging.getLogger("madurai_transit.destination_matcher")

SAFETY_DISCLAIMER = (
    "Safety Disclaimer: Automated signboard translation and destination matching are advisory tools. "
    "Never board a bus based solely on automated signboard recognition. "
    "Always confirm the destination and stopping points with the conductor or station timekeeper."
)


class DestinationMatcher:
    """Service to correlate translated/recognized signboard text with real Census locations,
    transit graph hubs, and the traveler's planned journey route.
    """

    def __init__(self):
        pass

    def match_signboard_to_network(
        self,
        tamil_text: str,
        translated_destination: Optional[str] = None,
        planned_destination: Optional[str] = None,
        planned_route_path: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Match OCR/translated text to Census locations and compare with planned journey."""
        if not data_loader.is_loaded:
            data_loader.load()

        tamil_clean = tamil_text.strip()
        trans_clean = (translated_destination or "").strip()

        # 1. Identify destination candidates from Tamil dictionary and Census locations
        matches = self._find_candidate_locations(tamil_clean, trans_clean)

        primary_match: Optional[Dict[str, Any]] = matches[0] if matches else None

        # 2. Compare against planned destination if user provided one
        comparison = self._compare_with_planned_journey(
            primary_match=primary_match,
            planned_dest=planned_destination,
            planned_path=planned_route_path
        )

        return {
            "success": True,
            "raw_tamil_text": tamil_clean,
            "translated_destination": trans_clean,
            "primary_match": primary_match,
            "all_candidate_matches": matches[:5],
            "comparison_with_planned_journey": comparison,
            "safety_warning": SAFETY_DISCLAIMER
        }

    def _find_candidate_locations(
        self,
        tamil_text: str,
        translated_text: str
    ) -> List[Dict[str, Any]]:
        """Identify matching locations from Tamil script dictionary and Census master."""
        candidates = []
        seen_loc_ids = set()

        # Step A: Check TAMIL_DESTINATION_DICTIONARY
        for tam_key, data in TAMIL_DESTINATION_DICTIONARY.items():
            if tam_key in tamil_text:
                loc_name_en = data["en"]
                loc_rec = data_loader.resolve_location(loc_name_en)
                lat, lon, has_coords = data_loader.get_location_coordinates(loc_name_en)
                candidates.append({
                    "location_name": loc_name_en,
                    "location_id": data.get("location_id") or (loc_rec["location_id"] if loc_rec else None),
                    "location_type": data.get("type", "TOWN"),
                    "matched_via": "TAMIL_SCRIPT_EXACT",
                    "confidence": 0.98,
                    "latitude": lat,
                    "longitude": lon,
                    "is_transit_hub": loc_name_en in data_loader.graph_nodes,
                })
                seen_loc_ids.add(loc_name_en.lower())

        # Step B: If translated text exists, search Census locations by string similarity
        query_terms = []
        if translated_text:
            query_terms.append(translated_text.lower())
            # Strip prefixes like "route 77:" or "via:"
            cleaned_trans = difflib.SequenceMatcher(None, "", "").get_matching_blocks()
            tokens = [t.strip(":,()[]") for t in translated_text.split() if len(t) >= 3 and not t.isdigit()]
            query_terms.extend([t.lower() for t in tokens])

        for term in query_terms:
            search_results = data_loader.search_locations(term, limit=10)
            for res in search_results:
                name_low = res["location_name"].lower()
                sim_name = data_loader._simplify_name(res["location_name"])
                if name_low in seen_loc_ids or sim_name in seen_loc_ids:
                    continue

                # Compute similarity score
                ratio1 = difflib.SequenceMatcher(None, term, name_low).ratio()
                ratio2 = difflib.SequenceMatcher(None, term, sim_name).ratio()
                max_ratio = max(ratio1, ratio2)

                if term in name_low or term in sim_name:
                    max_ratio = max(max_ratio, 0.85)

                if max_ratio >= 0.60:
                    lat, lon, _ = data_loader.get_location_coordinates(res)
                    candidates.append({
                        "location_name": res["location_name"],
                        "location_id": res["location_id"],
                        "location_type": res["location_type"],
                        "matched_via": "FUZZY_NAME_MATCH",
                        "confidence": round(max_ratio, 2),
                        "latitude": lat,
                        "longitude": lon,
                        "is_transit_hub": res["location_name"] in data_loader.graph_nodes,
                    })
                    seen_loc_ids.add(name_low)

        # Step C: Check transit graph nodes directly
        for node in data_loader.graph_nodes:
            node_low = node.lower()
            if node_low in seen_loc_ids:
                continue
            for term in query_terms:
                ratio = difflib.SequenceMatcher(None, term, node_low).ratio()
                if term == node_low or term in node_low or ratio >= 0.70:
                    lat, lon, _ = data_loader.get_location_coordinates(node)
                    candidates.append({
                        "location_name": node,
                        "location_id": f"HUB_{node.upper()}",
                        "location_type": "TRANSIT_HUB",
                        "matched_via": "GRAPH_HUB_MATCH",
                        "confidence": round(max(0.80, ratio), 2),
                        "latitude": lat,
                        "longitude": lon,
                        "is_transit_hub": True,
                    })
                    seen_loc_ids.add(node_low)
                    break

        # Sort by confidence descending
        candidates.sort(key=lambda x: x["confidence"], reverse=True)
        return candidates

    def _compare_with_planned_journey(
        self,
        primary_match: Optional[Dict[str, Any]],
        planned_dest: Optional[str],
        planned_path: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Compare identified signboard destination against the traveler's planned journey."""
        if not planned_dest and not planned_path:
            return {
                "has_planned_journey": False,
                "status": "NO_PLANNED_JOURNEY",
                "message": "No active journey selected. Showing general location match."
            }

        if not primary_match:
            return {
                "has_planned_journey": True,
                "planned_destination": planned_dest,
                "status": "NO_SIGNBOARD_MATCH",
                "message": (
                    f"Could not identify a verified Census location on the captured signboard. "
                    f"Cannot verify if this bus serves your planned destination ({planned_dest})."
                )
            }

        matched_name = primary_match["location_name"].lower()
        matched_sim = data_loader._simplify_name(matched_name)

        target_name = (planned_dest or "").lower().strip()
        target_sim = data_loader._simplify_name(target_name) if target_name else ""

        # Check 1: Direct Destination Match
        if target_name and (
            matched_name == target_name
            or matched_sim == target_sim
            or target_name in matched_name
            or matched_name in target_name
            or difflib.SequenceMatcher(None, matched_sim, target_sim).ratio() >= 0.80
        ):
            return {
                "has_planned_journey": True,
                "planned_destination": planned_dest,
                "status": "MATCH_CONFIRMED",
                "is_match": True,
                "alert_level": "success",
                "title": "Destination Matches Planned Journey",
                "message": (
                    f"The signboard destination matches your planned destination: '{primary_match['location_name']}'. "
                    "This bus appears to serve your destination."
                )
            }

        # Check 2: Intermediate Via Stop on Planned Journey Route
        if planned_path:
            lower_path = [data_loader._simplify_name(p.lower()) for p in planned_path]
            if matched_sim in lower_path:
                idx = lower_path.index(matched_sim)
                return {
                    "has_planned_journey": True,
                    "planned_destination": planned_dest,
                    "status": "MATCH_CORRIDOR_VIA",
                    "is_match": True,
                    "alert_level": "info",
                    "title": "Bus Board Matches Route Intermediate Stop",
                    "message": (
                        f"The signboard destination '{primary_match['location_name']}' is an intermediate stop or transfer point "
                        f"(stage {idx + 1} of {len(planned_path)}) along your planned journey."
                    )
                }

        # Check 3: Clear Destination Mismatch
        return {
            "has_planned_journey": True,
            "planned_destination": planned_dest,
            "status": "DESTINATION_MISMATCH",
            "is_match": False,
            "alert_level": "warning",
            "title": "Caution: Destination Does Not Match Your Planned Route",
            "message": (
                f"The signboard indicates destination '{primary_match['location_name']}', which is DIFFERENT "
                f"from your planned destination '{planned_dest}'. Please do not board this bus without confirming with the conductor."
            )
        }


# Global instance
destination_matcher = DestinationMatcher()
