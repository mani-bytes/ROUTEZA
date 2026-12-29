# ROUTEZA — Comprehensive Dataset Documentation

**Project Title:** ROUTEZA: An AI-Assisted Multilingual Public Transport Route Recommendation and Tamil Signboard Translation System for Rural and Semi-Urban Tamil Nadu  
**Target Region:** Madurai District, Tamil Nadu, India  
**Audited Location:** `backend/data/` and project root  
**Verification Date:** October 2026  

---

## 1. Dataset Inventory & Summary

Every dataset in this repository was empirically inspected, checked for null values, and validated against actual schema headers:

| File Name | Record Count | Feature Count | Primary Entity | Provenance & Source |
| :--- | :---: | :---: | :--- | :--- |
| `Madurai_Location_Master.csv` | 610 | 8 | Census Habitats & Towns | Census 2011 District Census Handbook |
| `Madurai_Location_Access_Integrated.csv`| 610 | 14 | Village Transit Access | Spatial Join (Census 2011 + OSM) |
| `Madurai_Locations_with_Nearby_Bus_Stops.csv`| 610 | 14 | Exact Name Stop Matches | Exact Name Entity Match Evaluation |
| `Madurai_Bus_Stops.csv` | 169 | 10 | Mapped Public Bus Stops | OpenStreetMap & Field Survey |
| `Madurai_Transit_Graph.graphml` | 30 nodes | 55 edges | Regional Network Graph | NetworkX MultiDiGraph (TNSTC Corridors) |
| `Madurai_Transit_Graph_Edges.csv` | 55 | 23 | Transit Network Edges | TNSTC Regional Route Timetable Extracts |
| `Madurai_Transit_Route_Master_Connected.csv`| 26 | 8 | Bus Route Master Services | TNSTC Route Master Schedules |

---

## 2. Detailed Dataset Specifications

### 2.1 `Madurai_Location_Master.csv`
- **Total Records:** 610
- **Null Values:** 0 (100% complete)
- **Role:** Master administrative registry of all 610 Census settlements in Madurai district.

| Column Name | Data Type | Null Count | Description & Value Examples |
| :--- | :--- | :---: | :--- |
| `location_id` | String | 0 | Unique internal identifier (`L0001` to `L0610`) |
| `location_name` | String | 0 | Official Census name (e.g., `Melur (M)`, `Kidaripatti`, `Vadipatti (TP)`) |
| `location_type` | String | 0 | Administrative category: `VILLAGE` (570) or `TOWN` (40) |
| `state_code` | Integer | 0 | Census state identifier (`33` for Tamil Nadu) |
| `district_code` | Integer | 0 | Census district identifier (`623` for Madurai) |
| `subdistrict_code`| Integer | 0 | Taluk code: `5835` (Melur), `5836` (Madurai North/East), `5837` (Vadipatti), `5838` (Usilampatti), `5839` (Peraiyur), `5840` (Thirumangalam), `5841` (Thiruparankundram/South) |
| `census_location_code`| Integer | 0 | Official Census 2011 code (e.g., `640700`, `803738`) |
| `rural_urban` | String | 0 | Classification: `Rural` (570) or `Urban` (40) |

---

### 2.2 `Madurai_Location_Access_Integrated.csv`
- **Total Records:** 610
- **Null Values:** 138 locations have missing geographic coordinates (`latitude`, `longitude`, `nearest_1_stop_id`, `nearest_1_distance_km`).
- **Role:** Evaluates whether each village has direct or nearby access to public bus stops.

| Column Name | Data Type | Null Count | Description & Value Examples |
| :--- | :--- | :---: | :--- |
| `location_id` | String | 0 | Matches `Madurai_Location_Master.csv` |
| `location_name` | String | 0 | Settlement name |
| `location_type` | String | 0 | `VILLAGE` or `TOWN` |
| `rural_urban` | String | 0 | `Rural` or `Urban` |
| `latitude` | Float | 138 | GPS latitude coordinate in decimal degrees |
| `longitude` | Float | 138 | GPS longitude coordinate in decimal degrees |
| `nearest_1_stop_id`| String | 138 | Stop identifier of closest mapped bus stop |
| `nearest_1_stop_name`| String | 468 | Human-readable name of nearest bus stop (many OSM stops lack names) |
| `nearest_1_distance_km`| Float | 138 | Straight-line distance to nearest stop in km |
| `bus_stop_within_1km`| Integer | 0 | Flag (1 if $\le 1\text{ km}$, 0 otherwise) |
| `bus_stop_within_2km`| Integer | 0 | Flag (1 if $\le 2\text{ km}$, 0 otherwise) |
| `bus_stop_within_5km`| Integer | 0 | Flag (1 if $\le 5\text{ km}$, 0 otherwise) |
| `bus_stop_accessibility_status`| String | 0 | Status: `HAS_NEARBY_STOP` (472) or `NO_NEARBY_STOP_WITHIN_5KM` (138) |
| `access_status_source`| String | 0 | Verification source: `CALCULATED_FROM_COORDINATES` |

---

### 2.3 `Madurai_Bus_Stops.csv`
- **Total Records:** 169
- **Null Values:** 75 stops lack an official `stop_name` in OpenStreetMap (common for rural bus shelters). All 169 have complete GPS coordinates.
- **Role:** Physical transit stop infrastructure coordinates.

| Column Name | Data Type | Null Count | Description |
| :--- | :--- | :---: | :--- |
| `stop_id` | String | 0 | Unique bus stop identifier (`S0001` to `S0169`) |
| `stop_name` | String | 75 | Stop name (e.g. `Periyar Bus Stand`, `Arapalayam Bus Stand`, `Mattuthavani`) |
| `latitude` | Float | 0 | Latitude in decimal degrees |
| `longitude` | Float | 0 | Longitude in decimal degrees |
| `osm_id` | Integer | 0 | OpenStreetMap node identifier |
| `osm_type` | String | 0 | OSM element type (`node`) |
| `highway` | String | 21 | OSM highway tag (`bus_stop`) |
| `public_transport`| String | 11 | OSM public transport tag (`platform`, `stop_position`) |
| `source` | String | 0 | Data provenance (`OpenStreetMap`) |
| `source_tags` | String | 0 | Raw OSM key-value pairs |

---

### 2.4 `Madurai_Transit_Graph.graphml` & `Madurai_Transit_Graph_Edges.csv`
- **Total Nodes:** 30
- **Total Edges:** 55
- **Role:** Core directed transit graph for inter-town route search and transfer calculation.

**30 Regional Transit Nodes:**
Batlagundu, Bodinayakanur, Chinnamanoor, Cumbum, Dharapuram, Dindigul, Ezhumalai, Karaikudi, Kodaikanal, Madurai, Nilakottai, Oddanchatram, Oothu, Palani, Palladam, Periyakulam, Perumal Malai, Poombarai, Rajapalayam, Sempatti, Sengottai, Sivaganga, Sivakasi, Thanjavur, Theni, Thirumangalam, Thodappanaickanur, Trichy, Tuticorin, Usilampatti.

**Edge Data Details (`Madurai_Transit_Graph_Edges.csv`):**
- `travel_time_minutes`: Available on 46 edges; null on 9 edges.
- `estimated_road_distance_km`: Available on 46 edges; null on 9 edges.
- `fare`: Explicitly marked `NOT_VERIFIED` on all 55 edges.
- `waiting_time_minutes`: Explicitly marked `NOT_DEFINED` on all 55 edges.
- `walking_distance_km`: Explicitly marked `USE_LOCATION_ACCESSIBILITY_DATA`.

---

### 2.5 `Madurai_Transit_Route_Master_Connected.csv`
- **Total Records:** 26
- **Null Values:** 9 null `intermediate_stops`, 22 null `departure_time`.
- **Role:** Official TNSTC route definitions connecting Madurai and surrounding taluk hubs.

---

## 3. Data Integrity & Research Limitations

1. **Missing Coordinate Policy:** 138 of 610 Census locations currently lack valid GPS coordinates in available open government Census datasets. The system **never fabricates coordinates**. Instead, it bounds these habitations to their Taluk centroid anchors and displays a clear uncertainty warning.
2. **Missing Fares & Timetables:** Because rural mofussil bus services in Tamil Nadu do not publish real-time GTFS feeds or digitized fare matrices, fares are documented as `NOT_VERIFIED` and waiting times as `NOT_DEFINED`. Algorithms renormalize remaining available criteria rather than inventing false pricing.
3. **OSM Sparsity in Interior Villages:** Mapped bus stops (169 stops) represent major urban hubs, taluk bus stands, and primary highway shelters. Unmapped village boardings are handled through composite straight-line access calculations.
