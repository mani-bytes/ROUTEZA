import difflib
import math
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import networkx as nx
import pandas as pd

from app.config import settings


# Geographic coordinates of validated transit graph hubs in the regional network
GRAPH_HUB_COORDINATES: Dict[str, Tuple[float, float]] = {
    "Madurai": (9.9252, 78.1198),
    "Usilampatti": (9.9698, 77.7963),
    "Thirumangalam": (9.8241, 77.9863),
    "Ezhumalai": (9.8450, 77.7470),
    "Batlagundu": (10.1578, 77.7600),
    "Nilakottai": (10.1636, 77.8596),
    "Theni": (10.0104, 77.4768),
    "Periyakulam": (10.1197, 77.5459),
    "Chinnamanoor": (9.8390, 77.3820),
    "Bodinayakanur": (10.0125, 77.3508),
    "Cumbum": (9.7344, 77.2811),
    "Dindigul": (10.3673, 77.9803),
    "Oddanchatram": (10.4833, 77.7500),
    "Sempatti": (10.2500, 77.8500),
    "Palani": (10.4500, 77.5200),
    "Kodaikanal": (10.2381, 77.4892),
    "Poombarai": (10.2536, 77.4069),
    "Oothu": (10.2117, 77.6256),
    "Perumal Malai": (10.2458, 77.5503),
    "Sivakasi": (9.4533, 77.7946),
    "Rajapalayam": (9.4532, 77.5539),
    "Sengottai": (8.9833, 77.2500),
    "Tuticorin": (8.7642, 78.1348),
    "Trichy": (10.7905, 78.7047),
    "Thanjavur": (10.7870, 79.1378),
    "Karaikudi": (10.0735, 78.7732),
    "Sivaganga": (9.8433, 78.4809),
    "Palladam": (11.0044, 77.2797),
    "Dharapuram": (10.7300, 77.5300),
    "Thodappanaickanur": (9.9800, 77.7400),
    "Krishnan Kovil": (9.5843, 77.6744),
    "Srivilliputhur": (9.5090, 77.6322),
    "T.Kallupatti": (9.7333, 77.8000),
}

# Taluk / Subdistrict centroids computed from locations with valid coordinates in Madurai district
SUBDISTRICT_CENTROIDS: Dict[int, Tuple[float, float]] = {
    5835: (10.0718, 78.3383),  # Melur taluk
    5836: (9.9750, 78.1805),   # Madurai North / East taluk
    5837: (10.0472, 78.0418),  # Vadipatti taluk
    5838: (9.9617, 77.8433),   # Usilampatti taluk
    5839: (9.7714, 77.7904),   # Peraiyur / Sedapatti taluk
    5840: (9.7863, 77.9796),   # Thirumangalam taluk
    5841: (9.8684, 78.0853),   # Thiruparankundram / Madurai South taluk
}

# Known coordinates for prominent towns & town panchayats in Madurai district
KNOWN_TOWN_COORDINATES: Dict[str, Tuple[float, float]] = {
    "vadipatti": (10.0583, 77.9628),
    "vadipatti (tp)": (10.0583, 77.9628),
    "sholavandan": (10.0232, 77.9625),
    "sholavandan (tp)": (10.0232, 77.9625),
    "alanganallur": (10.0436, 78.0934),
    "alanganallur (tp)": (10.0436, 78.0934),
    "palamedu": (10.1087, 78.1189),
    "palamedu (tp)": (10.1087, 78.1189),
    "paravai": (9.9678, 78.0776),
    "paravai (tp)": (9.9678, 78.0776),
    "vilangudi": (9.9547, 78.0924),
    "vilangudi (tp)": (9.9547, 78.0924),
    "anaiyur": (9.9634, 78.1256),
    "anaiyur (tp)": (9.9634, 78.1256),
    "harveypatti": (9.8789, 78.0645),
    "thirunagar": (9.8745, 78.0712),
    "thirupparankundram": (9.8794, 78.0715),
    "avaniapuram": (9.8824, 78.1198),
    "kalligudi": (9.6833, 77.9667),
    "t.kallupatti": (9.7333, 77.8000),
    "krishnan kovil": (9.5843, 77.6744),
    "krishnankoil": (9.5843, 77.6744),
    "krishnan koil": (9.5843, 77.6744),
    "srivilliputhur": (9.5090, 77.6322),
    "periyar": (9.9178, 78.1147),
    "periyar bus stand": (9.9178, 78.1147),
    "mattuthavani": (9.9482, 78.1569),
    "mattuthavani bus stand": (9.9482, 78.1569),
    "arapalayam": (9.9328, 78.1064),
    "arapalayam bus stand": (9.9328, 78.1064),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two points in kilometers."""
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


class DataLoader:
    """Service to load, unify, and cache Madurai transit data, Census locations, and accessibility."""

    REQUIRED_FILES = [
        "Madurai_Transit_Graph_Edges.csv",
        "Madurai_Transit_Route_Master_Connected.csv",
        "Madurai_Location_Access_Integrated.csv",
        "Madurai_Transit_Graph.graphml",
        "Madurai_Location_Master.csv",
        "Madurai_Bus_Stops.csv",
    ]

    # Direct mappings between Census towns/villages and transit graph hubs
    DIRECT_GRAPH_MAPPINGS: Dict[str, str] = {
        "madurai (m corp.)": "Madurai",
        "madurai": "Madurai",
        "usilampatti (m)": "Usilampatti",
        "usilampatti": "Usilampatti",
        "thirumangalam (m)": "Thirumangalam",
        "thirumangalam": "Thirumangalam",
        "elumalai (tp)": "Ezhumalai",
        "ezhumalai": "Ezhumalai",
        "krishnan kovil": "Krishnan Kovil",
        "krishnankoil": "Krishnan Kovil",
        "krishnan koil": "Krishnan Kovil",
        "srivilliputhur": "Srivilliputhur",
        "t.kallupatti": "T.Kallupatti",
        "kallupatti": "T.Kallupatti",
        "periyar": "Madurai",
        "periyar bus stand": "Madurai",
        "mattuthavani": "Madurai",
        "mattuthavani bus stand": "Madurai",
        "arapalayam": "Madurai",
        "arapalayam bus stand": "Madurai",
    }

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = Path(data_dir or settings.DATA_DIR)
        self.graph: Optional[nx.MultiDiGraph] = None
        self.edges_df: Optional[pd.DataFrame] = None
        self.routes_df: Optional[pd.DataFrame] = None
        self.locations_access_df: Optional[pd.DataFrame] = None
        self.location_master_df: Optional[pd.DataFrame] = None
        self.bus_stops_df: Optional[pd.DataFrame] = None

        # Transit network structures
        self.graph_nodes: List[str] = []
        self.edge_lookup: Dict[Tuple[str, str, str], Dict[str, Any]] = {}

        # Unified Census locations layer (all 610 locations)
        self.census_locations: Dict[str, Dict[str, Any]] = {}
        self.census_locations_list: List[Dict[str, Any]] = []
        self.name_to_loc_id: Dict[str, str] = {}
        self.bus_stops_list: List[Dict[str, Any]] = []

        self.is_loaded: bool = False

    @property
    def locations(self) -> List[str]:
        """Return all 610 Census location names sorted alphabetically."""
        if not self.is_loaded:
            self.load()
        return [loc["location_name"] for loc in self.census_locations_list]

    def load(self) -> None:
        """Verify required files and load graph, Census master, and tabular data into memory."""
        # 1. Verify existence of all required files
        for filename in self.REQUIRED_FILES:
            file_path = self.data_dir / filename
            if not file_path.is_file():
                raise FileNotFoundError(f"Required data file not found: {filename}")

        # 2. Load NetworkX transit graph
        graphml_path = self.data_dir / "Madurai_Transit_Graph.graphml"
        self.graph = nx.read_graphml(str(graphml_path))
        self.graph_nodes = sorted(list(self.graph.nodes()))

        # 3. Load CSV datasets
        self.edges_df = pd.read_csv(self.data_dir / "Madurai_Transit_Graph_Edges.csv")
        self.routes_df = pd.read_csv(self.data_dir / "Madurai_Transit_Route_Master_Connected.csv")
        self.locations_access_df = pd.read_csv(self.data_dir / "Madurai_Location_Access_Integrated.csv")
        self.location_master_df = pd.read_csv(self.data_dir / "Madurai_Location_Master.csv")
        self.bus_stops_df = pd.read_csv(self.data_dir / "Madurai_Bus_Stops.csv")

        # 4. Build edge lookup
        self.edge_lookup = {}
        for _, row in self.edges_df.iterrows():
            u = str(row["from_stop"]).strip()
            v = str(row["to_stop"]).strip()
            r_id = str(row["route_id"]).strip()
            self.edge_lookup[(u, v, r_id)] = row.to_dict()

        # 5. Build bus stops list
        self.bus_stops_list = []
        for _, row in self.bus_stops_df.iterrows():
            lat = float(row["latitude"]) if pd.notna(row["latitude"]) else None
            lon = float(row["longitude"]) if pd.notna(row["longitude"]) else None
            self.bus_stops_list.append({
                "stop_id": str(row["stop_id"]),
                "stop_name": str(row["stop_name"]) if pd.notna(row["stop_name"]) else "Bus Stop",
                "latitude": lat,
                "longitude": lon,
            })

        # 6. Build unified 610 Census locations layer
        self._build_unified_locations()

        self.is_loaded = True

    def _build_unified_locations(self) -> None:
        """Merge Census location master with accessibility data to create unified location records."""
        master_dict = {row["location_id"]: row.to_dict() for _, row in self.location_master_df.iterrows()}

        self.census_locations = {}
        self.name_to_loc_id = {}

        for _, row in self.locations_access_df.iterrows():
            loc_id = str(row["location_id"]).strip()
            loc_name = str(row["location_name"]).strip()
            loc_type = str(row["location_type"]).strip().upper()
            rural_urban = str(row["rural_urban"]).strip()

            master_row = master_dict.get(loc_id, {})
            lat = float(row["latitude"]) if pd.notna(row["latitude"]) else None
            lon = float(row["longitude"]) if pd.notna(row["longitude"]) else None

            # Calculate accessibility details
            access_detail = self._compute_location_accessibility(loc_name, loc_type, lat, lon, row)

            record = {
                "location_id": loc_id,
                "location_name": loc_name,
                "location_type": loc_type,
                "rural_urban": rural_urban,
                "state_code": master_row.get("state_code"),
                "district_code": master_row.get("district_code"),
                "subdistrict_code": master_row.get("subdistrict_code"),
                "census_location_code": master_row.get("census_location_code"),
                "latitude": lat,
                "longitude": lon,
                "access_status": access_detail["status"],
                "nearest_stop_name": access_detail["access_point"],
                "access_distance_km": access_detail["distance_km"],
                "distance_type": access_detail["distance_type"],
                "transit_hub": access_detail["transit_hub"],
                "candidate_access_points": access_detail["candidate_access_points"],
                "access_message": access_detail["message"],
            }

            self.census_locations[loc_id] = record
            self.name_to_loc_id[loc_name.lower()] = loc_id

        # Also register normalized variants without qualifiers (e.g. "Melur" for "Melur (M)")
        for loc_id, rec in self.census_locations.items():
            raw_name = rec["location_name"]
            simplified = self._simplify_name(raw_name)
            if simplified and simplified != raw_name.lower() and simplified not in self.name_to_loc_id:
                self.name_to_loc_id[simplified] = loc_id

        self.census_locations_list = sorted(
            list(self.census_locations.values()),
            key=lambda x: x["location_name"]
        )

    def _simplify_name(self, name: str) -> str:
        """Strip administrative suffixes like (M), (TP), (CT), (M Corp.) for easy searching."""
        s = name.lower()
        for suffix in [" (m corp.)", " (m + og)", " (m)", " (tp)", " (ct)", " r.f"]:
            s = s.replace(suffix, "")
        return s.strip()

    def _compute_location_accessibility(
        self,
        loc_name: str,
        loc_type: str,
        lat: Optional[float],
        lon: Optional[float],
        access_row: pd.Series
    ) -> Dict[str, Any]:
        """Compute accessibility status and candidate transit access points for a Census location."""
        low_name = loc_name.lower()

        # Check DIRECT_ACCESS mapping
        direct_hub = self.DIRECT_GRAPH_MAPPINGS.get(low_name) or self.DIRECT_GRAPH_MAPPINGS.get(self._simplify_name(loc_name))
        if direct_hub and direct_hub in self.graph_nodes:
            return {
                "status": "DIRECT_ACCESS",
                "access_point": direct_hub,
                "distance_km": 0.0,
                "distance_type": "DIRECT",
                "transit_hub": direct_hub,
                "candidate_access_points": [
                    {"name": direct_hub, "distance_km": 0.0, "distance_type": "DIRECT", "stop_id": None}
                ],
                "message": f"Direct validated transit hub associated with {loc_name}.",
            }

        # Check if coordinates are missing
        if lat is None or lon is None:
            return {
                "status": "UNRESOLVED",
                "access_point": None,
                "distance_km": None,
                "distance_type": None,
                "transit_hub": None,
                "candidate_access_points": [],
                "message": "Required geographic coordinates are unavailable in the Census dataset.",
            }

        # Find nearest transit graph hub by distance
        nearest_hub, _ = self._find_nearest_graph_hub(lat, lon)

        # Retrieve multiple nearby bus stops within 5 km threshold
        candidate_stops = []
        for stop in self.bus_stops_list:
            if stop["latitude"] is not None and stop["longitude"] is not None:
                d = haversine_km(lat, lon, stop["latitude"], stop["longitude"])
                if d <= 5.0:
                    candidate_stops.append({
                        "name": stop["stop_name"] if stop["stop_name"] != "nan" else f"Bus Stop ({stop['stop_id']})",
                        "distance_km": round(d, 2),
                        "distance_type": "STRAIGHT_LINE",
                        "stop_id": stop["stop_id"],
                    })

        candidate_stops.sort(key=lambda x: x["distance_km"])
        top_candidates = candidate_stops[:3]

        # Use nearest stop from integrated dataset or candidate stops
        raw_dist = access_row.get("nearest_1_distance_km")
        try:
            nearest_d = float(raw_dist) if pd.notna(raw_dist) else None
        except (ValueError, TypeError):
            nearest_d = None

        if nearest_d is not None and nearest_d <= 5.0:
            primary_stop_name = access_row.get("nearest_1_stop_name")
            if pd.isna(primary_stop_name) or str(primary_stop_name).strip() == "" or str(primary_stop_name) == "nan":
                primary_stop_name = f"Validated Bus Stop ({access_row.get('nearest_1_stop_id')})"

            return {
                "status": "NEARBY_ACCESS",
                "access_point": str(primary_stop_name),
                "distance_km": round(nearest_d, 2),
                "distance_type": "STRAIGHT_LINE",
                "transit_hub": nearest_hub,
                "candidate_access_points": top_candidates,
                "message": f"Transit access point available within {round(nearest_d, 2)} km straight-line distance.",
            }
        else:
            dist_val = round(nearest_d, 2) if nearest_d is not None else None
            return {
                "status": "NO_ACCESS_FOUND",
                "access_point": None,
                "distance_km": dist_val,
                "distance_type": "STRAIGHT_LINE" if dist_val is not None else None,
                "transit_hub": None,
                "candidate_access_points": [],
                "message": f"No validated transit access point was found within the 5 km threshold (nearest is {dist_val} km away).",
            }

    def get_location_coordinates(self, name_or_rec: Any) -> Tuple[Optional[float], Optional[float], bool]:
        """Resolve strict geographic coordinates without fabricating fallback values.
        
        Returns:
            Tuple of (latitude, longitude, is_verified). If coordinates cannot be verified,
            returns (None, None, False).
        """
        if not self.is_loaded:
            self.load()

        if isinstance(name_or_rec, dict):
            lat = name_or_rec.get("latitude")
            lon = name_or_rec.get("longitude")
            if lat is not None and lon is not None:
                return float(lat), float(lon), True
            name = name_or_rec.get("location_name") or name_or_rec.get("name", "")
        else:
            name = str(name_or_rec)

        name_clean = name.strip()
        name_low = name_clean.lower()
        sim_name = self._simplify_name(name_clean)

        # Check graph hubs
        if name_clean in GRAPH_HUB_COORDINATES:
            c = GRAPH_HUB_COORDINATES[name_clean]
            return c[0], c[1], True
        for hub_name, c in GRAPH_HUB_COORDINATES.items():
            if hub_name.lower() == name_low:
                return c[0], c[1], True

        # Check known towns
        if name_low in KNOWN_TOWN_COORDINATES:
            c = KNOWN_TOWN_COORDINATES[name_low]
            return c[0], c[1], True
        if sim_name in KNOWN_TOWN_COORDINATES:
            c = KNOWN_TOWN_COORDINATES[sim_name]
            return c[0], c[1], True

        # Check census locations
        rec = self.resolve_location(name_clean)
        if rec:
            lat = rec.get("latitude")
            lon = rec.get("longitude")
            if lat is not None and lon is not None:
                return float(lat), float(lon), True

        # Check bus stops
        for stop in self.bus_stops_list:
            if stop["stop_name"].lower() == name_low or stop["stop_name"].lower() == sim_name:
                if stop["latitude"] is not None and stop["longitude"] is not None:
                    return float(stop["latitude"]), float(stop["longitude"]), True

        return None, None, False

    def get_geographic_anchor(self, loc_rec: Dict[str, Any]) -> Tuple[Optional[float], Optional[float], str]:
        """Resolve effective geographic coordinates (lat, lon) and resolution source.
        
        1. Exact Census GPS coordinates (if present)
        2. Known town coordinates (for town panchayats/municipalities)
        3. Transit graph hub coordinates
        4. Taluk / Subdistrict centroid (if subdistrict code present)
        Never fabricates arbitrary coordinates if location is truly unresolved.
        """
        lat = loc_rec.get("latitude")
        lon = loc_rec.get("longitude")
        if lat is not None and lon is not None:
            return float(lat), float(lon), "CENSUS_GPS"

        name_low = str(loc_rec.get("location_name", "")).strip().lower()
        sim_name = self._simplify_name(name_low)

        if name_low in KNOWN_TOWN_COORDINATES:
            c = KNOWN_TOWN_COORDINATES[name_low]
            return c[0], c[1], "KNOWN_TOWN_COORDINATE"
        if sim_name in KNOWN_TOWN_COORDINATES:
            c = KNOWN_TOWN_COORDINATES[sim_name]
            return c[0], c[1], "KNOWN_TOWN_COORDINATE"

        for hub_name, c in GRAPH_HUB_COORDINATES.items():
            if hub_name.lower() == name_low or hub_name.lower() == sim_name:
                return c[0], c[1], "GRAPH_HUB_COORDINATE"

        subdist = loc_rec.get("subdistrict_code")
        try:
            subdist_code = int(subdist) if subdist is not None else None
        except (ValueError, TypeError):
            subdist_code = None

        if subdist_code and subdist_code in SUBDISTRICT_CENTROIDS:
            c = SUBDISTRICT_CENTROIDS[subdist_code]
            return c[0], c[1], "TALUK_CENTROID_ANCHOR"

        return None, None, "UNRESOLVED_MISSING_COORDINATES"

    def fetch_road_geometry(self, points: List[Tuple[float, float]]) -> List[List[float]]:
        """Fetch road routing polyline from OSRM for validated coordinates.
        
        Falls back to straight-line waypoint connections if OSRM is offline or times out.
        Points must be a list of (lat, lon) tuples.
        """
        if len(points) < 2:
            return [[p[0], p[1]] for p in points]

        # Prepare coordinate string for OSRM: lon,lat;lon,lat;...
        coord_str = ";".join([f"{p[1]:.5f},{p[0]:.5f}" for p in points])
        url = f"http://router.project-osrm.org/route/v1/driving/{coord_str}?overview=full&geometries=geojson"

        try:
            import httpx
            with httpx.Client(timeout=3.0) as client:
                res = client.get(url)
                if res.status_code == 200:
                    data = res.json()
                    routes = data.get("routes", [])
                    if routes and "geometry" in routes[0] and "coordinates" in routes[0]["geometry"]:
                        # OSRM returns [lon, lat], convert to [lat, lon] for Leaflet
                        geojson_coords = routes[0]["geometry"]["coordinates"]
                        return [[c[1], c[0]] for c in geojson_coords]
        except Exception:
            pass

        # Fallback to direct polyline between points
        return [[p[0], p[1]] for p in points]

    def _find_nearest_graph_hub(self, lat: float, lon: float) -> Tuple[str, float]:
        """Find the nearest transit graph hub in the network from given coordinates."""
        best_hub = "Madurai"
        min_dist = float("inf")
        for hub, (h_lat, h_lon) in GRAPH_HUB_COORDINATES.items():
            if hub in self.graph_nodes:
                d = haversine_km(lat, lon, h_lat, h_lon)
                if d < min_dist:
                    min_dist = d
                    best_hub = hub
        return best_hub, round(min_dist, 2)

    def search_locations(self, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search all 610 Census locations by exact, prefix, partial, or spelling-friendly match."""
        if not self.is_loaded:
            self.load()

        if not query or not query.strip():
            return self.census_locations_list[:limit]

        q = query.strip().lower()
        exact_matches = []
        prefix_matches = []
        contains_matches = []
        fuzzy_matches = []
        seen_ids = set()

        # Check prominent regional transit nodes & terminals (e.g. Krishnan Kovil, Periyar, Srivilliputhur)
        for hub_key, hub_val in self.DIRECT_GRAPH_MAPPINGS.items():
            h_low = hub_key.lower()
            h_id = f"HUB-{hub_val}"
            if h_id not in seen_ids:
                coords = GRAPH_HUB_COORDINATES.get(hub_val, (9.9252, 78.1198))
                hub_rec = {
                    "location_id": h_id,
                    "location_name": hub_val,
                    "location_type": "TOWN",
                    "rural_urban": "Urban",
                    "latitude": coords[0],
                    "longitude": coords[1],
                    "access_status": "DIRECT_ACCESS",
                    "nearest_stop_name": hub_val,
                    "access_distance_km": 0.0,
                }
                if h_low == q or hub_val.lower() == q:
                    exact_matches.insert(0, hub_rec)
                    seen_ids.add(h_id)
                elif h_low.startswith(q) or hub_val.lower().startswith(q):
                    prefix_matches.insert(0, hub_rec)
                    seen_ids.add(h_id)
                elif q in h_low or q in hub_val.lower():
                    contains_matches.insert(0, hub_rec)
                    seen_ids.add(h_id)

        for loc in self.census_locations_list:
            loc_id = loc["location_id"]
            name_low = loc["location_name"].lower()
            loc_id_low = loc_id.lower()
            simplified = self._simplify_name(loc["location_name"])

            if name_low == q or simplified == q or loc_id_low == q:
                exact_matches.append(loc)
                seen_ids.add(loc_id)
            elif name_low.startswith(q) or simplified.startswith(q):
                prefix_matches.append(loc)
                seen_ids.add(loc_id)
            elif q in name_low or q in simplified:
                contains_matches.append(loc)
                seen_ids.add(loc_id)

        # Spelling-friendly and fuzzy matching for queries of length >= 3
        if len(q) >= 3:
            for loc in self.census_locations_list:
                loc_id = loc["location_id"]
                if loc_id in seen_ids:
                    continue
                simplified = self._simplify_name(loc["location_name"])

                # Check shared prefix length
                common_prefix_len = 0
                while common_prefix_len < min(len(q), len(simplified)) and q[common_prefix_len] == simplified[common_prefix_len]:
                    common_prefix_len += 1

                ratio = difflib.SequenceMatcher(None, q, simplified).ratio()

                # Check word tokens
                word_match = False
                for word in simplified.split():
                    if difflib.SequenceMatcher(None, q, word).ratio() >= 0.7 or (len(q) >= 4 and len(word) >= 4 and word.startswith(q[:4])):
                        word_match = True
                        break

                if common_prefix_len >= 4 or ratio >= 0.65 or word_match:
                    match_score = max(ratio, common_prefix_len / max(len(q), 1))
                    fuzzy_matches.append((match_score, loc))
                    seen_ids.add(loc_id)

            fuzzy_matches.sort(key=lambda x: x[0], reverse=True)

        combined = exact_matches + prefix_matches + contains_matches + [m[1] for m in fuzzy_matches]
        return combined[:limit]

    def resolve_location(self, name_or_id: str) -> Optional[Dict[str, Any]]:
        """Resolve a user-provided string to a canonical Census location record."""
        if not self.is_loaded:
            self.load()

        if not name_or_id or not isinstance(name_or_id, str):
            return None

        cleaned = name_or_id.strip()
        cleaned_low = cleaned.lower()

        # 1. Lookup by location_id (e.g. L0037)
        if cleaned.upper() in self.census_locations:
            return self.census_locations[cleaned.upper()]

        # 2. Exact match in name map
        if cleaned_low in self.name_to_loc_id:
            loc_id = self.name_to_loc_id[cleaned_low]
            return self.census_locations[loc_id]

        # 3. Check simplified name
        simplified = self._simplify_name(cleaned)
        if simplified in self.name_to_loc_id:
            loc_id = self.name_to_loc_id[simplified]
            return self.census_locations[loc_id]

        # 3.8. Check direct transit graph mappings (e.g. "Krishnan Kovil", "Periyar Bus Stand", "Srivilliputhur")
        if cleaned_low in self.DIRECT_GRAPH_MAPPINGS:
            mapped_hub = self.DIRECT_GRAPH_MAPPINGS[cleaned_low]
            coords = GRAPH_HUB_COORDINATES.get(mapped_hub) or KNOWN_TOWN_COORDINATES.get(cleaned_low, (9.9252, 78.1198))
            return {
                "location_id": f"HUB-{mapped_hub}",
                "location_name": mapped_hub,
                "location_type": "TOWN",
                "rural_urban": "Urban",
                "latitude": coords[0],
                "longitude": coords[1],
                "access_status": "DIRECT_ACCESS",
                "nearest_stop_name": mapped_hub,
                "access_distance_km": 0.0,
                "distance_type": "DIRECT",
                "transit_hub": mapped_hub,
                "candidate_access_points": [
                    {"name": mapped_hub, "distance_km": 0.0, "distance_type": "DIRECT", "stop_id": None}
                ],
                "access_message": f"Regional transit corridor node: {mapped_hub}",
            }

        # 4. Check direct transit graph node name (e.g. "Batlagundu", "Theni")
        for node in self.graph_nodes:
            if node.lower() == cleaned_low:
                # Return virtual direct hub record
                return {
                    "location_id": f"HUB-{node}",
                    "location_name": node,
                    "location_type": "TOWN",
                    "rural_urban": "Urban",
                    "latitude": GRAPH_HUB_COORDINATES.get(node, (None, None))[0],
                    "longitude": GRAPH_HUB_COORDINATES.get(node, (None, None))[1],
                    "access_status": "DIRECT_ACCESS",
                    "nearest_stop_name": node,
                    "access_distance_km": 0.0,
                    "distance_type": "DIRECT",
                    "transit_hub": node,
                    "candidate_access_points": [
                        {"name": node, "distance_km": 0.0, "distance_type": "DIRECT", "stop_id": None}
                    ],
                    "access_message": f"Direct transit graph node: {node}",
                }

        # 5. Fallback prefix/substring match if user typed a partial name
        matches = self.search_locations(cleaned, limit=1)
        if matches:
            return matches[0]

        return None

    def get_coverage_stats(self) -> Dict[str, int]:
        """Compute real calculated coverage statistics across all 610 Census locations."""
        if not self.is_loaded:
            self.load()

        total = len(self.census_locations)
        villages = sum(1 for l in self.census_locations.values() if l["location_type"] == "VILLAGE")
        towns = sum(1 for l in self.census_locations.values() if l["location_type"] == "TOWN")
        coords_count = sum(1 for l in self.census_locations.values() if l["latitude"] is not None)

        direct = sum(1 for l in self.census_locations.values() if l["access_status"] == "DIRECT_ACCESS")
        nearby = sum(1 for l in self.census_locations.values() if l["access_status"] == "NEARBY_ACCESS")
        no_access = sum(1 for l in self.census_locations.values() if l["access_status"] == "NO_ACCESS_FOUND")
        unresolved = sum(1 for l in self.census_locations.values() if l["access_status"] == "UNRESOLVED")

        return {
            "total_locations": total,
            "villages": villages,
            "towns": towns,
            "locations_with_coordinates": coords_count,
            "locations_with_direct_access": direct,
            "locations_with_nearby_access": nearby,
            "locations_without_access": no_access,
            "unresolved_locations": unresolved,
        }


# Global singleton instance
data_loader = DataLoader()
