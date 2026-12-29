# ROUTEZA — Comprehensive System Architecture & Technical Design

**Document Identifier:** `ROUTEZA-DOC-03`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. Architectural Philosophy & Design Principles

ROUTEZA is engineered around four core architectural principles tailored to the constraints of rural transport informatics:

1. **Decoupled Client-Server Separation:** The presentation tier (React 18 + Vite) and the computational backend (FastAPI + Python 3.14) operate as independent systems communicating exclusively over standardized, typed REST HTTP endpoints. This ensures cross-platform deployability across mobile browsers, progressive web apps (PWAs), and native wrappers.
2. **Deterministic-First with AI Fallback:** Core routing, spatial index lookups, and multi-criteria rankings are executed by deterministic, auditable algorithms (NetworkX graph traversal, Haversine spatial math, inverse min-max normalization). Deep learning and generative AI (Google Gemini 2.5 Flash) are employed strictly for tasks requiring multimodal perception (Tamil signboard OCR) or unstructured semantic inference (missing corridor reasoning), always subject to strict validation schemas.
3. **Graceful Degradation & Zero-Downtime Offline Resilience:** No external cloud dependency is a single point of failure. If the Gemini API or Supabase cloud database is unreachable or unconfigured, the system automatically falls back to internal regional transit dictionaries, deterministic road geometry calculations, and browser-local storage.
4. **Data Integrity & Transparent Uncertainty Taxonomy:** The system never obscures missing information behind fabricated synthetic values. Every computed journey is tagged with an explicit data provenance badge (`LEVEL 1: VALIDATED ROUTE`, `LEVEL 2: AI-ASSISTED ROUTE`, `LEVEL 3: AI-GEOGRAPHIC ESTIMATE`), allowing users to make informed travel decisions.

---

## 2. High-Level System Architecture Diagram

```mermaid
graph TD
    %% User Layer
    User([Commuter / Rural Traveler]) -->|Browser / Mobile Web| UI[Frontend Subsystem: React 18 + Vite]

    %% Frontend Subsystem
    subgraph Frontend [Frontend Application Tier]
        AppPage[Journey Planner: AppPage.jsx]
        SignboardPage[Signboard Vision: SignboardPage.jsx]
        MapComp[Geospatial Map: RoutezaMap.jsx]
        TimelineComp[Stage Breakdown: RoutezaTimeline.jsx]
        SearchComp[Autocomplete: LocationAutocomplete.jsx]
        SavedPage[Saved Journeys: SavedPage.jsx]
        ProfilePage[User Profile: ProfilePage.jsx]
        
        AuthCtx[AuthContext: Session State]
        SavedCtx[SavedJourneysContext: Offline State]
        ApiClient[Unified API Client: services/api.js]

        AppPage --> SearchComp
        AppPage --> MapComp
        AppPage --> TimelineComp
        AppPage --> ApiClient
        SignboardPage --> ApiClient
        SavedPage --> SavedCtx
        ProfilePage --> AuthCtx
    end

    %% Network Boundary
    ApiClient -->|REST HTTP: JSON & Multipart| Backend[Backend Application Tier: FastAPI]

    %% Backend Subsystem
    subgraph BackendEngine [Backend Processing Tier]
        Main[FastAPI App & Lifespan Loader: main.py]
        ApiRoutes[Core Router: api/routes.py]
        SupaRoutes[Cloud Telemetry Router: api/supabase_routes.py]
        
        DataLoader[Data Loader & Spatial Index: services/data_loader.py]
        RouteGen[Graph Route Generator: services/route_generator.py]
        RouteScorer[Multi-Criteria Scorer: services/route_scorer.py]
        AIEngine[AI Route Engine & Corridor Router: services/ai_route_engine.py]
        OCRService[Multimodal Vision OCR: services/ocr_service.py]
        TransService[Translation Service: services/translation_service.py]
        DestMatcher[Destination & Journey Matcher: services/destination_matcher.py]
        SupaService[Supabase Connector: services/supabase_service.py]

        Main --> ApiRoutes
        Main --> SupaRoutes
        ApiRoutes --> DataLoader
        ApiRoutes --> RouteGen
        ApiRoutes --> RouteScorer
        ApiRoutes --> AIEngine
        ApiRoutes --> OCRService
        ApiRoutes --> TransService
        ApiRoutes --> DestMatcher
        SupaRoutes --> SupaService
        RouteGen --> DataLoader
        RouteGen --> AIEngine
        RouteScorer --> DataLoader
        DestMatcher --> DataLoader
        DestMatcher --> OCRService
    end

    %% Data & Knowledge Base
    subgraph DataTier [Spatial Data & Knowledge Base]
        CensusMaster[(Census Master: 610 Locations)]
        TransitGraph[(Transit GraphML: 30 Hubs, 55 Edges)]
        BusStops[(OSM Bus Stops: 169 Stops)]
        RegionalDict[(Tamil Regional Transport Glossary)]

        DataLoader --> CensusMaster
        DataLoader --> TransitGraph
        DataLoader --> BusStops
        TransService --> RegionalDict
    end

    %% External Safe APIs
    subgraph ExternalCloud [External Safe APIs & Cloud Services]
        Gemini[Google Gemini 2.5 Flash API]
        OSRM[OSRM Driving Route Service]
        Supabase[(Supabase Cloud Auth & PostgreSQL)]

        AIEngine -.->|Structured Prompt| Gemini
        AIEngine -.->|Road Polyline| OSRM
        OCRService -.->|Multimodal Vision| Gemini
        TransService -.->|Neural Translation| Gemini
        SupaService -.->|PostgreSQL RLS| Supabase
        AuthCtx -.->|Client SDK| Supabase
    end
```

---

## 3. Subsystem Detailed Analysis

### 3.1 Frontend Subsystem (`frontend/src/`)
- **Core Technology:** React 18.3.1, Vite 5.4.21, React Router DOM v7.18.4, Leaflet 1.9.4, Lucide React icons.
- **Key Modules & Pages:**
  - `AppPage.jsx`: Primary journey planning interface. Features interactive origin/destination inputs with live auto-suggest, date/time pickers, preference toggle pills (Fastest, Cheapest, Least Waiting, Fewest Transfers, Balanced), candidate route comparison cards, interactive Leaflet route rendering, and stage-by-stage timelines.
  - `SignboardPage.jsx`: Mobile-first camera scanner and translation station. Includes image preview, crop/bounding box indicator, human-in-the-loop Tamil text correction field, multi-language selector (English, Malayalam, Telugu, Kannada, Hindi, Tamil), destination matching card, and safety disclaimers.
  - `LocationAutocomplete.jsx`: High-performance auto-suggest component searching across all 610 Census locations with keyboard navigation, match highlighting, and accessibility badges.
  - `RoutezaMap.jsx`: Geospatial Leaflet map component rendering validated bus stop markers, transfer interchange nodes, and decoded road routing polylines.
  - `RoutezaTimeline.jsx`: Chronological journey leg visualizer displaying boarding points, intermediate halts, alighting points, transfer dwell intervals, and bus operator route numbers.
  - `SavedPage.jsx` & `ProfilePage.jsx`: User journey bookmarks and preference management.
  - `api.js`: Unified API service client with resilient fetch wrappers, automatic localhost/proxy fallback, and client-side regional translation dictionaries.

### 3.2 Backend Subsystem (`backend/app/`)
- **Core Technology:** FastAPI 0.110+, Uvicorn 0.28+, Pydantic v2.6+, NetworkX 3.2+, Pandas 2.2+, NumPy 1.26+.
- **Key Services & Architecture:**
  - `main.py`: ASGI application lifecycle manager utilizing asynchronous context manager (`lifespan`) to preload the transit graph, spatial indices, and Census master into memory on server boot.
  - `config.py`: Centralized configuration management with pure-Python `.env` parsing, ensuring zero external secret leakage.
  - `services/data_loader.py`: Preloads and indexes `Madurai_Location_Master.csv` (610 locations), `Madurai_Location_Access_Integrated.csv`, `Madurai_Bus_Stops.csv` (169 stops), and `Madurai_Transit_Graph.graphml` (30 nodes, 55 edges). Computes Haversine distances, nearest graph hub lookups, and Taluk centroid anchors.
  - `services/route_generator.py`: Executes depth-limited simple path search ($H \le 8$), expands multi-route edge combinations, assembles composite rural feeder legs, and routes fallback queries to the AI Route Engine.
  - `services/route_scorer.py`: Applies inverse min-max normalization, evaluates available criteria across candidates, dynamically renormalizes preference weights when metrics are missing, and ranks routes.
  - `services/ai_route_engine.py`: Controlled AI route synthesis with Google Gemini 2.5 Flash. Enforces strict Pydantic JSON schema output and verifies every suggested intermediate stop against the Census location master before accepting.
  - `services/ocr_service.py`: Performs image format and dimension validation (PIL), isolates route numbers via regex, invokes Gemini Multimodal Vision OCR, and assesses image clarity.
  - `services/translation_service.py`: Translates recognized Tamil text into English, Malayalam, Telugu, Kannada, Hindi, and Tamil while preserving route numbers.
  - `services/destination_matcher.py`: Correlates recognized Tamil text with 610 Census locations and compares the detected bus destination against the traveler's planned journey.
  - `services/supabase_service.py`: Interfaces with Supabase PostgreSQL for telemetry and user profile synchronization.

---

## 4. End-to-End Sequence Diagrams

### 4.1 Route Recommendation Query Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Traveler
    participant UI as AppPage (React)
    participant API as FastAPI Router
    participant Gen as RouteGenerator
    participant DL as DataLoader
    participant AI as AIRouteEngine
    participant Scorer as RouteScorer
    participant Map as RoutezaMap

    Traveler->>UI: Selects Origin ("Kidaripatti"), Destination ("Usilampatti"), Preference ("Fastest")
    UI->>API: POST /recommend {"from": "Kidaripatti", "to": "Usilampatti", "preference": "Fastest"}
    API->>Gen: generate_candidate_routes("Kidaripatti", "Usilampatti")
    Gen->>DL: resolve_location("Kidaripatti") & resolve_location("Usilampatti")
    DL--Gen: Return Census records & nearest hubs (Melur, Usilampatti)
    
    alt Graph Path Exists between Hubs
        Gen->>DL: nx.all_simple_paths(graph, "Melur", "Usilampatti", cutoff=8)
        DL--Gen: Return raw simple paths
        Gen->>Gen: Expand edge combinations & assemble composite village feeder legs
        Gen->>DL: fetch_road_geometry(waypoints)
        DL--Gen: Return road polyline coordinates
    else No Direct Graph Path
        Gen->>AI: calculate_ai_routes("Kidaripatti", "Usilampatti")
        AI->>DL: Validate suggested intermediate stops against Census master
        AI--Gen: Return validated AI candidate corridors
    end

    Gen--API: Return CandidateRoutes (Level 1, 2, or 3)
    API->>Scorer: score_routes(candidates, preference="Fastest")
    Scorer->>Scorer: Identify available criteria (travel_time, transfers, walking)
    Scorer->>Scorer: Apply inverse min-max normalization: S_c(r) = 1 - (val - min)/(max - min)
    Scorer->>Scorer: Renormalize available preference weights & compute composite score
    Scorer->>Scorer: Sort by score DESC, travel_time ASC, rank assigned
    Scorer--API: Return RankedRoutes with scoring mode
    API--UI: 200 OK (RouteRecommendResponse JSON)
    UI->>Map: Render road polyline, stop markers, transfer interchanges
    UI->>Traveler: Display ranked route cards with verification status badges
```

### 4.2 Signboard OCR, Translation & Destination Match Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Traveler
    participant UI as SignboardPage (React)
    participant API as FastAPI Router
    participant OCR as SignboardOCRService
    participant Vision as Google Gemini Vision
    participant Trans as TranslationService
    participant Matcher as DestinationMatcher
    participant DL as DataLoader

    Traveler->>UI: Captures/Uploads photo of bus destination board
    UI->>API: POST /ocr/signboard (multipart/form-data)
    API->>OCR: extract_tamil_text(image_bytes, mime_type)
    OCR->>OCR: Validate image integrity (PIL, format, dimensions, size <= 10MB)
    
    alt Gemini API Configured & Online
        OCR->>Vision: Multimodal prompt with image bytes (Structured JSON)
        Vision--OCR: Return raw_tamil_text, route_numbers, clarity, confidence
    else Offline / Unconfigured
        OCR->>OCR: Fallback image parser & regional dictionary heuristic
    end

    OCR--API: Return SignboardOcrResponse
    API--UI: 200 OK (raw_tamil_text: "77B மதுரை", route_numbers: ["77B"])
    
    UI->>Traveler: Displays recognized text in Editable Review Input (Human-in-the-Loop)
    Traveler->>UI: Confirms/Corrects text, selects target language ("Malayalam")
    
    UI->>API: POST /translate/signboard {"tamil_text": "77B மதுரை", "target_language": "ml"}
    API->>Trans: translate_signboard("77B மதுரை", "ml")
    Trans--API: Return translated text ("77B മധുര"), preserved route number ("77B")
    API--UI: 200 OK (SignboardTranslateResponse)

    UI->>API: POST /signboard/match {"tamil_text": "77B மதுரை", "planned_destination": "Madurai"}
    API->>Matcher: match_signboard_to_network(tamil_text, planned_destination)
    Matcher->>DL: Correlate destination with Census master & transit graph nodes
    Matcher->>Matcher: Compare with active planned journey
    Matcher--API: Return comparison detail (Status: "MATCH_CONFIRMED", safety_warning)
    API--UI: 200 OK (SignboardMatchResponse)
    UI->>Traveler: Displays Match Confirmed badge, translated board, and conductor safety advice
```

---

## 5. Network Communication Protocols & Security Boundaries

| Layer / Interface | Protocol | Content Type | Security & Validation Controls |
| :--- | :--- | :--- | :--- |
| **Frontend to Backend** | HTTP/1.1 REST | `application/json`, `multipart/form-data` | CORS origin filtering (`localhost:5173`, `127.0.0.1:5173`), Pydantic v2 strict schema parsing, 10 MB payload limits |
| **Backend to Google Gemini** | HTTPS REST / gRPC | `application/json` | API key authentication via environment variable `GEMINI_API_KEY`, structured JSON schema enforcement, request timeouts (15s) |
| **Backend to OSRM** | HTTP REST | `application/json` | Strict coordinate string formatting, 3.0s request timeout with direct polyline fallback |
| **Frontend/Backend to Supabase** | HTTPS / WSS | `application/json` | PostgreSQL Row Level Security (RLS) policies, JWT user session authentication, service role authorization bypass for server telemetry |

