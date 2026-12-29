# ROUTEZA — Route Recommendation Algorithm & Mathematical Formulations

**Document Identifier:** `ROUTEZA-DOC-06`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. Algorithmic Overview & Execution Pipeline

The ROUTEZA route recommendation engine is designed to solve the multi-hop, multi-criteria passenger transit routing problem across rural revenue villages and semi-urban town hubs. It combines discrete network graph traversal with continuous spatial accessibility analysis and Multi-Attribute Utility Theory (MAUT).

```mermaid
flowchart TD
    Start([1. User Query: Origin, Destination, Date, Time, Preference]) --> Resolve[2. Location Resolution in Census Master 610 Locations]
    Resolve --> CheckEqual{Same Origin & Destination?}
    CheckEqual -- Yes --> Error400[Raise 400 Bad Request]
    CheckEqual -- No --> ResolveTier[3. Resolve Access Tiers & Connecting Transit Hubs]
    
    ResolveTier --> CheckGraph{Both Hubs in Transit Graph & Path Exists?}
    
    %% Level 1 Branch
    CheckGraph -- Yes --> GraphSearch[4A. Graph Path Discovery: nx.all_simple_paths cutoff<=8]
    GraphSearch --> ExpandEdges[Expand Edge Combinations itertools.product]
    ExpandEdges --> FeederAssembly[Assemble Composite Village Feeder Legs]
    FeederAssembly --> OSRMGeom[Fetch Road Geometry from OSRM]
    OSRMGeom --> CandL1[Level 1 Candidate Routes Generated]

    %% Level 2/3 Fallback Branch
    CheckGraph -- No --> CheckGemini{Gemini API Configured & Valid?}
    CheckGemini -- Yes --> GeminiPrompt[4B. Gemini AI Corridor Generation]
    GeminiPrompt --> ValidateStops{Validate Intermediate Stops against Census Master?}
    ValidateStops -- Valid --> CandL2[Level 2 AI-Assisted Candidate Routes]
    ValidateStops -- Hallucinated/Fails --> GeoCorridor[4C. OSRM Road Corridor Estimation]
    CheckGemini -- No / Offline --> GeoCorridor
    GeoCorridor --> CandL3[Level 3 AI-Geographic Estimate Candidates]

    %% Unified Scoring & Ranking
    CandL1 --> Scorer[5. Multi-Criteria Route Scorer]
    CandL2 --> Scorer
    CandL3 --> Scorer

    Scorer --> IdentifyAvail[Identify Available Criteria: Time, Fare, Waiting, Transfers, Walking]
    IdentifyAvail --> RenormWeights[Renormalize Preference Weights]
    RenormWeights --> InvMinMax[Compute Inverse Min-Max Normalization]
    InvMinMax --> CompositeScore[Calculate Composite Score: Score = Sum w_c * S_c]
    CompositeScore --> SortRank[Sort by Score DESC, Travel Time ASC, Transfers ASC]
    SortRank --> Output([6. Return RouteRecommendResponse JSON to UI])
```

---

## 2. Directed Transit Network Graph Formalism

The transit infrastructure of Madurai district is modeled as a directed multi-graph:

$$G = (V, E)$$

### 2.1 Vertex Set ($V$)
The network contains $|V| = 30$ verified regional transit hubs:
$$V = \{ \text{Madurai}, \text{Usilampatti}, \text{Thirumangalam}, \text{Melur}, \text{Vadipatti}, \text{Ezhumalai}, \text{Batlagundu}, \text{Nilakottai}, \text{Theni}, \dots \}$$

Each vertex $v \in V$ is associated with validated geographic coordinates $(\phi_v, \lambda_v)$ representing the primary bus terminal (e.g. Periyar Bus Stand: $9.9252^\circ\text{N}, 78.1198^\circ\text{E}$).

### 2.2 Edge Set ($E$)
The network contains $|E| = 55$ directed edges representing operational TNSTC bus routes. Each edge $e = (u, v, k)$ connects origin hub $u$ to destination hub $v$ under service identifier $k$, storing:
- `travel_time_minutes`: Scheduled or calibrated in-vehicle run time.
- `distance_km`: Road transit distance.
- `fare`: Scheduled ticket price (explicitly recorded as `NOT_VERIFIED` in open dataset).
- `waiting_time_minutes`: Average terminal headway (explicitly recorded as `NOT_DEFINED`).

---

## 3. Detailed Algorithmic Steps

### Step 1: Location Resolution & Validation
When a user submits origin string $S_o$ and destination string $S_d$:
1. The system invokes `data_loader.resolve_location()`.
2. Matches against `location_id` (e.g. `L0037`), exact lowercase name, simplified name, or fuzzy Levenshtein ratio ($\ge 0.65$).
3. If either location is unresolved, the system raises HTTP 404. If $S_o = S_d$, HTTP 400 is raised.

### Step 2: Spatial Accessibility & Feeder Determination
For each location $L$, the access tier is evaluated based on Haversine distance to the nearest mapped bus stop $B_j$:

$$d(L, B_j) = 2 R \arcsin \left( \sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_L)\cos(\phi_{B_j})\sin^2\left(\frac{\Delta \lambda}{2}\right)} \right)$$

where $R = 6371.0\text{ km}$.
- `DIRECT_ACCESS`: $L \in V$ ($d = 0$).
- `NEARBY_ACCESS`: $0 < d \le 5.0\text{ km}$.
- `NO_ACCESS_FOUND`: $d > 5.0\text{ km}$.
- `UNRESOLVED`: Missing coordinates (anchored to Taluk centroid).

### Step 3: Candidate Path Generation
1. **Intra-Hub Local Route:** If $H(L_o) = H(L_d)$, a direct local feeder connection is generated:
   $$\text{Path} = [L_o, H(L_o), L_d]$$
2. **Inter-Hub Multi-Hop Path Search:** If $H(L_o) \neq H(L_d)$ and a path exists in $G$:
   $$\mathcal{P} = \text{all\_simple\_paths}(G, H(L_o), H(L_d), \text{cutoff} = 8)$$
   Simple path search guarantees zero cycles and zero infinite looping.
3. **Edge Combination Expansion:** For each node sequence $(u_0, u_1, \dots, u_m)$, candidate route options are generated across all distinct transit service IDs using Cartesian products (`itertools.product`).
4. **Composite Feeder Assembly:** Rural origin and destination village names are prepended and appended to the path:
   $$\text{Full Journey} = [L_o] \cup (u_0, u_1, \dots, u_m) \cup [L_d]$$
   Consecutive duplicate nodes are eliminated.

### Step 4: Metric Calculation per Candidate Route
For each candidate route $r$:
- **Total In-Vehicle Travel Time ($T$):**
  $$T(r) = \sum_{i=1}^m t(u_{i-1}, u_i) + \left( X(r) \cdot \Delta t_{\text{dwell}} \right)$$
  where $\Delta t_{\text{dwell}} = 5.0\text{ minutes}$ per transfer.
- **Transfers ($X$):** Count of vehicle changes where route identifier changes:
  $$X(r) = \sum_{i=1}^{m-1} \mathbb{I}(\text{route\_id}_i \neq \text{route\_id}_{i+1})$$
- **Access / Walking Distance ($D$):**
  $$D(r) = d_{\text{access}}(L_o) + d_{\text{access}}(L_d)$$
- **Road Distance ($d_{\text{road}}$):**
  $$d_{\text{road}}(r) = \sum d_{\text{edge}} + (D(r) \cdot 1.25)$$

---

## 4. Multi-Criteria Scoring Mathematical Formulations

### 4.1 Inverse Min-Max Normalization
Because all five metrics are cost criteria (lower values indicate better travel outcomes), inverse min-max scaling maps raw metric values $c(r)$ onto the standardized unit interval $[0.0, 1.0]$:

$$S_c(r) = \begin{cases}
1.0 & \text{if } \max_{r' \in \mathcal{R}} c(r') = \min_{r' \in \mathcal{R}} c(r') \\
1.0 - \frac{c(r) - \min_{r' \in \mathcal{R}} c(r')}{\max_{r' \in \mathcal{R}} c(r') - \min_{r' \in \mathcal{R}} c(r')} & \text{if } \max_{r' \in \mathcal{R}} c(r') > \min_{r' \in \mathcal{R}} c(r') \\
0.0 & \text{if } c(r) \text{ is null or undefined}
\end{cases}$$

#### Mathematical Properties of $S_c(r)$:
1. **Best Performance Invariance:** The candidate route achieving the lowest value for criterion $c$ receives exactly $S_c(r) = 1.0$.
2. **Worst Performance Invariance:** The candidate route achieving the highest value receives $S_c(r) = 0.0$.
3. **Identical Candidate Handling:** If all candidate routes have the same metric value (e.g. all have 0 transfers), $S_c(r) = 1.0$ for all routes, preventing division by zero.

### 4.2 Dynamic Weight Renormalization
Let $\mathbf{w} = [w_T, w_C, w_W, w_X, w_D]^T$ denote the base preference weight vector. Let $\mathcal{A} \subseteq \{T, C, W, X, D\}$ denote the subset of criteria with non-null, valid numeric data across candidate routes.

The dynamically renormalized weight $w'_c$ is computed as:

$$w'_c = \begin{cases}
\frac{w_c}{\sum_{k \in \mathcal{A}} w_k} & \text{if } c \in \mathcal{A} \\
0 & \text{if } c \notin \mathcal{A}
\end{cases}$$

This guarantees that:
$$\sum_{c \in \mathcal{A}} w'_c = 1.0$$
without fabricating false numbers for missing fare ($C$) or waiting time ($W$).

### 4.3 Composite Multi-Attribute Utility Score
The overall score for candidate route $r$ is:

$$\text{Score}(r) = \sum_{c \in \mathcal{A}} w'_c \cdot S_c(r)$$

where $\text{Score}(r) \in [0.0, 1.0]$.

### 4.4 Deterministic Ranking & Tie-Breaking
Routes are sorted according to a deterministic lexical hierarchy:
1. `Score(r)`: Descending (higher is better).
2. `travel_time_min`: Ascending (shorter duration breaks ties).
3. `transfers`: Ascending (fewer transfers breaks secondary ties).

The top route receives $\text{Rank} = 1$.

---

## 5. Proposed Formulations for Reliability-Aware Recommendation (Clearly Labeled as Proposed)

> [!IMPORTANT]
> The following formulations constitute the proposed mathematical framework for Phase 5 of the development roadmap. In the current production codebase, reliability is not yet included in the scoring matrix due to the absence of public AVL feeds.

### 5.1 Proposed Route Reliability Index ($R_{\text{rel}}$)
Let each corridor segment $e_i$ along route $r$ have an empirical travel time distribution with mean $\mu_i$, standard deviation $\sigma_i$, and 95th percentile run time $T_{95, i}$.

Assuming leg independence, the journey-level variance is:
$$\sigma^2(r) = \sum_{i=1}^m \sigma_i^2$$

The proposed Route Buffer Index ($BI(r)$) is:
$$BI(r) = \frac{\sum_{i=1}^m T_{95, i} - \sum_{i=1}^m T_{50, i}}{\sum_{i=1}^m T_{50, i}}$$

The proposed normalized reliability metric $S_{\text{rel}}(r) \in [0.0, 1.0]$ (where higher is more reliable) is defined as:

$$S_{\text{rel}}(r) = \exp \left( - \alpha \cdot BI(r) - \beta \cdot \frac{\sigma(r)}{\mu(r)} \right)$$

where $\alpha, \beta > 0$ are regional empirical constants (recommended $\alpha = 0.5, \beta = 0.5$).

### 5.2 Proposed 6-Criterion Scoring Function
When reliability data is available, the composite scoring function expands to:

$$\text{Score}_{\text{reliability-aware}}(r) = \sum_{c \in \text{CostCriteria}} w'_c \cdot S_c(r) + w'_{\text{rel}} \cdot S_{\text{rel}}(r)$$

where $\sum_{c \in \mathcal{A} \cup \{\text{rel}\}} w'_c = 1.0$.

