# ROUTEZA — System Architecture & Component Design

**Project Title:** ROUTEZA: An AI-Assisted Multilingual Public Transport Route Recommendation and Tamil Signboard Translation System for Rural and Semi-Urban Tamil Nadu  
**Target Region:** Madurai District, Tamil Nadu, India  
**Target Population:** Commuters, villagers, non-Tamil speaking travellers, and interstate visitors  

---

## 1. High-Level Architectural Overview

ROUTEZA is structured as a decoupled full-stack geospatial transit intelligence and computer-vision platform. The system operates without hard external lock-in: verified local graphs provide offline routing, deterministic algorithms handle multi-criteria ranking, and multimodal AI services provide graceful fallback for unmapped rural routes and Tamil script translation.

```mermaid
graph TD
    User([Traveler / Commuter]) -->|Browser / Mobile Web| Frontend[React + Vite Frontend Application]
    
    subgraph Frontend Subsystem
        AppPage[Journey Planner UI]
        MapComp[Interactive Leaflet Map]
        TimelineComp[Stage Timeline]
        SignboardPage[Signboard OCR & Translation]
        AuthContext[Auth & Session Store]
        SavedContext[Saved Journeys Store]
    end

    Frontend -->|REST HTTP / JSON & Multipart| Backend[FastAPI Backend Application]

    subgraph Backend Core Engine
        Router[FastAPI API Router]
        DataLoader[Data Loader & GIS Index]
        RouteGen[Graph Route Generator]
        Scorer[Multi-Criteria Preference Scorer]
        AIEngine[AI Route Engine & OSRM Router]
        OCRService[Signboard OCR Service]
        TransService[Multilingual Translation Service]
        Matcher[Destination Matcher & Safety Validator]
    end

    subgraph Data & Knowledge Base
        CensusData[(Census 2011 Locations: 610 Nodes)]
        GraphML[(Madurai Transit Graph: 30 Hubs, 55 Edges)]
        BusStops[(OSM Mapped Bus Stops: 169 Stops)]
        RegionalDict[(Tamil Regional Transport Glossary)]
    end

    subgraph External Safe APIs
        Gemini[Google Gemini 2.5 Flash]
        OSRM[OSRM Road Routing Engine]
        Supabase[(Supabase Cloud Database & Auth)]
    end

    DataLoader --> CensusData
    DataLoader --> GraphML
    DataLoader --> BusStops
    RouteGen --> DataLoader
    Scorer --> DataLoader
    AIEngine --> Gemini
    AIEngine --> OSRM
    OCRService --> Gemini
    TransService --> Gemini
    TransService --> RegionalDict
    Matcher --> DataLoader
    Backend --> Supabase
```

---

## 2. Frontend Subsystem Architecture (`frontend/`)

Built with React 18, Vite, and Leaflet, the frontend delivers a responsive interface across mobile phones, tablets, and desktop workstations.

### 2.1 Navigation & Pages
1. **`AppPage.jsx` (Journey Planner):**
   - Origin and Destination autocomplete across all 610 Census locations (570 villages, 40 towns).
   - Date, departure time, and multi-criteria routing preference pills (Fastest, Cheapest, Least Waiting, Fewest Transfers, Balanced).
   - Verification status badges: `Verified Transit Route` (green), `AI-Assisted Candidate` (blue), and `Geographic Estimate` (amber).
   - Interactive Leaflet map displaying intermediate bus stops, transfer hubs, and road polylines.
   - Stage-by-stage chronological timeline.
   - One-click "Verify Bus Signboard" action that links active journey context directly to the signboard scanner.
2. **`SignboardPage.jsx` (Signboard OCR & Multilingual Translation):**
   - Direct camera photo capture and drag-and-drop image upload (JPEG, PNG, WEBP up to 10 MB).
   - Curated sample signboard test ribbon for immediate demonstration.
   - Human-in-the-loop review interface: displays recognized Tamil text in an editable text field to allow travellers to fix any OCR discrepancies before translation.
   - Multilingual script selector: English, Malayalam (മലയാളം), Telugu (తెలుగు), Kannada (ಕನ್ನಡ), Hindi (हिन्दी), Tamil.
   - Side-by-side presentation of raw Tamil signboard text and translated destination.
   - Destination Network Matcher: checks whether the bus is serving the traveler's planned journey, an intermediate via point, or a different destination.
   - Prominent mandatory safety disclaimers.
3. **`SavedPage.jsx`:** Offline-accessible saved journeys stored via React context.
4. **`ProfilePage.jsx` & Authentication:** Supabase cloud authentication with automatic local storage fallback for demo and offline use.

---

## 3. Backend Subsystem Architecture (`backend/`)

Built with FastAPI (Python 3.14), Pydantic v2, NetworkX, and Pandas.

```mermaid
sequenceDiagram
    autonumber
    actor Traveler
    participant UI as Frontend (React)
    participant API as FastAPI Router
    participant Loader as DataLoader (GIS)
    participant Graph as NetworkX Transit Graph
    participant Scorer as Multi-Criteria Scorer
    participant AI as AI Route Engine (Gemini)

    Traveler->>UI: Selects Origin & Destination (e.g. Vadipatti -> Poolampatti)
    UI->>API: POST /recommend {from, to, date, time, preference}
    API->>Loader: resolve_location(from) & resolve_location(to)
    Loader-->>API: Location metadata, coordinates & transit hub anchors
    
    alt Verified Transit Graph Connection Exists
        API->>Graph: all_simple_paths(origin_hub, dest_hub, cutoff=8)
        Graph-->>API: Candidate transit graph paths
    else No Direct Graph Path (Rural Village / Unmapped Corridor)
        API->>AI: calculate_ai_routes(origin, destination, preference)
        AI-->>API: Validated multi-hop journey with uncertainty warnings
    end

    API->>Scorer: score_routes(candidate_routes, preference)
    Scorer-->>API: Preference-weighted ranked routes + scoring_mode
    API-->>UI: RouteRecommendResponse (ranked candidates, geometries, metrics)
    UI-->>Traveler: Visualizes Map, Stages, and Verification Badges
```

### 3.1 Core Services
- **`DataLoader` (`app/services/data_loader.py`):**
  - Ingests and cross-references Census 2011 records with OSM bus stop coordinates.
  - Implements Haversine distance computations to identify transit access points within 1 km, 2 km, and 5 km thresholds.
  - Resolves geographic coordinates using a 4-tier hierarchy: Census GPS $\to$ Known Town Coordinates $\to$ Transit Graph Hub Coordinates $\to$ Taluk Centroid Anchors.
- **`RouteGenerator` (`app/services/route_generator.py`):**
  - Searches directed transit graph paths using NetworkX depth-limited search (`all_simple_paths`).
  - Assembles composite rural-to-urban journeys: Origin Village $\to$ Local Feeder $\to$ Transit Hub $\to$ Inter-town Transit $\to$ Destination Hub $\to$ Destination Village.
  - Seamlessly delegates to `AIRouteEngine` when local graph edges are disconnected.
- **`RouteScorer` (`app/services/route_scorer.py`):**
  - Evaluates candidate paths against 5 user preferences: Fastest, Cheapest, Least Waiting, Fewest Transfers, Balanced.
  - Applies inverse min-max normalization: $S_c(x) = 1 - \frac{x - \min(x)}{\max(x) - \min(x)}$ (higher score for lower travel time/fare/transfers).
  - Renormalizes weights when dominant criteria (such as fare or waiting time) are unavailable in the source dataset.
- **`SignboardOcrService` (`app/services/ocr_service.py`):**
  - Validates image integrity, dimensions, MIME types (`image/jpeg`, `image/png`, `image/webp`), and file size ($\le 10$ MB).
  - Queries Google Gemini multimodal vision model with a structured Tamil OCR prompt.
  - Extracts Tamil script, isolates bus route numbers (e.g. 77B, 4A) using regular expressions, and calculates an extraction certainty confidence score.
  - Provides a safe offline manual-entry fallback when no API key is provided.
- **`TranslationService` (`app/services/translation_service.py`):**
  - Translates recognized Tamil text into English, Malayalam, Telugu, Kannada, and Hindi.
  - Enforces strict preservation of route digits and abbreviations.
  - Includes an offline regional dictionary for Madurai district towns, villages, and transit terms (`பேருந்து`, `நிலையம்`, `வழியாக`, `விரைவு`).
- **`DestinationMatcher` (`app/services/destination_matcher.py`):**
  - Correlates extracted signboard text with the 610 Census locations and 30 transit hubs using Tamil script matching and fuzzy string distance.
  - Cross-references the matched destination with the traveler's active journey plan.
  - Generates clear travel advisory alerts: Confirmed Match, Route Intermediate Stop, or Destination Mismatch Warning.

---

## 4. API Endpoints Reference

| Method | Endpoint | Description | Response Model |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | API basic identity and version | `RootResponse` |
| `GET` | `/health` | Health check endpoint | `HealthResponse` |
| `GET` | `/preferences` | List supported routing optimization modes | `PreferencesResponse` |
| `GET` | `/locations` | List all 610 Madurai Census location names | `LocationsResponse` |
| `GET` | `/locations/search` | Search Census locations by prefix, substring, or fuzzy match | `LocationSearchResponse` |
| `GET` | `/coverage` | District-wide transit accessibility statistics | `CoverageResponse` |
| `GET` | `/candidate-routes` | Compute candidate transit paths via query parameters | `CandidateRoutesResponse` |
| `POST` | `/candidate-routes` | Compute candidate transit paths via JSON body | `CandidateRoutesResponse` |
| `POST` | `/ai/candidate-routes` | Dedicated AI/Geographic route calculation | `CandidateRoutesResponse` |
| `POST` | `/recommend` | Multi-criteria preference ranking and route recommendations | `RouteRecommendResponse` |
| `GET` | `/languages` | Supported Indian languages for signboard translation | `SupportedLanguagesResponse` |
| `POST` | `/ocr/signboard` | Upload signboard image and extract Tamil text | `SignboardOcrResponse` |
| `POST` | `/translate/signboard` | Translate recognized Tamil text into target language | `SignboardTranslateResponse` |
| `POST` | `/signboard/match` | Correlate signboard destination with network and planned journey | `SignboardMatchResponse` |
| `GET` | `/signboard/samples` | Curated sample Tamil bus signboards for demo and testing | `SampleSignboardsResponse` |
| `GET` | `/supabase/status` | Supabase database operational status | JSON Status |
| `POST` | `/supabase/history` | Log journey query to user travel history | JSON Status |

---

## 5. Security & Privacy Architecture

1. **Zero Secret Leakage:**
   - API keys (`GEMINI_API_KEY`, `SUPABASE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) are stored exclusively in server-side environment variables (`.env`).
   - The frontend Vite bundle only receives `VITE_API_BASE_URL` and the public Supabase anon key.
2. **Input Sanitization & Upload Safety:**
   - Image uploads are strictly checked for valid image headers using PIL verification before processing.
   - File size is capped at 10 MB to prevent resource exhaustion attacks.
   - Text inputs are normalized to avoid injection and malformed queries.
3. **CORS Restrictions:**
   - Restricted to authorized development and staging frontend origins (`localhost:3000`, `localhost:5173`, `127.0.0.1:5173`).
