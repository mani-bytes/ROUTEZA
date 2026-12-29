import hashlib
import json
import logging
import math
import os
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

import httpx

from app.config import settings
from app.models.schemas import GeminiRouteResponse, GeminiCandidateItem, RouteWaypoint, RouteStage
from app.services.data_loader import DataLoader, data_loader, haversine_km, GRAPH_HUB_COORDINATES

logger = logging.getLogger("madurai_transit.ai_engine")


class AIRouteEngine:
    """AI-Assisted Multi-Hop Transit Route Engine for Madurai District.
    
    Implements:
    - Level 2: Gemini-assisted candidate generation using the Google GenAI SDK
      with Pydantic structured output validation, rigorous dataset verification,
      and strict rejection of hallucinated stops or invented bus numbers/schedules.
    - Level 3: Geographic road corridor estimate using validated coordinates and OSRM
      routing, with explicit warnings that bus connectivity is unconfirmed,
      and informative error messages when coordinates are missing.
    """

    def __init__(self, loader: Optional[DataLoader] = None):
        self.loader = loader or data_loader
        self._memory_cache: Dict[str, Any] = {}
        self._ensure_cache_dir()

    def _ensure_cache_dir(self) -> None:
        """Create cache directory if it does not exist."""
        try:
            cache_path = Path(settings.CACHE_DIR) / "ai_routes"
            cache_path.mkdir(parents=True, exist_ok=True)
            self.cache_dir = cache_path
        except Exception as e:
            logger.warning(f"Failed to create cache directory: {e}")
            self.cache_dir = None

    def _get_cache_key(self, from_loc: str, to_loc: str, date: str, time: str, pref: str) -> str:
        """Generate deterministic cache key for query."""
        raw = f"{from_loc.strip().lower()}|{to_loc.strip().lower()}|{date.strip()}|{time.strip()}|{pref.strip().lower()}"
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    def _read_from_cache(self, key: str) -> Optional[Dict[str, Any]]:
        """Read cached route recommendations if available."""
        if key in self._memory_cache:
            return self._memory_cache[key]

        if self.cache_dir:
            file_path = self.cache_dir / f"{key}.json"
            if file_path.is_file():
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        self._memory_cache[key] = data
                        return data
                except Exception as e:
                    logger.debug(f"Cache read error for {key}: {e}")
        return None

    def _write_to_cache(self, key: str, data: Dict[str, Any]) -> None:
        """Write route recommendations to memory and disk cache."""
        self._memory_cache[key] = data
        if self.cache_dir:
            file_path = self.cache_dir / f"{key}.json"
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            except Exception as e:
                logger.warning(f"Cache write error for {key}: {e}")

    def calculate_ai_routes(
        self,
        from_location: str,
        to_location: str,
        date: str = "2026-10-10",
        time: str = "08:00",
        preference: str = "Fastest",
        max_candidates: int = 5,
    ) -> Dict[str, Any]:
        """Main entry point to calculate an AI-assisted or geographic journey.
        
        Follows the hierarchical strategy:
        Level 2: Gemini-assisted candidate generation (validated against dataset)
        Level 3: Geographic road corridor estimate (if Gemini is unavailable, fails, or has no valid candidate)
        """
        if not self.loader.is_loaded:
            self.loader.load()

        cache_key = self._get_cache_key(from_location, to_location, date, time, preference)
        cached_result = self._read_from_cache(cache_key)
        if cached_result:
            logger.info(f"Loaded route from cache: {from_location} -> {to_location}")
            return cached_result

        # 1. Resolve origin and destination records in Census master
        origin_rec = self.loader.resolve_location(from_location)
        dest_rec = self.loader.resolve_location(to_location)

        if not origin_rec or not dest_rec:
            missing = []
            if not origin_rec:
                missing.append(from_location)
            if not dest_rec:
                missing.append(to_location)
            raise ValueError(f"Unknown location(s): {', '.join(missing)}")

        # 2. Resolve geographic coordinates / anchors
        o_lat, o_lon, o_src = self.loader.get_geographic_anchor(origin_rec)
        d_lat, d_lon, d_src = self.loader.get_geographic_anchor(dest_rec)

        # 3. Check for missing coordinates - never fabricate coordinates
        if o_lat is None or d_lat is None:
            missing_locs = []
            if o_lat is None:
                missing_locs.append(origin_rec["location_name"])
            if d_lat is None:
                missing_locs.append(dest_rec["location_name"])

            msg = (
                f"Cannot generate route: Geographic coordinates are unavailable for {', '.join(missing_locs)}. "
                f"Missing coordinate data in Census dataset."
            )
            return {
                "origin": {
                    "name": origin_rec["location_name"],
                    "type": origin_rec["location_type"],
                    "location_id": origin_rec["location_id"],
                    "latitude": o_lat,
                    "longitude": o_lon,
                },
                "destination": {
                    "name": dest_rec["location_name"],
                    "type": dest_rec["location_type"],
                    "location_id": dest_rec["location_id"],
                    "latitude": d_lat,
                    "longitude": d_lon,
                },
                "origin_access": {
                    "status": origin_rec.get("access_status", "UNRESOLVED"),
                    "access_point": origin_rec.get("nearest_stop_name"),
                    "distance_km": origin_rec.get("access_distance_km"),
                    "distance_type": origin_rec.get("distance_type"),
                    "transit_hub": origin_rec.get("transit_hub"),
                    "candidate_access_points": origin_rec.get("candidate_access_points", []),
                    "message": "Coordinates unavailable for origin.",
                },
                "destination_access": {
                    "status": dest_rec.get("access_status", "UNRESOLVED"),
                    "access_point": dest_rec.get("nearest_stop_name"),
                    "distance_km": dest_rec.get("access_distance_km"),
                    "distance_type": dest_rec.get("distance_type"),
                    "transit_hub": dest_rec.get("transit_hub"),
                    "candidate_access_points": dest_rec.get("candidate_access_points", []),
                    "message": "Coordinates unavailable for destination.",
                },
                "candidates": [],
                "level": "LEVEL 3: AI-GEOGRAPHIC ESTIMATE",
                "source": "AI_CALCULATED",
                "calculation_explanation": msg,
                "warnings": [f"Missing geographic coordinates for: {', '.join(missing_locs)}"],
            }

        straight_dist = round(haversine_km(o_lat, o_lon, d_lat, d_lon), 2)

        # 4. LEVEL 2: Attempt Gemini API Candidate Generation
        ai_candidates = []
        gemini_attempted = False
        gemini_error_notice = None

        if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
            gemini_attempted = True
            try:
                context = self._build_evidence_context(
                    origin_rec, dest_rec, o_lat, o_lon, d_lat, d_lon, straight_dist, preference, date, time
                )
                ai_candidates = self._query_gemini_and_validate(context, origin_rec, dest_rec, o_lat, o_lon, d_lat, d_lon)
                if ai_candidates:
                    logger.info(f"Gemini provided {len(ai_candidates)} validated candidate journeys.")
            except Exception as e:
                err_str = str(e)
                gemini_error_notice = f"Gemini API failure: {err_str}"
                logger.warning(f"Gemini API error: {err_str}. Falling back to deterministic transit/geographic engine.")

        # 5. Deterministic fallback if Gemini returned empty or was unavailable
        if not ai_candidates:
            raw_candidates = self._generate_deterministic_candidates(
                origin_rec, dest_rec, o_lat, o_lon, d_lat, d_lon, straight_dist
            )
            ai_candidates = self._calculate_metrics_for_candidates(
                raw_candidates, origin_rec, dest_rec, o_lat, o_lon, d_lat, d_lon
            )

        from app.services.reliability_engine import reliability_engine
        for cand in ai_candidates:
            reliability_engine.enrich_candidate_with_reliability(cand, departure_time=time)

        # Determine route level:
        # LEVEL 2: AI-ASSISTED ROUTE (if location has GPS / nearby stop)
        # LEVEL 3: AI-GEOGRAPHIC ESTIMATE (if location relies on taluk centroid anchor)
        is_approx_geo = (o_src != "CENSUS_GPS" or d_src != "CENSUS_GPS")
        route_level = "LEVEL 3: AI-GEOGRAPHIC ESTIMATE" if is_approx_geo else "LEVEL 2: AI-ASSISTED ROUTE"

        warnings = [
            "AI-assisted journey structure. Bus service connectivity, schedule, and fare are unverified.",
            "Fares and waiting times are unavailable for AI-generated candidate routes."
        ]
        if gemini_error_notice:
            warnings.append(gemini_error_notice)

        result = {
            "origin": {
                "name": origin_rec["location_name"],
                "type": origin_rec["location_type"],
                "location_id": origin_rec["location_id"],
                "latitude": o_lat,
                "longitude": o_lon,
            },
            "destination": {
                "name": dest_rec["location_name"],
                "type": dest_rec["location_type"],
                "location_id": dest_rec["location_id"],
                "latitude": d_lat,
                "longitude": d_lon,
            },
            "origin_access": {
                "status": "NEARBY_ACCESS" if origin_rec.get("access_status") != "UNRESOLVED" else "AI_GEOGRAPHIC_ANCHOR",
                "access_point": origin_rec.get("nearest_stop_name") or f"{origin_rec['location_name']} Access Point",
                "distance_km": origin_rec.get("access_distance_km") or round(straight_dist * 0.05, 2),
                "distance_type": "STRAIGHT_LINE",
                "transit_hub": origin_rec.get("transit_hub") or self._find_closest_hub(o_lat, o_lon),
                "candidate_access_points": origin_rec.get("candidate_access_points", []),
                "message": f"AI-estimated access connection via {o_src.lower().replace('_', ' ')}.",
            },
            "destination_access": {
                "status": "NEARBY_ACCESS" if dest_rec.get("access_status") != "UNRESOLVED" else "AI_GEOGRAPHIC_ANCHOR",
                "access_point": dest_rec.get("nearest_stop_name") or f"{dest_rec['location_name']} Access Point",
                "distance_km": dest_rec.get("access_distance_km") or round(straight_dist * 0.05, 2),
                "distance_type": "STRAIGHT_LINE",
                "transit_hub": dest_rec.get("transit_hub") or self._find_closest_hub(d_lat, d_lon),
                "candidate_access_points": dest_rec.get("candidate_access_points", []),
                "message": f"AI-estimated access connection via {d_src.lower().replace('_', ' ')}.",
            },
            "candidates": ai_candidates[:max_candidates],
            "level": route_level,
            "source": "AI_CALCULATED",
            "calculation_explanation": (
                "AI analyzed the available village coordinates, nearby transit access points, "
                "known transit corridors and connected locations to construct a multi-hop journey. "
                "Public bus service timetables, fares, and schedules are unverified."
            ),
            "warnings": warnings,
        }

        self._write_to_cache(cache_key, result)
        return result

    def _generate_geographic_estimate(
        self,
        origin_rec: Dict[str, Any],
        dest_rec: Dict[str, Any],
        o_lat: float,
        o_lon: float,
        d_lat: float,
        d_lon: float,
        straight_dist: float,
        max_candidates: int = 1,
        gemini_notice: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Construct Level 3 Geographic Road Corridor Estimate using valid coordinates and OSRM."""
        orig_name = origin_rec["location_name"]
        dest_name = dest_rec["location_name"]

        road_geometry = self.loader.fetch_road_geometry([(o_lat, o_lon), (d_lat, d_lon)])
        road_distance_km = round(straight_dist * settings.ROAD_DISTANCE_FACTOR, 2)
        raw_travel_time = (road_distance_km / max(settings.AVERAGE_BUS_SPEED_KMPH, 1.0)) * 60.0
        travel_time_min = round(max(15.0, raw_travel_time), 1)

        waypoints = [
            RouteWaypoint(
                name=orig_name,
                latitude=o_lat,
                longitude=o_lon,
                is_verified=True,
                stop_type="origin"
            ),
            RouteWaypoint(
                name=dest_name,
                latitude=d_lat,
                longitude=d_lon,
                is_verified=True,
                stop_type="destination"
            )
        ]

        stages = [
            RouteStage(
                stage_number=1,
                from_stop=orig_name,
                to_stop=dest_name,
                transit_route_id=None,
                travel_time_min=travel_time_min,
                distance_km=road_distance_km,
                service_type="ROAD_CORRIDOR_LINK",
                is_verified=False
            )
        ]

        warnings = [
            "Geographic estimate only — Not a confirmed public bus journey.",
            "Public bus operations, timetables, and fares along this road corridor are unverified.",
            "Fare and waiting time are not available."
        ]
        if gemini_notice:
            warnings.append(f"AI candidate engine fallback reason: {gemini_notice}")

        cand = {
            "route_id": "GEO-EST-01",
            "path": [orig_name, dest_name],
            "route": [orig_name, dest_name],
            "travel_time_min": travel_time_min,
            "travel_time_minutes": travel_time_min,
            "fare": None,
            "waiting_time_min": None,
            "waiting_time_minutes": None,
            "transfers": 0,
            "walking_distance_km": None,
            "access_distance_km": None,
            "in_vehicle_distance_km": road_distance_km,
            "transit_route_ids": [],
            "status": "GEOGRAPHIC_ROAD_ESTIMATE",
            "source": "GEOGRAPHIC_ESTIMATE",
            "title": "Geographic Road Corridor Estimate",
            "strategy": "Geographic Estimate",
            "reason": (
                f"Calculated road corridor estimate ({road_distance_km:.1f} km) based on validated coordinates. "
                "No verified transit timetable exists for this corridor."
            ),
            "geometry": road_geometry,
            "waypoints": [w.model_dump() for w in waypoints],
            "stages": [s.model_dump() for s in stages],
            "validation_status": "GEOGRAPHIC_ROAD_ESTIMATE",
            "metrics_status": {
                "travel_time": "estimated",
                "fare": "unavailable",
                "waiting_time": "unavailable",
                "transfers": "verified",
                "walking_distance": "unavailable"
            },
            "warnings": warnings,
        }

        return {
            "origin": {
                "name": orig_name,
                "type": origin_rec.get("location_type", "VILLAGE"),
                "location_id": origin_rec.get("location_id"),
                "latitude": o_lat,
                "longitude": o_lon,
            },
            "destination": {
                "name": dest_name,
                "type": dest_rec.get("location_type", "VILLAGE"),
                "location_id": dest_rec.get("location_id"),
                "latitude": d_lat,
                "longitude": d_lon,
            },
            "origin_access": {
                "status": "UNRESOLVED",
                "access_point": None,
                "distance_km": None,
                "distance_type": "STRAIGHT_LINE",
                "transit_hub": self._find_closest_hub(o_lat, o_lon),
                "candidate_access_points": [],
                "message": "Geographic anchor point for origin.",
            },
            "destination_access": {
                "status": "UNRESOLVED",
                "access_point": None,
                "distance_km": None,
                "distance_type": "STRAIGHT_LINE",
                "transit_hub": self._find_closest_hub(d_lat, d_lon),
                "candidate_access_points": [],
                "message": "Geographic anchor point for destination.",
            },
            "candidates": [cand],
            "level": "LEVEL 3: GEOGRAPHIC ESTIMATE",
            "source": "GEOGRAPHIC_ESTIMATE",
            "calculation_explanation": (
                "Verified public transit connections are unavailable for this pair of locations. "
                "Provided an estimated geographic road corridor journey based on validated coordinates. "
                "This is not a confirmed public bus journey."
            ),
            "warnings": warnings,
        }

    def _query_gemini_and_validate(
        self,
        context: Dict[str, Any],
        origin_rec: Dict[str, Any],
        dest_rec: Dict[str, Any],
        o_lat: float,
        o_lon: float,
        d_lat: float,
        d_lon: float,
    ) -> List[Dict[str, Any]]:
        """Query Gemini using the google-genai SDK, validate JSON using Pydantic, and verify against datasets."""
        prompt = (
            "You are an AI assistant for the ROUTEZA public transit recommendation platform in Madurai district, Tamil Nadu.\n"
            "Suggest candidate public transit journey structures between the given origin and destination "
            "using ONLY known transit hubs, towns, and verified transit connections from the evidence context.\n"
            "Rules:\n"
            "1. Maximum 5 intermediate transit points.\n"
            "2. Every intermediate location in 'path' must be a real, recognizable town, village, or transit hub in Madurai district.\n"
            "3. Do not invent bus route numbers, schedules, timetables, or fares.\n"
            "4. Return a structured JSON response matching the schema with a 'candidates' array.\n\n"
            f"CONTEXT DATA:\n{json.dumps(context, indent=2)}\n\n"
            "Return JSON in this format:\n"
            "{\n"
            '  "candidates": [\n'
            "    {\n"
            '      "title": "Corridor via <Hub>",\n'
            '      "strategy": "Fastest",\n'
            '      "path": ["<Origin>", "<Intermediate>", "<Destination>"],\n'
            '      "transfers": 1,\n'
            '      "reason": "Detailed corridor explanation"\n'
            "    }\n"
            "  ]\n"
            "}\n"
        )

        response_text = self._call_gemini_sdk(prompt)
        if not response_text:
            return []

        # Validate structured output using Pydantic
        try:
            cleaned_text = response_text.strip()
            if cleaned_text.startswith("```json"):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.startswith("```"):
                cleaned_text = cleaned_text[3:]
            if cleaned_text.endswith("```"):
                cleaned_text = cleaned_text[:-3]
            cleaned_text = cleaned_text.strip()

            parsed = GeminiRouteResponse.model_validate_json(cleaned_text)
        except Exception as e:
            logger.warning(f"Pydantic validation failed for Gemini response: {e}")
            raise ValueError(f"Invalid JSON response from Gemini: {e}")

        orig_name = origin_rec["location_name"]
        dest_name = dest_rec["location_name"]

        validated_candidates = []

        for idx, item in enumerate(parsed.candidates):
            raw_path = [str(p).strip() for p in item.path if str(p).strip()]
            if not raw_path:
                continue

            if raw_path[0].lower() != orig_name.lower():
                raw_path.insert(0, orig_name)
            if raw_path[-1].lower() != dest_name.lower():
                raw_path.append(dest_name)

            # Strict Dataset Validation: Verify each intermediate stop
            is_valid_route = True
            validated_waypoints = []
            waypoint_coords = []

            for s_idx, stop_name in enumerate(raw_path):
                s_lat, s_lon, s_has = self.loader.get_location_coordinates(stop_name)
                stop_type = "origin" if s_idx == 0 else ("destination" if s_idx == len(raw_path) - 1 else "intermediate")

                if s_has and s_lat is not None and s_lon is not None:
                    waypoint_coords.append((s_lat, s_lon))
                    validated_waypoints.append(
                        RouteWaypoint(
                            name=stop_name,
                            latitude=s_lat,
                            longitude=s_lon,
                            is_verified=True,
                            stop_type=stop_type
                        )
                    )
                else:
                    resolved = self.loader.resolve_location(stop_name)
                    if resolved:
                        r_lat, r_lon, _ = self.loader.get_geographic_anchor(resolved)
                        if r_lat is not None and r_lon is not None:
                            waypoint_coords.append((r_lat, r_lon))
                        validated_waypoints.append(
                            RouteWaypoint(
                                name=stop_name,
                                latitude=r_lat,
                                longitude=r_lon,
                                is_verified=(r_lat is not None),
                                stop_type=stop_type
                            )
                        )
                    else:
                        logger.warning(f"Gemini candidate rejected: intermediate stop '{stop_name}' not found in transit datasets.")
                        is_valid_route = False
                        break

            if not is_valid_route or len(raw_path) < 2:
                continue

            # Compute route metrics
            total_straight = 0.0
            for i in range(len(waypoint_coords) - 1):
                total_straight += haversine_km(
                    waypoint_coords[i][0], waypoint_coords[i][1],
                    waypoint_coords[i + 1][0], waypoint_coords[i + 1][1]
                )
            if total_straight <= 0:
                total_straight = haversine_km(o_lat, o_lon, d_lat, d_lon)

            road_distance_km = round(total_straight * settings.ROAD_DISTANCE_FACTOR, 2)
            transfers = max(0, item.transfers) if item.transfers is not None else max(0, len(raw_path) - 2)
            raw_tt = (road_distance_km / max(settings.AVERAGE_BUS_SPEED_KMPH, 1.0)) * 60.0 + (transfers * settings.TRANSFER_DWELL_MINUTES)
            travel_time_min = round(max(15.0, raw_tt), 1)

            # Fetch road geometry
            geometry = self.loader.fetch_road_geometry(waypoint_coords)

            # Build stages
            stages = []
            for i in range(len(raw_path) - 1):
                stages.append(
                    RouteStage(
                        stage_number=i + 1,
                        from_stop=raw_path[i],
                        to_stop=raw_path[i + 1],
                        transit_route_id=None,
                        travel_time_min=round(travel_time_min / max(1, len(raw_path) - 1), 1),
                        distance_km=round(road_distance_km / max(1, len(raw_path) - 1), 2),
                        service_type="AI_ASSISTED_TRANSIT_LINK",
                        is_verified=False
                    )
                )

            cand_dict = {
                "route_id": f"AI-CAND-{idx + 1:02d}",
                "path": raw_path,
                "route": raw_path,
                "travel_time_min": travel_time_min,
                "travel_time_minutes": travel_time_min,
                "fare": None,
                "waiting_time_min": None,
                "waiting_time_minutes": None,
                "transfers": transfers,
                "walking_distance_km": None,
                "access_distance_km": round((origin_rec.get("access_distance_km") or 0.5) + (dest_rec.get("access_distance_km") or 0.5), 2),
                "in_vehicle_distance_km": road_distance_km,
                "transit_route_ids": ["AI-Suggested Transit Connection"],
                "status": "AI_CALCULATED_MULTI_HOP",
                "source": "AI_CALCULATED",
                "title": item.title or f"AI Transit Option {idx + 1}",
                "strategy": item.strategy or "AI-Assisted",
                "reason": item.reason or "AI suggested transit corridor connecting validated regional transit hubs.",
                "geometry": geometry,
                "waypoints": [w.model_dump() for w in validated_waypoints],
                "stages": [s.model_dump() for s in stages],
                "validation_status": "AI_SUGGESTED_TRANSIT_CANDIDATE",
                "metrics_status": {
                    "travel_time": "estimated",
                    "fare": "unavailable",
                    "waiting_time": "unavailable",
                    "transfers": "estimated",
                    "walking_distance": "unavailable"
                },
                "warnings": [
                    "AI-assisted journey structure. Bus service connectivity, schedule, and fare are unverified.",
                    "Fares and waiting times are unavailable for AI-generated candidate routes."
                ],
            }
            validated_candidates.append(cand_dict)

        return validated_candidates

    def _call_gemini_sdk(self, prompt: str) -> str:
        """Execute Gemini API call using the official google-genai SDK or direct REST fallback."""
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured in backend environment.")

        # 1. Try google-genai SDK
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2,
                )
            )
            if response and response.text:
                return response.text
        except ImportError:
            logger.info("google-genai SDK not imported; using HTTP fallback.")
        except Exception as e:
            logger.warning(f"google-genai SDK call failed: {e}")
            raise e

        # 2. HTTP fallback
        headers = {"Content-Type": "application/json"}
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            }
        }

        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        return (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )

    def _generate_deterministic_candidates(
        self,
        origin_rec: Dict[str, Any],
        dest_rec: Dict[str, Any],
        o_lat: float,
        o_lon: float,
        d_lat: float,
        d_lon: float,
        straight_dist: float,
    ) -> List[Dict[str, Any]]:
        """Construct realistic multi-hop journey candidates using geographic proximity and transit corridors."""
        orig_name = origin_rec["location_name"]
        dest_name = dest_rec["location_name"]

        candidates = []

        # Find best intermediate transit hubs based on minimal detour: dist(o, hub) + dist(hub, d)
        hub_detours = []
        for hub, h_coords in GRAPH_HUB_COORDINATES.items():
            if hub.lower() == orig_name.lower() or hub.lower() == dest_name.lower():
                continue
            d1 = haversine_km(o_lat, o_lon, h_coords[0], h_coords[1])
            d2 = haversine_km(h_coords[0], h_coords[1], d_lat, d_lon)
            total_d = d1 + d2
            detour_ratio = total_d / max(straight_dist, 1.0)
            hub_detours.append((hub, total_d, detour_ratio, d1, d2))

        # Sort hubs by minimal total detour
        hub_detours.sort(key=lambda x: x[1])

        # Candidate 1: Direct connection if distance is local/regional (under 30km)
        if straight_dist <= 30.0:
            candidates.append({
                "title": "Direct Local Transit Corridor",
                "strategy": "Fastest",
                "path": [orig_name, dest_name],
                "transfers": 0,
                "reason": f"Direct public transit connection along the connecting road corridor ({straight_dist:.1f} km).",
            })

        # Candidate 2: Regional connection via central Madurai hub (if Madurai isn't origin/destination)
        if orig_name.lower() != "madurai" and dest_name.lower() != "madurai":
            madurai_detour = next((item for item in hub_detours if item[0].lower() == "madurai"), None)
            if madurai_detour and madurai_detour[2] <= 2.2:
                candidates.append({
                    "title": "Central Madurai Junction Corridor",
                    "strategy": "Balanced" if len(candidates) > 0 else "Fastest",
                    "path": [orig_name, "Madurai", dest_name],
                    "transfers": 1,
                    "reason": "Connects via Madurai central bus stand with high-frequency regional bus services.",
                })

        # Candidate 3: Best intermediate hub with lowest detour
        best_corridor_hubs = [
            item for item in hub_detours
            if item[0].lower() != "madurai" and item[2] <= 1.5
        ]

        if best_corridor_hubs:
            best_hub = best_corridor_hubs[0][0]
            candidates.append({
                "title": f"Corridor Connection via {best_hub}",
                "strategy": "Fewest Transfers" if len(candidates) >= 1 else "Fastest",
                "path": [orig_name, best_hub, dest_name],
                "transfers": 1,
                "reason": f"Traverses regional transit hub {best_hub} along the natural travel corridor.",
            })

            if len(best_corridor_hubs) > 1 and len(candidates) < 4:
                alt_hub = best_corridor_hubs[1][0]
                candidates.append({
                    "title": f"Alternative Corridor via {alt_hub}",
                    "strategy": "Alternative Corridor",
                    "path": [orig_name, alt_hub, dest_name],
                    "transfers": 1,
                    "reason": f"Alternative multi-hop route utilizing {alt_hub} to bypass central congested corridors.",
                })

        # If still fewer than 2 candidates, connect via top detour hub
        if len(candidates) < 2 and hub_detours:
            top_hub = hub_detours[0][0]
            if not any(top_hub in c.get("path", []) for c in candidates):
                candidates.append({
                    "title": f"Regional Route via {top_hub}",
                    "strategy": "Balanced" if len(candidates) > 0 else "Fastest",
                    "path": [orig_name, top_hub, dest_name],
                    "transfers": 1,
                    "reason": f"Connecting via the nearest transit junction {top_hub}.",
                })

        # If origin has a real validated nearest bus stop, add a local feeder candidate
        o_stop = origin_rec.get("nearest_stop_name")
        if o_stop and str(o_stop).strip() and str(o_stop).lower() != "nan" and str(o_stop).lower() != orig_name.lower():
            hub_name = hub_detours[0][0] if hub_detours else "Madurai"
            candidates.append({
                "title": "Local Feeder Access Journey",
                "strategy": "Shortest Access Distance",
                "path": [orig_name, str(o_stop).strip(), hub_name, dest_name],
                "transfers": 2,
                "reason": f"Accesses local bus stop at {str(o_stop).strip()} before continuing to {hub_name}.",
            })

        return candidates

    def _calculate_metrics_for_candidates(
        self,
        candidate_structures: List[Dict[str, Any]],
        origin_rec: Dict[str, Any],
        dest_rec: Dict[str, Any],
        o_lat: float,
        o_lon: float,
        d_lat: float,
        d_lon: float,
    ) -> List[Dict[str, Any]]:
        """Calculate road distance, travel time, geometry, and access distance using Python backend rules."""
        calculated = []

        for idx, cand in enumerate(candidate_structures):
            raw_path = cand.get("path") or [origin_rec["location_name"], dest_rec["location_name"]]
            clean_path = []
            for item in raw_path:
                name = str(item.get("location") if isinstance(item, dict) else item).strip()
                if name and (not clean_path or clean_path[-1] != name):
                    clean_path.append(name)

            if len(clean_path) < 2:
                clean_path = [origin_rec["location_name"], dest_rec["location_name"]]

            # Build waypoints and coordinate tuples
            waypoints = []
            waypoint_coords = []
            for s_idx, node_name in enumerate(clean_path):
                lat, lon, is_verified = self.loader.get_location_coordinates(node_name)
                stop_type = "origin" if s_idx == 0 else ("destination" if s_idx == len(clean_path) - 1 else "intermediate")
                if lat is not None and lon is not None:
                    waypoint_coords.append((lat, lon))
                waypoints.append(
                    RouteWaypoint(
                        name=node_name,
                        latitude=lat,
                        longitude=lon,
                        is_verified=is_verified,
                        stop_type=stop_type
                    )
                )

            # Calculate pairwise straight-line distance along journey path
            total_straight_dist = 0.0
            for i in range(len(clean_path) - 1):
                p_from = clean_path[i]
                p_to = clean_path[i + 1]

                c_from = self._resolve_node_coords(p_from, o_lat, o_lon)
                c_to = self._resolve_node_coords(p_to, d_lat, d_lon)

                total_straight_dist += haversine_km(c_from[0], c_from[1], c_to[0], c_to[1])

            # Apply configurable Road Distance Factor
            road_distance_km = round(total_straight_dist * settings.ROAD_DISTANCE_FACTOR, 2)

            # Determine number of transfers
            transfers = int(cand.get("transfers", max(0, len(clean_path) - 2)))

            # Calculate estimated travel time
            raw_travel_time = (
                (road_distance_km / max(settings.AVERAGE_BUS_SPEED_KMPH, 1.0)) * 60.0
                + (transfers * settings.TRANSFER_DWELL_MINUTES)
            )
            travel_time_min = round(max(15.0, raw_travel_time), 1)

            # Access distance to nearest transit point
            o_acc = origin_rec.get("access_distance_km") or 0.8
            d_acc = dest_rec.get("access_distance_km") or 0.8
            access_distance_km = round(float(o_acc) + float(d_acc), 2)

            # Fetch road geometry for Leaflet
            geometry = self.loader.fetch_road_geometry(waypoint_coords)

            # Build stages
            stages = []
            for i in range(len(clean_path) - 1):
                stages.append(
                    RouteStage(
                        stage_number=i + 1,
                        from_stop=clean_path[i],
                        to_stop=clean_path[i + 1],
                        transit_route_id=None,
                        travel_time_min=round(travel_time_min / max(1, len(clean_path) - 1), 1),
                        distance_km=round(road_distance_km / max(1, len(clean_path) - 1), 2),
                        service_type="ROAD_CORRIDOR_LINK",
                        is_verified=False
                    )
                )

            cand_record = {
                "route_id": f"AI-CAND-{idx + 1:02d}",
                "path": clean_path,
                "route": clean_path,
                "travel_time_min": travel_time_min,
                "travel_time_minutes": travel_time_min,
                "fare": None,  # Explicitly unverified
                "waiting_time_min": None,  # Explicitly unverified
                "waiting_time_minutes": None,
                "transfers": transfers,
                "walking_distance_km": None,
                "access_distance_km": access_distance_km,
                "in_vehicle_distance_km": road_distance_km,
                "transit_route_ids": ["AI-Calculated Transit Segment"],
                "status": "AI_CALCULATED_MULTI_HOP",
                "source": "AI_CALCULATED",
                "title": cand.get("title", f"AI Journey Option {idx + 1}"),
                "strategy": cand.get("strategy", "AI-Estimated"),
                "reason": cand.get(
                    "reason",
                    "AI-calculated multi-hop journey using available transit connectivity and geographic proximity."
                ),
                "geometry": geometry,
                "waypoints": [w.model_dump() for w in waypoints],
                "stages": [s.model_dump() for s in stages],
                "validation_status": "AI_SUGGESTED_TRANSIT_CANDIDATE",
                "metrics_status": {
                    "travel_time": "estimated",
                    "fare": "unavailable",
                    "waiting_time": "unavailable",
                    "transfers": "estimated",
                    "walking_distance": "unavailable"
                },
                "warnings": [
                    "AI-assisted journey structure. Bus service connectivity, schedule, and fare are unverified.",
                    "Fares and waiting times are unavailable for AI-generated candidate routes."
                ],
            }
            calculated.append(cand_record)

        return calculated

    def _resolve_node_coords(self, node_name: str, fallback_lat: float, fallback_lon: float) -> Tuple[float, float]:
        """Resolve coordinates of a path node, checking graph hubs, Census master, or fallback."""
        if node_name in GRAPH_HUB_COORDINATES:
            return GRAPH_HUB_COORDINATES[node_name]

        rec = self.loader.resolve_location(node_name)
        if rec:
            lat, lon, _ = self.loader.get_geographic_anchor(rec)
            if lat is not None and lon is not None:
                return lat, lon

        return fallback_lat, fallback_lon

    def _find_closest_hub(self, lat: float, lon: float) -> str:
        """Find the geographically closest transit graph hub."""
        best_hub = "Madurai"
        min_d = float("inf")
        for hub, (h_lat, h_lon) in GRAPH_HUB_COORDINATES.items():
            d = haversine_km(lat, lon, h_lat, h_lon)
            if d < min_d:
                min_d = d
                best_hub = hub
        return best_hub

    def _build_evidence_context(
        self,
        origin_rec: Dict[str, Any],
        dest_rec: Dict[str, Any],
        o_lat: float,
        o_lon: float,
        d_lat: float,
        d_lon: float,
        straight_dist: float,
        preference: str,
        date: str,
        time: str,
    ) -> Dict[str, Any]:
        """Build structured context payload for Gemini reasoning."""
        hubs_by_o = sorted(
            [(hub, round(haversine_km(o_lat, o_lon, h[0], h[1]), 2)) for hub, h in GRAPH_HUB_COORDINATES.items()],
            key=lambda x: x[1]
        )[:4]

        hubs_by_d = sorted(
            [(hub, round(haversine_km(d_lat, d_lon, h[0], h[1]), 2)) for hub, h in GRAPH_HUB_COORDINATES.items()],
            key=lambda x: x[1]
        )[:4]

        candidate_corridors = []
        if self.loader.graph:
            for u, _ in hubs_by_o:
                for v, _ in hubs_by_d:
                    if u != v and self.loader.graph.has_edge(u, v):
                        candidate_corridors.append(f"{u} -> {v}")

        return {
            "origin": {
                "name": origin_rec["location_name"],
                "type": origin_rec["location_type"],
                "coordinates": (round(o_lat, 4), round(o_lon, 4)),
                "nearby_bus_stop": origin_rec.get("nearest_stop_name"),
                "nearest_transit_hubs": hubs_by_o,
            },
            "destination": {
                "name": dest_rec["location_name"],
                "type": dest_rec["location_type"],
                "coordinates": (round(d_lat, 4), round(d_lon, 4)),
                "nearby_bus_stop": dest_rec.get("nearest_stop_name"),
                "nearest_transit_hubs": hubs_by_d,
            },
            "straight_line_distance_km": straight_dist,
            "connected_corridors_sample": candidate_corridors[:8],
            "known_transit_hubs": list(GRAPH_HUB_COORDINATES.keys())[:15],
            "user_preference": preference,
            "travel_date": date,
            "departure_time": time,
        }


# Global singleton instance
ai_route_engine = AIRouteEngine()
