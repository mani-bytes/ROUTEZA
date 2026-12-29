import itertools
import logging
from typing import List, Dict, Any, Tuple, Optional
import networkx as nx
import pandas as pd
from fastapi import HTTPException, status

from app.config import settings
from app.services.data_loader import DataLoader, data_loader
from app.services.ai_route_engine import ai_route_engine
from app.services.reliability_engine import reliability_engine

logger = logging.getLogger("madurai_transit.route_generator")


class RouteGenerator:
    """Service to discover candidate transit paths connecting Census villages and towns.
    
    Implements a two-tier hierarchy:
    Level 1: Verified local transit graph routes from curated network edges.
    Level 2 / 3: AI-Assisted always-route-calculation using Gemini and geographic corridor reasoning.
    """

    def __init__(self, loader: Optional[DataLoader] = None):
        self.loader = loader or data_loader

    def generate_candidate_routes(
        self,
        from_location: str,
        to_location: str,
        max_hops: Optional[int] = None,
        max_candidates: Optional[int] = None,
        date: str = "2026-10-10",
        time: str = "08:00",
        preference: str = "Fastest",
    ) -> Dict[str, Any]:
        """Generate candidate transit routes between any two Census locations.
        
        Attempts verified local transit graph path first. If unavailable, seamless fallback
        to AI Route Engine guarantees an estimated practical journey is always produced.
        """
        if not self.loader.is_loaded:
            self.loader.load()

        # 1. Resolve origin and destination in Census master
        origin_rec = self.loader.resolve_location(from_location)
        if not origin_rec:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Origin location '{from_location}' not found in Census location master."
            )

        dest_rec = self.loader.resolve_location(to_location)
        if not dest_rec:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Destination location '{to_location}' not found in Census location master."
            )

        # 2. Check identical origin and destination
        if origin_rec["location_id"] == dest_rec["location_id"] or origin_rec["location_name"].lower() == dest_rec["location_name"].lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Origin and destination must be different locations."
            )

        hops = max_hops or settings.MAX_HOPS
        limit = max_candidates or settings.MAX_CANDIDATE_ROUTES
        graph = self.loader.graph

        # 3. Check if Level 1 (Validated Local Route) is possible
        origin_status = origin_rec.get("access_status")
        dest_status = dest_rec.get("access_status")
        origin_hub = origin_rec.get("transit_hub")
        dest_hub = dest_rec.get("transit_hub")

        has_verified_access = (
            origin_status in ("DIRECT_ACCESS", "NEARBY_ACCESS")
            and dest_status in ("DIRECT_ACCESS", "NEARBY_ACCESS")
            and origin_hub is not None
            and dest_hub is not None
        )

        candidate_routes: List[Dict[str, Any]] = []

        if has_verified_access and graph:
            # 4A. Intra-hub local connection (same transit hub)
            if origin_hub == dest_hub:
                total_access_dist = round(
                    (origin_rec.get("access_distance_km") or 0.0) + (dest_rec.get("access_distance_km") or 0.0), 2
                )
                local_path = [origin_rec["location_name"], origin_hub, dest_rec["location_name"]]
                # Deduplicate consecutive identical names
                dedup_path = []
                for p in local_path:
                    if not dedup_path or dedup_path[-1] != p:
                        dedup_path.append(p)

                wp_list, wp_coords = self._build_waypoints_for_path(dedup_path)
                geo = self.loader.fetch_road_geometry(wp_coords) if len(wp_coords) >= 2 else []

                local_cand = {
                    "route_id": "CAND-01",
                    "path": dedup_path,
                    "route": dedup_path,
                    "transit_route_ids": ["Local Feeder Transit"],
                    "travel_time_min": 25.0,
                    "travel_time_minutes": 25.0,
                    "fare": None,
                    "waiting_time_min": None,
                    "waiting_time_minutes": None,
                    "transfers": 0,
                    "walking_distance_km": None,
                    "access_distance_km": total_access_dist if total_access_dist > 0 else None,
                    "in_vehicle_distance_km": round(total_access_dist * settings.ROAD_DISTANCE_FACTOR, 2) if total_access_dist > 0 else None,
                    "status": "VALIDATED_TRANSIT_WITH_ACCESS_CONNECTION",
                    "source": "VALIDATED_ROUTE",
                    "title": f"Local Connection via {origin_hub}",
                    "strategy": "Direct Feeder",
                    "reason": f"Validated transit connection within {origin_hub} hub cluster.",
                    "geometry": geo,
                    "waypoints": wp_list,
                    "stages": self._build_stages_for_path(dedup_path, ["Local Feeder Transit"], 25.0),
                    "validation_status": "VERIFIED_TRANSIT_GRAPH",
                    "metrics_status": {
                        "travel_time": "estimated",
                        "fare": "unavailable",
                        "waiting_time": "unavailable",
                        "transfers": "verified",
                        "walking_distance": "unavailable"
                    },
                    "warnings": [
                        "Fare not available in dataset.",
                        "Waiting time schedule not available in dataset."
                    ],
                }
                candidate_routes.append(local_cand)

            # 4B. Inter-hub graph path search
            elif nx.has_path(graph, origin_hub, dest_hub):
                try:
                    raw_paths = list(nx.all_simple_paths(graph, origin_hub, dest_hub, cutoff=hops))
                except Exception:
                    raw_paths = []

                if raw_paths:
                    seen_combinations = set()
                    is_composite_journey = (
                        origin_status != "DIRECT_ACCESS" or dest_status != "DIRECT_ACCESS"
                    )
                    total_access_dist = round(
                        (origin_rec.get("access_distance_km") or 0.0) + (dest_rec.get("access_distance_km") or 0.0), 2
                    )

                    for path in raw_paths:
                        combinations = self._expand_path_combinations(path)
                        for cand in combinations:
                            comb_key = (tuple(cand["path"]), tuple(cand["transit_route_ids"]))
                            if comb_key not in seen_combinations:
                                seen_combinations.add(comb_key)

                                full_path = list(cand["path"])
                                if origin_status != "DIRECT_ACCESS" and origin_rec["location_name"] not in full_path:
                                    full_path.insert(0, origin_rec["location_name"])
                                if dest_status != "DIRECT_ACCESS" and dest_rec["location_name"] not in full_path:
                                    full_path.append(dest_rec["location_name"])

                                # Deduplicate consecutive identical nodes
                                dedup_full_path = []
                                for p in full_path:
                                    if not dedup_full_path or dedup_full_path[-1] != p:
                                        dedup_full_path.append(p)

                                wp_list, wp_coords = self._build_waypoints_for_path(dedup_full_path)
                                geo = self.loader.fetch_road_geometry(wp_coords) if len(wp_coords) >= 2 else []

                                route_id = f"CAND-{len(candidate_routes) + 1:02d}"
                                cand_warnings = []
                                if cand["fare"] is None:
                                    cand_warnings.append("Fare not available in dataset.")
                                if cand["waiting_time_min"] is None:
                                    cand_warnings.append("Waiting time schedule not available in dataset.")

                                cand_stages = self._build_stages_for_path(
                                    dedup_full_path, cand["transit_route_ids"], cand["travel_time_min"]
                                )

                                cand["route_id"] = route_id
                                cand["path"] = dedup_full_path
                                cand["route"] = dedup_full_path
                                cand["travel_time_minutes"] = cand["travel_time_min"]
                                cand["waiting_time_minutes"] = cand["waiting_time_min"]
                                cand["access_distance_km"] = total_access_dist if total_access_dist > 0 else None
                                cand["status"] = (
                                    "VALIDATED_TRANSIT_WITH_ACCESS_CONNECTION"
                                    if is_composite_journey
                                    else "DIRECT_TRANSIT_CONNECTION"
                                )
                                cand["source"] = "VALIDATED_ROUTE"
                                cand["title"] = f"Validated Transit Route #{len(candidate_routes) + 1}"
                                cand["strategy"] = "Validated Corridor"
                                cand["reason"] = "Route calculated from validated TNSTC transit graph edges."
                                cand["geometry"] = geo
                                cand["waypoints"] = wp_list
                                cand["stages"] = cand_stages
                                cand["validation_status"] = "VERIFIED_TRANSIT_GRAPH"
                                cand["metrics_status"] = {
                                    "travel_time": "verified" if cand["travel_time_min"] is not None else "unavailable",
                                    "fare": "verified" if cand["fare"] is not None else "unavailable",
                                    "waiting_time": "verified" if cand["waiting_time_min"] is not None else "unavailable",
                                    "transfers": "verified",
                                    "walking_distance": "unavailable"
                                }
                                cand["warnings"] = cand_warnings

                                candidate_routes.append(cand)
                                if len(candidate_routes) >= limit:
                                    break
                        if len(candidate_routes) >= limit:
                            break

        # 5. If validated local route candidates exist, return Level 1 result
        if candidate_routes:
            for cand in candidate_routes:
                reliability_engine.enrich_candidate_with_reliability(cand, departure_time=time)
            return {
                "origin": {
                    "name": origin_rec["location_name"],
                    "type": origin_rec["location_type"],
                    "location_id": origin_rec["location_id"],
                    "latitude": origin_rec.get("latitude"),
                    "longitude": origin_rec.get("longitude"),
                },
                "destination": {
                    "name": dest_rec["location_name"],
                    "type": dest_rec["location_type"],
                    "location_id": dest_rec["location_id"],
                    "latitude": dest_rec.get("latitude"),
                    "longitude": dest_rec.get("longitude"),
                },
                "origin_access": {
                    "status": origin_rec["access_status"],
                    "access_point": origin_rec["nearest_stop_name"],
                    "distance_km": origin_rec["access_distance_km"],
                    "distance_type": origin_rec["distance_type"],
                    "transit_hub": origin_rec["transit_hub"],
                    "candidate_access_points": origin_rec["candidate_access_points"],
                    "message": origin_rec["access_message"],
                },
                "destination_access": {
                    "status": dest_rec["access_status"],
                    "access_point": dest_rec["nearest_stop_name"],
                    "distance_km": dest_rec["access_distance_km"],
                    "distance_type": dest_rec["distance_type"],
                    "transit_hub": dest_rec["transit_hub"],
                    "candidate_access_points": dest_rec["candidate_access_points"],
                    "message": dest_rec["access_message"],
                },
                "candidates": candidate_routes,
                "level": "LEVEL 1: VALIDATED ROUTE",
                "source": "VALIDATED_ROUTE",
                "calculation_explanation": (
                    "Route calculated directly from verified Madurai transit network graph edges and TNSTC route corridors."
                ),
                "warnings": [],
            }

        # 6. Fallback: Always calculate a practical journey using AI Route Engine
        logger.info(
            f"No direct validated graph path for {from_location} -> {to_location}. "
            f"Invoking AI Route Engine."
        )
        return ai_route_engine.calculate_ai_routes(
            from_location=origin_rec["location_name"],
            to_location=dest_rec["location_name"],
            date=date,
            time=time,
            preference=preference,
            max_candidates=limit,
        )

    def _expand_path_combinations(self, path: List[str]) -> List[Dict[str, Any]]:
        """Expand a node path into distinct operational transit route combinations."""
        graph = self.loader.graph
        leg_options: List[List[Dict[str, Any]]] = []

        for i in range(len(path) - 1):
            u = path[i]
            v = path[i + 1]
            edges = graph[u][v]
            options: List[Dict[str, Any]] = []

            for _, edge_data in edges.items():
                r_id = str(edge_data.get("route_id", "")).strip()
                tt = edge_data.get("travel_time_minutes")
                try:
                    tt_val = float(tt) if tt is not None and not pd.isna(tt) else None
                except (ValueError, TypeError):
                    tt_val = None

                dist = edge_data.get("distance_km")
                try:
                    dist_val = float(dist) if dist is not None and not pd.isna(dist) else None
                except (ValueError, TypeError):
                    dist_val = None

                fare = edge_data.get("fare")
                try:
                    fare_val = float(fare) if fare is not None and not pd.isna(fare) else None
                except (ValueError, TypeError):
                    fare_val = None

                wait = edge_data.get("waiting_time_minutes")
                try:
                    wait_val = float(wait) if wait is not None and not pd.isna(wait) else None
                except (ValueError, TypeError):
                    wait_val = None

                options.append({
                    "route_id": r_id,
                    "travel_time_min": tt_val,
                    "distance_km": dist_val,
                    "fare": fare_val,
                    "waiting_time_min": wait_val,
                })

            leg_options.append(options)

        combinations: List[Dict[str, Any]] = []
        for leg_combo in itertools.product(*leg_options):
            route_ids = [leg["route_id"] for leg in leg_combo]

            transfers = 0
            for k in range(len(route_ids) - 1):
                if route_ids[k] != route_ids[k + 1]:
                    transfers += 1

            total_travel_time = 0.0
            has_tt = True
            for leg in leg_combo:
                if leg["travel_time_min"] is not None:
                    total_travel_time += leg["travel_time_min"]
                else:
                    has_tt = False
                    break

            total_distance = 0.0
            has_dist = True
            for leg in leg_combo:
                if leg["distance_km"] is not None:
                    total_distance += leg["distance_km"]
                else:
                    has_dist = False
                    break

            total_fare = 0.0
            has_fare = True
            for leg in leg_combo:
                if leg["fare"] is not None:
                    total_fare += leg["fare"]
                else:
                    has_fare = False
                    break

            total_wait = 0.0
            has_wait = True
            for leg in leg_combo:
                if leg["waiting_time_min"] is not None:
                    total_wait += leg["waiting_time_min"]
                else:
                    has_wait = False
                    break

            combinations.append({
                "path": path,
                "transit_route_ids": route_ids,
                "travel_time_min": round(total_travel_time, 1) if has_tt else None,
                "fare": round(total_fare, 2) if has_fare else None,
                "waiting_time_min": round(total_wait, 1) if has_wait else None,
                "transfers": transfers,
                "walking_distance_km": None,
                "in_vehicle_distance_km": round(total_distance, 2) if has_dist else None,
            })

        return combinations

    def _build_waypoints_for_path(self, path: List[str]) -> Tuple[List[Dict[str, Any]], List[Tuple[float, float]]]:
        """Resolve coordinates for each waypoint in path and return waypoints and coordinate tuples."""
        waypoints = []
        coords = []
        for idx, node in enumerate(path):
            lat, lon, is_verified = self.loader.get_location_coordinates(node)
            stop_type = "origin" if idx == 0 else ("destination" if idx == len(path) - 1 else "intermediate")
            if lat is not None and lon is not None:
                coords.append((lat, lon))
            waypoints.append({
                "name": node,
                "latitude": lat,
                "longitude": lon,
                "is_verified": is_verified,
                "stop_type": stop_type,
            })
        return waypoints, coords

    def _build_stages_for_path(
        self, path: List[str], route_ids: List[str], total_time: Optional[float]
    ) -> List[Dict[str, Any]]:
        """Construct individual journey leg stages along path."""
        stages = []
        legs_count = max(1, len(path) - 1)
        per_leg_time = round(total_time / legs_count, 1) if total_time is not None else None

        for i in range(len(path) - 1):
            r_id = route_ids[i] if i < len(route_ids) else (route_ids[0] if route_ids else None)
            stages.append({
                "stage_number": i + 1,
                "from_stop": path[i],
                "to_stop": path[i + 1],
                "transit_route_id": r_id,
                "travel_time_min": per_leg_time,
                "distance_km": None,
                "service_type": "TRANSIT",
                "is_verified": True,
            })
        return stages


# Global singleton instance
route_generator = RouteGenerator()

