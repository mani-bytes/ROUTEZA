# ROUTEZA — Technical Methodology & Algorithms

**Project Title:** ROUTEZA: An AI-Assisted Multilingual Public Transport Route Recommendation and Tamil Signboard Translation System for Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai, Tamil Nadu, India  

---

## 1. Spatial Transit Data Integration & Graph Construction

### 1.1 Census Location Layer
The geographical universe of the system encompasses all **610 Census locations** in Madurai district as recorded in the Census 2011 administrative directory:
- **570 Rural Villages**
- **40 Urban Locations** (Municipal Corporations, Municipalities, Town Panchayats, and Census Towns)

For each location $L_i$, the system evaluates accessibility to the public bus network based on geographic coordinates $(\text{lat}_i, \text{lon}_i)$ and straight-line Haversine distance to the nearest mapped bus stop $B_j$:

$$d(L_i, B_j) = 2 R \arcsin \left( \sqrt{\sin^2\left(\frac{\Delta \text{lat}}{2}\right) + \cos(\text{lat}_i) \cos(\text{lat}_j) \sin^2\left(\frac{\Delta \text{lon}}{2}\right)} \right)$$

where $R = 6371.0 \text{ km}$.

Locations are categorized into four operational accessibility tiers:
1. **DIRECT_ACCESS ($d = 0\text{ km}$):** The location corresponds directly to an active transit hub in the directed graph (e.g. Madurai, Usilampatti, Thirumangalam, Ezhumalai).
2. **NEARBY_ACCESS ($d \le 5\text{ km}$):** A validated bus stop is reachable within a standard 5 km rural feeder threshold.
3. **NO_ACCESS_FOUND ($d > 5\text{ km}$):** The nearest mapped stop exceeds the walking/feeder threshold.
4. **UNRESOLVED:** Coordinates are missing from the primary Census layer (138 rural habitations). These are anchored to their respective Taluk centroids for spatial bounding without fabricating exact coordinates.

### 1.2 Transit Network Graph ($G$)
The underlying public bus network is modelled as a directed multi-graph $G = (V, E)$, stored in GraphML format:
- **Vertices ($V$):** $|V| = 30$ regional transit hubs (e.g., Madurai Central/Periyar, Usilampatti, Thirumangalam, Melur, Vadipatti, Batlagundu, Dindigul, Theni).
- **Edges ($E$):** $|E| = 55$ directed transit edges representing verified TNSTC bus routes and inter-town corridors.
- **Edge Attributes:** Each edge $e = (u, v, k)$ stores `route_id`, `operator`, `travel_time_minutes`, `estimated_road_distance_km`, `fare`, and `waiting_time_minutes`.

---

## 2. Route Discovery & Path Generation

### 2.1 Graph Path Search
For journeys between transit hubs $u, v \in V$, candidate paths are generated using depth-limited simple path search (NetworkX `all_simple_paths`):

$$\mathcal{P}(u, v) = \{ p \in \text{Paths}(G, u, v) \mid \text{length}(p) \le H \}$$

where $H = 8$ maximum transit hops to ensure computationally bounded execution while preventing cycles and impractical transfer loops.

### 2.2 Composite Rural Feeder Assembly
Because the majority of rural villagers travel from habitations without direct inter-town bus terminals, journeys are assembled compositely:

$$\text{Journey} = [L_{\text{origin}}] \xrightarrow{\text{feeder access}} [H_{\text{origin}}] \xrightarrow{e_1, e_2, \dots} [H_{\text{dest}}] \xrightarrow{\text{egress access}} [L_{\text{dest}}]$$

where $H_{\text{origin}}$ and $H_{\text{dest}}$ are the nearest validated transit hubs for the respective villages. Consecutive duplicate location names are deduplicated.

---

## 3. Multi-Criteria Scoring & Preference Optimization

### 3.1 Evaluated Metrics
Every candidate route $r \in \mathcal{R}$ is evaluated across five criteria:
1. **Travel Time ($T$):** Total in-vehicle transit time + transfer dwell time ($5\text{ min}$ per transfer) in minutes.
2. **Fare ($C$):** Total journey fare in INR.
3. **Waiting Time ($W$):** Scheduled waiting/headway time in minutes.
4. **Transfers ($X$):** Number of vehicle changes along the path.
5. **Walking / Access Distance ($D$):** Straight-line access distance to connecting bus stops in km.

### 3.2 Inverse Min-Max Normalization
Because each metric operates on a different scale (minutes, kilometers, rupees, transfer counts), and lower values represent better travel outcomes, an inverse min-max normalization function is applied:

$$S_c(r) = \begin{cases} 
1.0 & \text{if } \max_{r'}(c) = \min_{r'}(c) \\
1.0 - \frac{c(r) - \min_{r'}(c)}{\max_{r'}(c) - \min_{r'}(c)} & \text{if } \max_{r'}(c) > \min_{r'}(c) \\
0.0 & \text{if } c(r) \text{ is null or undefined}
\end{cases}$$

This ensures that $S_c(r) \in [0.0, 1.0]$, where $1.0$ is the best observed performance among all candidate routes for criterion $c$.

### 3.3 Preference Weight Matrix
User routing preferences are implemented using a configurable weighting vector $w$:

| Preference Mode | Travel Time ($T$) | Fare ($C$) | Waiting Time ($W$) | Transfers ($X$) | Walking ($D$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Fastest** | **0.70** | 0.00 | 0.00 | 0.10 | 0.20 |
| **Cheapest** | 0.10 | **0.70** | 0.00 | 0.05 | 0.15 |
| **Least Waiting**| 0.10 | 0.00 | **0.70** | 0.10 | 0.10 |
| **Fewest Transfers**| 0.15 | 0.00 | 0.00 | **0.70** | 0.15 |
| **Balanced** | 0.34 | 0.22 | 0.16 | 0.14 | 0.14 |

### 3.4 Missing Data & Safe Renormalization Policy
In the audited dataset, verified fares are marked `NOT_VERIFIED` and waiting times are marked `NOT_DEFINED`. Under ROUTEZA's scientific integrity policy:
- **No Fictitious Data:** Fares and schedules are **never fabricated**.
- **Dynamic Renormalization:** When a criterion $c$ is unavailable across candidate routes, its weight is set to 0 and the remaining available criteria weights are renormalized:

$$w'_c = \frac{w_c}{\sum_{k \in \text{Available}} w_k}$$

- **Fallback Labelling:** If the user requested the "Cheapest" preference but fares are unavailable, the scoring mode is explicitly labelled as `Cheapest (fallback: fare unavailable)`.

---

## 4. Controlled AI & Geographic Fallback Engine

When no direct path exists in the local transit graph (e.g. between rural villages in unmapped interior corridors), ROUTEZA invokes a two-tier controlled fallback:

### Level 2: Gemini-Assisted Candidate Generation
1. A structured prompt provides the model with known transit hubs, the origin/destination coordinates, and straight-line distance.
2. The model returns a JSON schema containing candidate multi-hop paths.
3. **Strict Rejection Rule:** Every intermediate stop proposed by Gemini is checked against the Census location master (`data_loader.resolve_location`). Any candidate containing an unverified or hallucinated stop is rejected immediately.

### Level 3: Geographic Road Corridor Estimation
If the AI service is unavailable or returns no valid candidates, a road corridor estimate is computed:
- Road polyline and distance are fetched from OSRM (`fetch_road_geometry`).
- Travel time is estimated using regional road speed calibration ($30\text{ km/h}$).
- The journey is explicitly marked with `LEVEL 3: AI-GEOGRAPHIC ESTIMATE` and a warning stating that public bus timetables along the corridor are unverified.

---

## 5. Tamil Signboard OCR & Translation Methodology

### 5.1 Image Ingestion & Validation
The traveler captures a bus destination board via mobile camera or file upload:
- Verified MIME types: `image/jpeg`, `image/png`, `image/webp`.
- Size limitation: $\le 10\text{ MB}$.
- Integrity check: PIL verification confirms valid image headers and minimum dimensions ($50 \times 30\text{ px}$).

### 5.2 Multimodal OCR & Route Number Isolation
The validated image is processed through Google Gemini's multimodal vision model:
- The model extracts raw Tamil destination text (`raw_tamil_text`), primary destination, and intermediate via points.
- Bus route identifiers are isolated using regular expression matching for Tamil and English alphanumeric codes:

$$\text{Pattern} = \verb|\b(?:[0-9]{1,4}[A-Za-z]{0,2}|[A-Za-z]{1,2}[0-9]{1,3}[A-Za-z]?)\b|$$

- Image clarity is assessed (`clear`, `partially_blurred`, `blurry`) along with an extraction confidence score $\in [0.0, 1.0]$.

### 5.3 Human-in-the-Loop Review
Because outdoor bus signboards in Tamil Nadu frequently suffer from vibration, dust, sun glare, or partial paint flaking, ROUTEZA **never silently substitutes uncertain OCR with guessed words**. Instead, the recognized text is presented in an editable review field, allowing the traveler to inspect and correct letters before initiating translation.

### 5.4 Multilingual Translation
The verified Tamil text is translated into the selected target language (English, Malayalam, Telugu, Kannada, Hindi):
- Route numbers and digits are strictly preserved.
- When Gemini API is active, neural translation renders culturally accurate transliterations.
- When offline or unconfigured, an internal regional transit dictionary translates prominent Madurai hubs and keywords (`பேருந்து`, `நிலையம்`, `வழியாக`, `விரைவு`).

### 5.5 Destination Matching & Travel Advisory
The translated and Tamil destination is matched against the 610 Census locations using string similarity and Tamil phonetic mapping:
- If the matched town matches the traveler's planned journey destination, a `MATCH_CONFIRMED` badge is displayed.
- If it matches an intermediate via stop along the planned route, a `MATCH_CORRIDOR_VIA` badge is displayed.
- If the bus is heading toward an entirely different town, an urgent `DESTINATION_MISMATCH` alert is raised.
- Every response includes the mandatory safety disclaimer: *"Never board a bus based solely on automated signboard recognition. Always confirm with the conductor or station timekeeper."*
