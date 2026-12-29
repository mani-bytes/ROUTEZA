# ROUTEZA — Comprehensive Problem Statement & Requirements Analysis

**Document Identifier:** `ROUTEZA-DOC-02`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target Region:** Madurai District, Tamil Nadu, India  

---

## 1. Introduction & Context

In developing nations such as India, public road transportation constitutes the primary mode of long-distance and inter-settlement passenger travel. In Tamil Nadu, the state road passenger transport corporations operate over 20,000 buses connecting thousands of habitations.

However, an acute systemic disparity exists between urban metropolitan transit systems and rural/semi-urban transit networks:
- **Metropolitan Transit:** Standardized with digitized metro and bus routes, published schedule feeds (GTFS), smart card automated fare collection (AFC), bilingual signage (English and Tamil), and GPS-based real-time tracking apps.
- **Rural & Semi-Urban Transit:** Characterized by informal request stops, paper-based or tacit scheduling, severe data sparsity, unmapped interior village roads, hand-painted regional-script destination boards, and complete absence of real-time passenger information systems.

Madurai District serves as a representative case study of this systemic challenge. It encompasses **610 Census habitations** (570 rural revenue villages and 40 urban towns/town panchayats) spread across seven administrative taluks. Millions of commuters travel daily across these habitations, yet no digital platform exists to assist them in navigating multi-hop bus journeys, understanding vehicle boards in Tamil, or making trade-offs across travel time, transfers, fares, and walking access.

---

## 2. Core Problem Dimensions

### 2.1 The Spatial & Transit Data Scarcity Dimension
1. **Absence of Standardized GTFS Feeds:** Neither the Tamil Nadu State Transport Corporation (TNSTC - Madurai) nor regional private operators publish open, machine-readable transit data adhering to General Transit Feed Specification (GTFS) standards.
2. **Infrastructure Mapping Disparity:** While Madurai district contains 570 revenue villages, OpenStreetMap (OSM) contains only **169 mapped bus stop entities**, heavily clustered around Madurai Municipal Corporation and taluk bus stands. Exterior villages have no mapped public transit nodes, leading conventional navigation engines to declare them disconnected.
3. **Census Coordinate Gaps:** In the open 2011 Census administrative registry for Madurai district, **138 out of 610 revenue villages** have missing latitude and longitude coordinates. Most algorithms either crash or silently hallucinate arbitrary coordinates (such as district center coordinates), causing gross route distortion.

### 2.2 The Linguistic & Cultural Barrier Dimension
1. **Monolingual Signboard Infrastructure:** Mofussil and rural town buses in Tamil Nadu display destination boards almost exclusively in the Tamil script (*தமிழ் எழுத்துக்கள்*).
2. **Commuter Demographics:** Madurai attracts substantial populations who cannot read Tamil:
   - Domestic interstate tourists and pilgrims visiting temple complexes from neighboring states (Kerala, Karnataka, Andhra Pradesh, Telangana) and North India.
   - Interstate migrant laborers working in Madurai's agricultural, textile, brick kiln, and infrastructure construction sectors.
   - International visitors and exchange students.
3. **Physical Signboard Degradation:** Destination boards are often hand-lettered, painted with stylized calligraphy, weathered by UV radiation and road dust, or photographed while vibrating during vehicle motion. Generic OCR engines fail to isolate Tamil characters, scramble digits, and lose crucial route identifiers (e.g., confusing "77B" with "11" or dropping letter suffixes).

### 2.3 The Multi-Criteria Decision Problem Dimension
Commuters traveling between rural habitations do not have uniform travel constraints:
1. **Agricultural Commuters & Traders:** Traveling to morning markets prioritize **Minimal Travel Time** ($T$).
2. **Rural Laborers & Students:** Operating under strict daily budgets prioritize **Minimal Fare** ($C$) and **Minimal Waiting Time** ($W$).
3. **Senior Citizens, Women with Children, & Differently Abled Passengers:** Prioritize **Fewest Transfers** ($X$) and **Minimal Walking / Feeder Distance** ($D$) to avoid stressful platform transitions at crowded intermediate bus stands.

Existing mapping solutions optimize solely for vehicle road travel time, completely ignoring transfer counts, access distances, and economic constraints.

### 2.4 The Research Integrity & False Precision Problem
Commercial navigation systems frequently present estimated, unverified data as guaranteed schedules, leading passengers to arrive at empty roadside junctions. In rural transit research, computer scientists frequently commit the error of **synthesizing arbitrary fare and timetable matrices** to make mathematical optimization algorithms run. This produces dangerous real-world recommendations. A robust system must explicitly acknowledge data gaps and renormalize criteria dynamically rather than fabricating false prices or schedules.

---

## 3. Mathematical Formulation of the Route Recommendation Problem

The rural transit network is formulated as a directed multi-graph:

$$G = (V, E)$$

where:
- $V = \{v_1, v_2, \dots, v_n\}$ is the set of $|V| = 30$ verified regional transit hubs.
- $E \subseteq V \times V \times \mathcal{K}$ is the set of $|E| = 55$ directed transit corridor edges, where each edge $e = (u, v, k)$ represents a distinct transit route $k \in \mathcal{K}$ operating from hub $u$ to hub $v$.

Let $\mathcal{L} = \{L_1, L_2, \dots, L_{610}\}$ denote the set of 610 Census locations in the district. Each location $L_i$ has spatial coordinates $(\text{lat}_i, \text{lon}_i)$ (where available) and an accessibility relation:

$$A(L_i) = \left( H(L_i), d_{\text{access}}(L_i), \text{status}(L_i) \right)$$

where $H(L_i) \in V$ is the nearest transit hub, $d_{\text{access}}(L_i)$ is the straight-line access distance, and $\text{status}(L_i) \in \{\text{DIRECT\_ACCESS}, \text{NEARBY\_ACCESS}, \text{NO\_ACCESS\_FOUND}, \text{UNRESOLVED}\}$.

### 3.1 Candidate Route Search Space
Given an origin location $L_o \in \mathcal{L}$ and a destination location $L_d \in \mathcal{L}$ with $L_o \neq L_d$:

$$\mathcal{P}(H(L_o), H(L_d)) = \{ p \in \text{Paths}(G, H(L_o), H(L_d)) \mid \text{hops}(p) \le H_{\max} \}$$

where $H_{\max} = 8$ is the cutoff horizon preventing cycles and impractical journeys.

For each path $p = (u_0, u_1, \dots, u_m)$ with $u_0 = H(L_o)$ and $u_m = H(L_d)$, the candidate route is assembled as a composite multi-stage journey:

$$r = \left[ L_o \xrightarrow{d_{\text{access}}(L_o)} u_0 \xrightarrow{e_1} u_1 \xrightarrow{e_2} \dots \xrightarrow{e_m} u_m \xrightarrow{d_{\text{access}}(L_d)} L_d \right]$$

### 3.2 Multi-Criteria Evaluation Vector
Each candidate route $r \in \mathcal{R}(L_o, L_d)$ is represented by an objective criteria vector:

$$\mathbf{c}(r) = \begin{bmatrix} T(r) \\ C(r) \\ W(r) \\ X(r) \\ D(r) \end{bmatrix} = \begin{bmatrix} \text{Travel Time (minutes)} \\ \text{Fare (INR)} \\ \text{Waiting Time (minutes)} \\ \text{Number of Transfers} \\ \text{Access / Walking Distance (km)} \end{bmatrix}$$

Because all criteria are **cost criteria** (lower values are preferred), the multi-objective optimization problem is defined as:

$$\min_{r \in \mathcal{R}} \mathbf{c}(r)$$

subject to user preference weighting vector $\mathbf{w} \in \mathbb{R}^5, \sum w_i = 1, w_i \ge 0$, and criteria availability masking.

---

## 4. System Requirements

### 4.1 Functional Requirements (FR)
- **FR-01 (Location Resolution & Autocomplete):** The system shall index all 610 Census settlements in Madurai district and allow instantaneous substring, prefix, and typo-tolerant search.
- **FR-02 (Candidate Route Discovery):** The system shall compute all loopless directed paths between origin and destination hubs up to 8 hops in the transit network graph.
- **FR-03 (Composite Feeder Assembly):** The system shall automatically append rural village feeder legs to connect habitations to graph hubs.
- **FR-04 (Multi-Criteria Preference Scoring):** The system shall normalize available criteria using inverse min-max scaling and rank routes according to user-selected modes (Fastest, Cheapest, Least Waiting, Fewest Transfers, Balanced).
- **FR-05 (Missing Data Handling):** The system shall renormalize active criteria weights dynamically when fare or waiting times are missing, appending explicit fallback notices.
- **FR-06 (Controlled AI & Road Corridor Fallback):** The system shall provide Level 2 (Gemini-assisted candidate generation with strict Census stop validation) and Level 3 (OSRM road corridor estimation) when no direct transit graph path exists.
- **FR-07 (Tamil Signboard Image Ingestion):** The system shall accept smartphone camera captures and uploads of bus destination boards (JPEG/PNG/WEBP $\le 10\text{ MB}$).
- **FR-08 (Multimodal OCR & Route Isolation):** The system shall extract Tamil destination text, route numbers, and image clarity assessments.
- **FR-09 (Human-in-the-Loop Review):** The system shall present extracted Tamil text in an editable input field for commuter verification prior to translation.
- **FR-10 (Multilingual Translation):** The system shall translate verified Tamil text into English, Malayalam, Telugu, Kannada, Hindi, and Tamil while preserving route numbers.
- **FR-11 (Destination Network Matching):** The system shall compare recognized/translated destination names against the 610 Census locations and the commuter's planned journey, displaying safety advisories.
- **FR-12 (Interactive Geospatial Visualization):** The system shall display routes, waypoints, transfer nodes, and road polylines on an interactive Leaflet map.
- **FR-13 (Session & Journey Persistence):** The system shall allow users to save journeys locally and synchronize profiles via Supabase PostgreSQL.

### 4.2 Non-Functional Requirements (NFR)
- **NFR-01 (Performance & Latency):** Route generation across the 610-location dataset shall execute in under $2.0\text{ seconds}$ on standard server hardware.
- **NFR-02 (Offline Resilience):** In the absence of external internet or API access, core graph routing, local station dictionary translation, and client-side destination matching shall function without throwing unhandled exceptions.
- **NFR-03 (Data Integrity & Scientific Honesty):** The system shall strictly refuse to fabricate non-existent bus routes, synthetic fares, or artificial GPS coordinates for unmapped villages.
- **NFR-04 (Security & Privacy):** Sensitive API keys (Gemini API, Supabase Service Role) shall remain secured in backend environment configurations and never leaked to frontend client bundles.
- **NFR-05 (Usability & Responsiveness):** The interface shall be fully responsive across mobile smartphones, tablets, and desktop browsers, featuring high-contrast accessibility badges and clear safety warnings.

