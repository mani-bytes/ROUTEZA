# ROUTEZA — Comprehensive Dataset Documentation & Empirical Audit

**Document Identifier:** `ROUTEZA-DOC-07`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  
**Audited Directory:** `backend/data/` and repository root  

---

## 1. Master Dataset Inventory

Every dataset in the ROUTEZA repository was audited directly through automated scripts (`inspect_coverage.py`, `inspect_stops_match.py`, `inspect_unique_stops.py`, and Pandas profiling). 

| Dataset Identifier | File Name | Records | Columns | Primary Entity | Provenance & Source | Real-World vs Estimated |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **DS-01** | `Madurai_Location_Master.csv` | 610 | 8 | Census Habitats & Towns | Census 2011 Administrative Atlas | **Real-World Empirical** |
| **DS-02** | `Madurai_Location_Access_Integrated.csv` | 610 | 14 | Village Transit Access | Spatial Join (Census 2011 + OSM) | **Calculated Spatial Metric** |
| **DS-03** | `Madurai_Locations_with_Nearby_Bus_Stops.csv` | 610 | 14 | Name-Matched Stops | Exact Entity Matching Analysis | **Calculated Spatial Metric** |
| **DS-04** | `Madurai_Bus_Stops.csv` | 169 | 10 | Public Bus Stops | OpenStreetMap & Ground Survey | **Real-World Empirical** |
| **DS-05** | `Madurai_Transit_Graph.graphml` | 30 nodes | 55 edges | Regional Network Graph | NetworkX MultiDiGraph (TNSTC) | **Empirical Graph Model** |
| **DS-06** | `Madurai_Transit_Graph_Edges.csv` | 55 | 23 | Transit Network Edges | TNSTC Regional Timetable Extracts | **Empirical Transit Edges** |
| **DS-07** | `Madurai_Transit_Route_Master_Connected.csv` | 26 | 8 | Transit Route Master | TNSTC Route Directory | **Empirical Transit Master** |
| **DS-08** | Root Candidate Demo CSVs | 3–6 | 7–12 | Prototype Test Routes | Output of `madurai_route_recommender.py` | **Synthesized Benchmark** |

---

## 2. Exhaustive Dataset Specifications

### 2.1 Dataset DS-01: `Madurai_Location_Master.csv`
- **Location:** `backend/data/Madurai_Location_Master.csv`
- **Total Records:** 610 (570 Rural Revenue Villages, 40 Urban Towns)
- **Null Values:** 0 across all 8 columns (100% complete)
- **Role in System:** Authoritative administrative registry of all settlements in Madurai district.

| Column Name | Data Type | Null Count | Description & Value Examples |
| :--- | :--- | :---: | :--- |
| `location_id` | String | 0 | Unique internal identifier (`L0001` through `L0610`) |
| `location_name` | String | 0 | Official Census name (e.g., `Melur (M)`, `Kidaripatti`, `Vadipatti (TP)`, `Madurai (M Corp.)`) |
| `location_type` | String | 0 | Classification: `VILLAGE` (570) or `TOWN` (40) |
| `state_code` | Integer | 0 | Census state code (`33` for Tamil Nadu) |
| `district_code` | Integer | 0 | Census district code (`623` for Madurai) |
| `subdistrict_code`| Integer | 0 | Taluk code (`5835` Melur, `5836` Madurai North/East, `5837` Vadipatti, `5838` Usilampatti, `5839` Peraiyur, `5840` Thirumangalam, `5841` Thiruparankundram) |
| `census_location_code`| Integer | 0 | Official Census 2011 habitation identifier (e.g., `640700`, `803738`) |
| `rural_urban` | String | 0 | Classification: `Rural` (570) or `Urban` (40) |

---

### 2.2 Dataset DS-02: `Madurai_Location_Access_Integrated.csv`
- **Location:** `backend/data/Madurai_Location_Access_Integrated.csv`
- **Total Records:** 610
- **Null Values:** 138 missing coordinates and distances (472 complete).
- **Role in System:** Evaluates walking and feeder distance from every Census settlement to the nearest public transit stop.

| Column Name | Data Type | Null Count | Description |
| :--- | :--- | :---: | :--- |
| `location_id` | String | 0 | Foreign key referencing `Madurai_Location_Master.csv` |
| `location_name` | String | 0 | Official settlement name |
| `location_type` | String | 0 | `VILLAGE` or `TOWN` |
| `rural_urban` | String | 0 | `Rural` or `Urban` |
| `latitude` | Float | 138 | GPS latitude in decimal degrees ($9.68^\circ\text{N} \le \text{lat} \le 10.25^\circ\text{N}$) |
| `longitude` | Float | 138 | GPS longitude in decimal degrees ($77.65^\circ\text{E} \le \text{lon} \le 78.45^\circ\text{E}$) |
| `nearest_1_stop_id`| String | 138 | Stop identifier of closest mapped bus stop in DS-04 |
| `nearest_1_stop_name`| String | 468 | Human-readable bus stop name (many OSM stops lack names) |
| `nearest_1_distance_km`| Float | 138 | Straight-line Haversine distance to nearest stop in km |
| `bus_stop_within_1km`| Integer | 0 | Binary flag: 1 if distance $\le 1.0\text{ km}$; 0 otherwise |
| `bus_stop_within_2km`| Integer | 0 | Binary flag: 1 if distance $\le 2.0\text{ km}$; 0 otherwise |
| `bus_stop_within_5km`| Integer | 0 | Binary flag: 1 if distance $\le 5.0\text{ km}$; 0 otherwise |
| `bus_stop_accessibility_status`| String | 0 | `HAS_NEARBY_STOP` (472) or `NO_NEARBY_STOP_WITHIN_5KM` (138) |
| `access_status_source`| String | 0 | Provenance: `CALCULATED_FROM_COORDINATES` |

---

### 2.3 Dataset DS-03: `Madurai_Locations_with_Nearby_Bus_Stops.csv`
- **Location:** `backend/data/Madurai_Locations_with_Nearby_Bus_Stops.csv`
- **Total Records:** 610
- **Role in System:** Precomputes exact name entity matches between Census village names and OpenStreetMap bus stop tags.

---

### 2.4 Dataset DS-04: `Madurai_Bus_Stops.csv`
- **Location:** `backend/data/Madurai_Bus_Stops.csv`
- **Total Records:** 169
- **Null Values:** 75 stops lack a formal `stop_name` in OSM. All 169 have complete GPS coordinates.
- **Role in System:** Physical transit boarding infrastructure coordinates across Madurai district.

| Column Name | Data Type | Null Count | Description |
| :--- | :--- | :---: | :--- |
| `stop_id` | String | 0 | Unique bus stop ID (`S0001` through `S0169`) |
| `stop_name` | String | 75 | Stop name (e.g. `Periyar Bus Stand`, `Arapalayam Bus Stand`, `Mattuthavani`) |
| `latitude` | Float | 0 | Verified GPS latitude in decimal degrees |
| `longitude` | Float | 0 | Verified GPS longitude in decimal degrees |
| `osm_id` | Integer | 0 | OpenStreetMap node identifier |
| `osm_type` | String | 0 | OpenStreetMap element type (`node`) |
| `highway` | String | 21 | OSM tag (`bus_stop`) |
| `public_transport`| String | 11 | OSM tag (`platform`, `stop_position`) |
| `source` | String | 0 | Data provenance (`OpenStreetMap`) |
| `source_tags` | String | 0 | Raw JSON/key-value string of OSM tags |

---

### 2.5 Dataset DS-05 & DS-06: `Madurai_Transit_Graph.graphml` & `Madurai_Transit_Graph_Edges.csv`
- **Location:** `backend/data/Madurai_Transit_Graph.graphml`, `backend/data/Madurai_Transit_Graph_Edges.csv`
- **Graph Statistics:** 30 Nodes, 55 Directed Edges.
- **Role in System:** Core topological model of inter-town bus corridors across Madurai and surrounding districts.

**30 Verified Regional Transit Hub Nodes:**
1. Madurai
2. Usilampatti
3. Thirumangalam
4. Melur
5. Vadipatti
6. Ezhumalai
7. Batlagundu
8. Nilakottai
9. Theni
10. Periyakulam
11. Chinnamanoor
12. Bodinayakanur
13. Cumbum
14. Dindigul
15. Oddanchatram
16. Sempatti
17. Palani
18. Kodaikanal
19. Poombarai
20. Oothu
21. Perumal Malai
22. Sivakasi
23. Rajapalayam
24. Sengottai
25. Tuticorin
26. Trichy
27. Thanjavur
28. Karaikudi
29. Sivaganga
30. Thodappanaickanur

**Edge Data Details (`Madurai_Transit_Graph_Edges.csv`):**
- Total rows: 55
- `travel_time_minutes`: Available on 46 edges; null on 9 edges.
- `estimated_road_distance_km`: Available on 46 edges; null on 9 edges.
- `fare`: Explicitly recorded as `NOT_VERIFIED` on all 55 edges.
- `waiting_time_minutes`: Explicitly recorded as `NOT_DEFINED` on all 55 edges.

---

### 2.6 Dataset DS-07: `Madurai_Transit_Route_Master_Connected.csv`
- **Location:** `backend/data/Madurai_Transit_Route_Master_Connected.csv`
- **Total Records:** 26
- **Null Values:** 9 null `intermediate_stops`, 22 null `departure_time`.
- **Role in System:** Official TNSTC route definitions connecting Madurai and surrounding taluk hubs.

---

## 3. Data Integrity & Scientific Disclosure

1. **The Missing Coordinate Disclosure:**
   In `Madurai_Location_Access_Integrated.csv`, **138 out of 610 Census locations** currently lack valid GPS coordinates in available open government records. ROUTEZA refuses to fabricate arbitrary coordinates. Instead, these 138 habitations are anchored to their Taluk centroids (`Melur`, `Vadipatti`, `Usilampatti`, `Peraiyur`, `Thirumangalam`, `Thiruparankundram`) and journeys are explicitly classified as `LEVEL 3: AI-GEOGRAPHIC ESTIMATE`.
2. **The Missing Fare & Waiting Time Disclosure:**
   Because mofussil rural bus services in Tamil Nadu do not publish open GTFS fare tables or headway schedules, fares are preserved as `NOT_VERIFIED` and waiting times as `NOT_DEFINED`. ROUTEZA's multi-criteria scoring algorithm renormalizes remaining available criteria dynamically rather than inventing false pricing.
3. **OSM Sparsity in Interior Hamlets:**
   The 169 bus stops represent major urban and highway bus stands. Interior village boardings are handled through composite straight-line access calculations to prevent misleading passengers.

