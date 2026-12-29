# ROUTEZA — Comprehensive Project Overview

**Document Identifier:** `ROUTEZA-DOC-01`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  
**Target Beneficiaries:** Rural villagers, agricultural commuters, students, non-Tamil speaking travellers, and interstate visitors  
**Repository Branch / Audit Status:** Production-Ready Architecture (Validated against Census 2011, OSM, and TNSTC network data)

---

## 1. Executive Summary

**ROUTEZA** is a full-stack, geospatial transit recommendation and computer-vision platform designed specifically to resolve public transportation accessibility and linguistic navigation barriers in rural and semi-urban Tamil Nadu.

While commercial navigation platforms (such as Google Maps) excel in metropolitan cities with standardized road networks and metro rail feeds, they fail significantly in rural Indian settings. In non-metropolitan districts like Madurai, public bus transit operated by the Tamil Nadu State Transport Corporation (TNSTC) and private stage carriages lacks General Transit Feed Specification (GTFS) data, digitized timetable feeds, and formal bus stop coordinates for interior hamlets. Furthermore, destination signboards on rural buses are predominantly handwritten or painted in Tamil script, creating severe accessibility barriers for non-Tamil speakers, interstate migrant workers, and tourists.

ROUTEZA bridges these interconnected transit and language divides through a two-tiered platform:
1. **Multi-Criteria Rural Transit Navigation Engine:** Connects all **610 Census locations** (570 rural revenue villages, 40 urban towns) in Madurai district using a directed transit network graph (30 regional hubs, 55 verified edges), multi-criteria preference optimization (Fastest, Cheapest, Least Waiting, Fewest Transfers, Balanced), composite rural feeder assembly, and controlled AI/Geographic road corridor fallback.
2. **Multilingual Tamil Bus Destination Signboard OCR & Translation Engine:** A camera-based computer vision workflow powered by Google Gemini multimodal vision with human-in-the-loop review, translating Tamil signboards into five major Indian languages (English, Malayalam, Telugu, Kannada, Hindi) while strictly preserving bus route numbers, and evaluating whether the approaching bus serves the commuter's planned itinerary.

---

## 2. Background and Context

Public road passenger transportation is the economic backbone of Tamil Nadu, providing mobility to millions of daily passengers. The state boasts one of India's most extensive state-run bus operations, managed under regional divisions of the Tamil Nadu State Transport Corporation (TNSTC - Madurai, Coimbatore, Kumbakonam, Salem, Tirunelveli, Villupuram) and the State Express Transport Corporation (SETC).

In Madurai district—a pivotal commercial, educational, and cultural hub in southern Tamil Nadu—thousands of commuters travel daily between rural agricultural revenue villages (such as Kidaripatti, Poolampatti, Melavalavu) and major urban markets or taluk headquarters (such as Madurai Central, Melur, Usilampatti, Vadipatti, Thirumangalam). 

Despite this high passenger volume:
- **Informal Infrastructure:** Over 90% of rural bus stops are informal request stops, village banyan tree junctions, or unmapped shelters.
- **Language Barriers:** Bus destination boards are displayed exclusively in Tamil script. A commuter from Kerala, Andhra Pradesh, Karnataka, or northern India, or an international tourist visiting the Meenakshi Sundareswarar Temple complex, cannot independently determine whether a bus heading toward *"உசிலம்பட்டி"* (Usilampatti) or *"திருமங்கலம்"* (Thirumangalam) will halt at their desired stop.
- **Data Scarcity:** Rural mofussil buses operate without GPS transponders connected to public APIs, making real-time live bus tracking absent in the open domain.

ROUTEZA was conceptualized and developed to address these precise ground realities through software engineering, geospatial analysis, and applied artificial intelligence.

---

## 3. Problem Statement

### 3.1 Core Problem Description
Commuters traveling through rural and semi-urban regions of Madurai district face severe uncertainty when planning and executing public transit journeys:
1. **Unmapped Rural Transit Networks:** Open mapping providers do not index transit schedules or feeder paths connecting remote revenue villages to taluk bus stands.
2. **Multi-Criteria Decision Dilemma:** Travelers have conflicting travel constraints—some prioritize minimal travel time, others need to minimize bus transfers, and students or rural workers need the lowest fares or shortest walking distances. No unified multi-criteria decision tool exists for Tamil Nadu district networks.
3. **Severe Script Inaccessibility:** Non-Tamil literate commuters cannot read bus boards, leading to missed buses, boarding wrong vehicles, and constant anxiety at chaotic bus stands.
4. **Data Sparsity and Uncertainty:** Where transport data is incomplete, existing mapping tools simply state *"No transit route found"* or hallucinate unrealistic direct taxi driving paths that do not reflect public bus corridors.

---

## 4. Existing System Analysis

### 4.1 Description of Current State
Currently, passengers in rural Tamil Nadu rely on:
- Verbal inquiries with local shopkeepers, bus conductors, and station timekeepers.
- Static, non-digitized bus timetable boards placed at major terminus terminals (Periyar Bus Stand, Complex Bus Stand, Arapalayam, Mattuthavani/MGR Bus Stand).
- Generic road navigation apps (Google Maps, MapMyIndia) that provide private driving directions rather than rural bus feeder connections.

### 4.2 Limitations of Existing Solutions

| Dimension | Existing Commercial Solutions (Google Maps, etc.) | Traditional Rural Commuting (Verbal/Static) |
| :--- | :--- | :--- |
| **Rural Coverage** | Restricted to national/state highways; village roads lack transit layer | Relies entirely on local knowledge of residents |
| **Transit Feeder Logic** | Fails to connect interior hamlets to regional transit nodes | Commuters must guess walking/feeder transfer hubs |
| **Multi-Criteria Optimization** | Fixed driving time optimization; ignores transfers, fares, or waiting | Commuters cannot evaluate trade-offs systematically |
| **Signboard Accessibility** | Generic camera translation often mangles Tamil calligraphy and loses route IDs | Non-Tamil commuters are dependent on verbal assistance |
| **Data Uncertainty Transparency** | Opaque estimates; disguises unverified routes as real-time routes | No systematic verification |
| **Data Sovereignty** | Proprietary corporate algorithms; no public GIS integration | Zero digital trace |

---

## 5. Proposed System: ROUTEZA

ROUTEZA introduces a transparent, multi-layered architecture designed to operate effectively in low-data and semi-structured rural environments:

1. **Complete District Geocoding & Integration:**
   - Unified registry of **610 Census locations** (570 revenue villages, 40 urban towns) sourced from the Census 2011 District Census Handbook.
   - Spatial indexing of **169 mapped bus stops** from OpenStreetMap and ground surveys.
   - Explicit 4-tier classification: `DIRECT_ACCESS`, `NEARBY_ACCESS` ($\le 5\text{ km}$), `NO_ACCESS_FOUND`, and `UNRESOLVED` (spatially bounded via Taluk centroids).
2. **Directed Multi-Hop Transit Network Graph:**
   - 30 regional transit hubs and 55 verified directed corridor edges.
   - Depth-limited simple path discovery ($H \le 8$ hops) combined with composite rural feeder assembly:  
     $$\text{Village}_{\text{origin}} \xrightarrow{\text{feeder}} \text{Hub}_{\text{origin}} \xrightarrow{\text{transit corridors}} \text{Hub}_{\text{dest}} \xrightarrow{\text{feeder}} \text{Village}_{\text{dest}}$$
3. **Analytical Multi-Criteria Decision Making (MCDM):**
   - Evaluates Travel Time ($T$), Fare ($C$), Waiting Time ($W$), Transfers ($X$), and Walking Distance ($D$).
   - Inverse Min-Max Normalization ($1.0$ is best, $0.0$ is worst) with dynamic weight renormalization for missing metrics, eliminating false data fabrication.
4. **Controlled AI & Geographic Road Corridor Fallback:**
   - When no graph path exists, Google Gemini 2.5 Flash is invoked with a strict JSON schema and instant Census stop validation (rejecting hallucinated stops).
   - If AI is unavailable, OSRM road corridor estimation provides verified road geometry and calibrated speed travel times with explicit uncertainty badges (`LEVEL 2` and `LEVEL 3`).
5. **Multimodal Tamil Bus Destination Signboard OCR & Translation:**
   - Ingests bus destination photos via smartphone camera or upload ($\le 10\text{ MB}$).
   - Extracts Tamil text, detects route numbers (regex `(?:[0-9]{1,4}[A-Za-z]{0,2}|[A-Za-z]{1,2}[0-9]{1,3}[A-Za-z]?)`), and assesses image clarity.
   - Human-in-the-loop review interface prevents incorrect automatic actions.
   - Translates into English, Malayalam, Telugu, Kannada, Hindi, and Tamil with offline regional dictionary fallback.
   - Compares the recognized bus destination with the user's active planned trip (`MATCH_CONFIRMED`, `MATCH_CORRIDOR_VIA`, `DESTINATION_MISMATCH`).

---

## 6. Project Scope and Boundaries

### 6.1 Included in Current Scope
- Complete spatial coverage across Madurai District (Taluks: Melur, Madurai North, Madurai East, Vadipatti, Usilampatti, Peraiyur, Thirumangalam, Thiruparankundram).
- Inter-district connecting corridors to Dindigul, Theni, Sivakasi, Virudhunagar, Kodaikanal, and Trichy.
- Complete responsive web application running on desktop and mobile browsers.
- Cloud database telemetry and user profile synchronization via Supabase PostgreSQL, with seamless offline local storage fallback.
- Automated test coverage across routing, OCR, translation, scoring, and location search.

### 6.2 Explicit Out-of-Scope Disclosures (Research Limitations)
- Real-time GPS Automatic Vehicle Location (AVL) feeds: Not published by state authorities for rural services.
- Real-time live seat availability or dynamic electronic ticketing.
- Real-world dynamic fares and timetables for rural feeders: Explicitly preserved as `NOT_VERIFIED` and `NOT_DEFINED` to avoid fabricating false data.

---

## 7. Target Users and Use Cases

1. **Daily Rural Commuters & Farmers:** Traveling from agricultural villages to urban mandis and weekly shandies (e.g., Usilampatti or Vadipatti markets) looking for the fastest or fewest-transfer journey.
2. **Rural Students:** College students traveling from interior habitations to institutions in Madurai city (Madurai Kamaraj University, American College, Thiagarajar College of Engineering).
3. **Interstate Pilgrims & Tourists:** Travelers arriving at Madurai Junction Railway Station or Madurai Airport heading toward Meenakshi Temple, Alagar Kovil, or hill stations (Kodaikanal) who cannot read Tamil bus boards.
4. **Interstate Migrant Workers:** Construction, industrial, and agricultural laborers needing reliable translation of bus destinations in Malayalam, Telugu, Kannada, or Hindi.
5. **Transport Planners & Researchers:** Spatial accessibility analysts studying transit coverage deserts across Madurai district's 610 Census settlements.

---

## 8. Project Novelty and Key Innovations

1. **First Unified 610-Location Census-GIS Transit Model for Madurai:** Incorporates 570 revenue villages rather than limiting transit to major urban terminals.
2. **Transparent Uncertainty Taxonomy:** Replaces deceptive "pseudo-exact" route calculations with a visible 3-tier classification:
   - `LEVEL 1: VALIDATED ROUTE` (Verified transit graph)
   - `LEVEL 2: AI-ASSISTED ROUTE` (Validated AI corridor connecting real Census hubs)
   - `LEVEL 3: AI-GEOGRAPHIC ESTIMATE` (Geographic road corridor with taluk centroid bounding)
3. **Scientifically Honest Multi-Criteria Ranking:** Employs inverse min-max normalization with dynamic weight reallocation when datasets lack verified fare or waiting metrics, upholding strict research integrity.
4. **Human-in-the-Loop Vision Pipeline for Regional Scripts:** Combines state-of-the-art multimodal vision AI with mandatory human review and automated itinerary cross-referencing, directly addressing real-world signboard degradation (faded paint, dust, vibration).
5. **Dual-Mode Architecture (Cloud + Offline Resilient):** Operates seamlessly with live Google Gemini and Supabase services, but includes comprehensive offline regional transit dictionaries and local storage fallbacks for zero-downtime operation.

