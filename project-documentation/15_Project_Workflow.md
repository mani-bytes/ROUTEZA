# ROUTEZA — Complete End-to-End Project Workflow & Execution Logic

**Document Identifier:** `ROUTEZA-DOC-15`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. Master End-to-End Execution Workflow Diagram

The flowchart below represents the complete, concrete execution pipeline of ROUTEZA, adapting the conceptual workflow to the actual audited codebase implementation:

```mermaid
flowchart TD
    %% Step 1: User Input
    subgraph Step1 [1. USER INPUT]
        UI_In[Commuter specifies Origin, Destination, Travel Date, Time, and Routing Preference Mode]
    end

    %% Step 2: Location Validation
    subgraph Step2 [2. LOCATION VALIDATION]
        Val_Origin[Validate Origin against 610 Census Locations: data_loader.resolve_location]
        Val_Dest[Validate Destination against 610 Census Locations: data_loader.resolve_location]
        Check_Same{Is Origin == Destination?}
        Check_Found{Are both locations resolved?}
    end

    %% Step 3: Bus Stop & Access Identification
    subgraph Step3 [3. BUS STOP & ACCESS IDENTIFICATION]
        Access_Class[Compute Haversine Distance to Nearest Mapped Bus Stop in DS-04]
        Tier_Assign[Assign Access Tier: DIRECT, NEARBY <=5km, NO_ACCESS, or UNRESOLVED]
        Anchor_Centroid[Anchor Unresolved Villages to Taluk Centroid Coordinates]
    end

    %% Step 4: Transportation Network Construction
    subgraph Step4 [4. TRANSPORTATION NETWORK CONSTRUCTION]
        Hub_Resolve[Resolve Nearest Transit Graph Hubs for Origin and Destination]
        Check_Graph{Do both hubs exist in Transit Graph & has_path?}
    end

    %% Step 5: Candidate Route Generation
    subgraph Step5 [5. CANDIDATE ROUTE GENERATION]
        %% Direct Graph Path
        Simple_Paths[nx.all_simple_paths cutoff<=8 hops]
        Edge_Product[Cartesian Product itertools.product across Multi-Route Edges]
        Feeder_Assembly[Assemble Composite Village Feeder Legs to Hubs]
        OSRM_Geom1[Fetch Road Polyline from OSRM Gateway]
        L1_Badge[Assign LEVEL 1: VALIDATED ROUTE]

        %% Fallback AI Path
        Gemini_Call[Invoke Google Gemini with Strict JSON Schema]
        Census_Verify[Validate Intermediate Stops against Census Master]
        OSRM_Geom2[Fetch Road Polyline from OSRM Gateway]
        L2_Badge[Assign LEVEL 2: AI-ASSISTED ROUTE]
        L3_Badge[Assign LEVEL 3: AI-GEOGRAPHIC ESTIMATE]
    end

    %% Step 6: Travel Time & Metrics Evaluation
    subgraph Step6 [6. TRAVEL TIME & METRICS EVALUATION]
        Calc_Time[Sum In-Vehicle Travel Times + 5 min per transfer dwell]
        Calc_Transfers[Count Route ID Changes]
        Calc_Access[Sum Feeder Straight-Line Access Distances]
        Mark_Unavail[Mark Fare as NOT_VERIFIED and Waiting Time as NOT_DEFINED]
    end

    %% Step 7: Multi-Criteria Normalization & Scoring
    subgraph Step7 [7. MULTI-CRITERIA SCORING]
        Avail_Weights[Identify Available Numeric Metrics: Time, Transfers, Walking]
        Renorm_Weights[Renormalize Preference Weights: w'_c = w_c / sum w_k]
        Inv_MinMax[Apply Inverse Min-Max Normalization: S_c = 1 - val - min / max - min]
        Weighted_Sum[Compute Composite Score = Sum w'_c * S_c]
    end

    %% Step 8: Personalized Route Ranking
    subgraph Step8 [8. PERSONALIZED ROUTE RANKING]
        Sort_Routes[Sort by Score DESC, Travel Time ASC, Transfers ASC]
        Assign_Rank[Assign 1-Indexed Recommendation Rank: 1 is best]
        Annotate_Fallback[Annotate Fallback Scoring Mode if Preferred Metric Missing]
    end

    %% Step 9: Recommended Routes
    subgraph Step9 [9. RECOMMENDED ROUTES]
        Package_JSON[Package Candidate Route Cards with Badges and Stage Breakdowns]
        Send_API[Transmit HTTP 200 OK JSON to React Frontend]
    end

    %% Step 10: Map Visualization & Stage Timeline
    subgraph Step10 [10. MAP VISUALIZATION & USER REVIEW]
        Render_Map[Leaflet Map Renders Road Polylines, Pins, Interchanges]
        Render_Timeline[RoutezaTimeline Displays Stage Boarding & Alighting]
        Cross_Action[Commuter can click 'Verify Bus Signboard' with Active Route Context]
    end

    %% Connectors
    Step1 --> Step2
    UI_In --> Val_Origin
    UI_In --> Val_Dest
    Val_Origin --> Check_Found
    Val_Dest --> Check_Found
    Check_Found -- No --> Err404[Raise 404 Not Found]
    Check_Found -- Yes --> Check_Same
    Check_Same -- Yes --> Err400[Raise 400 Bad Request]
    Check_Same -- No --> Step3

    Access_Class --> Tier_Assign
    Tier_Assign --> Anchor_Centroid
    Anchor_Centroid --> Step4

    Hub_Resolve --> Check_Graph
    Check_Graph -- Yes --> Simple_Paths
    Simple_Paths --> Edge_Product
    Edge_Product --> Feeder_Assembly
    Feeder_Assembly --> OSRM_Geom1
    OSRM_Geom1 --> L1_Badge
    L1_Badge --> Step6

    Check_Graph -- No --> Gemini_Call
    Gemini_Call --> Census_Verify
    Census_Verify -- Valid Intermediate Stops --> L2_Badge
    Census_Verify -- Missing/Unresolved Anchors --> L3_Badge
    L2_Badge --> OSRM_Geom2
    L3_Badge --> OSRM_Geom2
    OSRM_Geom2 --> Step6

    Step6 --> Step7
    Calc_Time --> Avail_Weights
    Calc_Transfers --> Avail_Weights
    Calc_Access --> Avail_Weights
    Mark_Unavail --> Avail_Weights
    Avail_Weights --> Renorm_Weights
    Renorm_Weights --> Inv_MinMax
    Inv_MinMax --> Weighted_Sum

    Weighted_Sum --> Step8
    Sort_Routes --> Assign_Rank
    Assign_Rank --> Annotate_Fallback

    Step8 --> Step9
    Package_JSON --> Send_API

    Step9 --> Step10
    Send_API --> Render_Map
    Send_API --> Render_Timeline
    Render_Map --> Cross_Action
    Render_Timeline --> Cross_Action
```

---

## 2. Parallel Multimodal Vision & Translation Workflow

In addition to the route recommendation pipeline, ROUTEZA incorporates a parallel computer-vision workflow that allows travelers to verify physical buses at bus stands:

```mermaid
flowchart TD
    %% Ingestion
    StartVision([Commuter Captures or Uploads Bus Destination Board Photo]) --> Ingest[Validate MIME Type, Headers, and File Size <= 10MB via PIL]
    Ingest --> CheckMime{Valid JPEG/PNG/WEBP?}
    CheckMime -- No --> ErrImg[Return HTTP 400 Invalid Image]
    CheckMime -- Yes --> VisionOCR[Send Image Bytes to Google Gemini 2.5 Flash Multimodal Vision]
    
    %% Processing
    VisionOCR --> ParseJSON[Parse Strict JSON: raw_text, route_numbers, clarity, confidence]
    ParseJSON --> ReviewUI[Display Extracted Tamil Text in Editable Review Input Field]
    
    %% Human-in-the-Loop
    ReviewUI --> CommuterAction{Does Commuter Verify / Correct Tamil Letters?}
    CommuterAction -->|User Confirms / Edits| TriggerTrans[Commuter Selects Target Language: English, Malayalam, Telugu, Kannada, Hindi]
    
    %% Neural Translation
    TriggerTrans --> TransService[Translate Tamil Text into Target Script Preserving Route Number]
    TransService --> NetworkMatch[Correlate Destination with 610 Census Locations and Active Planned Itinerary]
    
    %% Advisory Output
    NetworkMatch --> CompareDest{Does Bus Destination Match Planned Itinerary?}
    CompareDest -- Exact Destination Match --> ConfirmedBadge[Display Emerald 'MATCH CONFIRMED' Banner]
    CompareDest -- Intermediate Via Stop Match --> CorridorBadge[Display Blue 'TRANSIT CORRIDOR VIA' Banner]
    CompareDest -- Different Destination --> MismatchAlert[Display Amber 'DESTINATION MISMATCH' Alert]
    
    ConfirmedBadge --> SafetyNotice[Display Mandatory Conductor Verification Safety Notice]
    CorridorBadge --> SafetyNotice
    MismatchAlert --> SafetyNotice
    SafetyNotice --> EndVision([Traveler Safely Boards or Awaits Correct Bus])
```

---

## 3. Workflow State Transition Table

| Step | State Name | Input Data | Output Data | Error / Exception Boundary |
| :---: | :--- | :--- | :--- | :--- |
| **01** | `INPUT_ACQUISITION` | Origin string, Destination string, Preference | Raw query strings | Empty inputs flagged by client validator |
| **02** | `LOCATION_RESOLUTION` | Raw query strings | Canonical Census records (ID, lat, lon) | HTTP 404 if location not found in 610 registry |
| **03** | `ACCESS_CLASSIFICATION` | Census record coords, OSM stop table | Access tier, feeder distance $d_{\text{access}}$ | Anchored to taluk centroid if coords missing |
| **04** | `GRAPH_DISCOVERY` | Origin hub $H(L_o)$, Dest hub $H(L_d)$ | Set of directed simple paths $\le 8$ hops | Falls back to Level 2/3 AI if disconnected |
| **05** | `FEEDER_ASSEMBLY` | Hub path, rural village records | Complete composite journey $[L_o, \dots, L_d]$ | Deduplicates consecutive identical nodes |
| **06** | `METRIC_EVALUATION` | Candidate journeys, edge metadata | Criteria vector $[T, C, W, X, D]$ | Missing fares/waiting times marked null |
| **07** | `NORMALIZATION_SCORING` | Criteria vectors, user preference | Normalized scores $S_c(r)$, composite score | Dynamic weight renormalization applied |
| **08** | `RANKING_PACKAGING` | Scored candidate routes | Ranked list of routes with ranks $1, 2, \dots$ | Tie-broken by time ASC, transfers ASC |
| **09** | `CLIENT_RENDERING` | `RouteRecommendResponse` JSON | Leaflet map markers, polylines, timeline | Resilient client-side fallback if backend unreachable |

