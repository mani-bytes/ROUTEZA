# ROUTEZA — Comprehensive Project Audit & Implementation Plan

**Date of Audit:** October 2026  
**Project Title:** ROUTEZA: An AI-Assisted Multilingual Public Transport Route Recommendation and Tamil Signboard Translation System for Rural and Semi-Urban Tamil Nadu  
**Target Region:** Madurai District, Tamil Nadu, India  
**Auditor:** Senior Full-Stack Developer, AI Engineer & GIS Specialist  

---

## 1. Executive Summary

ROUTEZA is designed to bridge critical transit accessibility and language barriers in rural and semi-urban Tamil Nadu (specifically Madurai district). It consists of two complementary subsystems:
1. **Multi-criteria Public Transport Route Recommendation:** Connecting 610 Census locations (570 rural villages, 40 towns) through a directed transit network graph (30 regional hubs, 55 verified edges), multi-criteria preference scoring (Travel Time, Fare, Waiting Time, Transfers, Walking Distance), and an AI/Geographic fallback engine.
2. **Multilingual Tamil Signboard OCR & Destination Translation:** Allowing travellers to capture or upload photos of Tamil bus destination signboards, extract Tamil text and route numbers with human-in-the-loop correction, translate to multiple Indian languages (English, Malayalam, Telugu, Kannada, Hindi), and match against the planned journey.

The project audit revealed that the **core transit routing and multi-criteria recommendation engine is solidly implemented and functional**, with 39 automated tests passing. However, the **Tamil Signboard OCR and Multilingual Translation module was completely missing**, interface language controls were absent, and root documentation files were incomplete.

---

## 2. Detailed Component Audit

### 2.1 Backend Architecture (`backend/`)
- **Framework:** FastAPI with Uvicorn, Pydantic v2, NetworkX, Pandas, NumPy.
- **Python Version:** Python 3.14.5.
- **Current Operational Status:** Operational. All 39 existing tests in `backend/tests/` passed.
- **Existing Endpoints:**
  - `GET /` — Root API information.
  - `GET /health` — Health status.
  - `GET /preferences` — Supported routing preference modes.
  - `GET /locations` — List of all 610 Census locations.
  - `GET /locations/search` — Search with prefix, substring, and fuzzy matching.
  - `GET /coverage` — District-wide accessibility statistics (610 locations, 472 with coordinates, 138 unresolved).
  - `GET /candidate-routes` & `POST /candidate-routes` — Raw candidate transit journeys.
  - `POST /ai/candidate-routes` — Dedicated AI/Geographic route generation.
  - `POST /recommend` — Preference-weighted ranking and route scoring.
  - `GET /supabase/status`, `POST /supabase/history` — Supabase database telemetry.
- **Missing / Broken Endpoints:**
  - `POST /ocr/signboard` — **MISSING**. Must handle image upload (JPEG/PNG/WEBP, size limit 10MB), validate images, call Gemini multimodal OCR for Tamil script extraction, extract route numbers and clarity assessment.
  - `POST /translate/signboard` — **MISSING**. Must translate corrected Tamil text into target languages (English, Malayalam, Telugu, Kannada, Hindi) preserving numerals and route IDs.
  - `POST /signboard/match` — **MISSING**. Must match recognized text against Madurai Census locations and compare with planned journey destination.

### 2.2 Frontend Architecture (`frontend/`)
- **Framework:** React 18.3.1, Vite 5.4.21, React Router DOM v7, Leaflet 1.9.4, Lucide React icons.
- **Current Operational Status:** Compiles and builds cleanly (`dist/` created in 11.9s).
- **Existing Features:**
  - Journey planner with origin/destination autocomplete across all 610 Census locations.
  - Location swap, travel date, departure time, and 5 preference modes (Fastest, Cheapest, Least Waiting, Fewest Transfers, Balanced).
  - Interactive Leaflet map with stop markers, transfer nodes, and road polylines.
  - Chronological journey timeline breakdown.
  - Verified vs Estimated vs Geographic Uncertainty badge system.
  - Saved journeys context and Supabase authentication with local demo fallback.
- **Missing / Broken Frontend Features:**
  - **Signboard Camera / OCR Interface:** Completely missing from the navigation and pages.
  - **Tamil OCR Correction Modal / Card:** Missing human-in-the-loop review step.
  - **Multilingual Translation View:** Missing side-by-side Tamil and translated output.
  - **Journey Destination Match Banner:** Missing comparison between captured signboard and current route destination.
  - **Language Selector:** Missing UI toggle for preferred translation/interface language.

### 2.3 Datasets and Verified Metrics
All files in `backend/data/` were audited against actual data content:

| Dataset File | Rows | Columns | Verified Contents & Data Quality Notes |
| :--- | :--- | :--- | :--- |
| `Madurai_Bus_Stops.csv` | 169 | 10 | 169 mapped bus stops from OSM/field survey. All have valid GPS coords. 75 have unnamed stop tags. |
| `Madurai_Location_Access_Integrated.csv` | 610 | 14 | Master accessibility table. 472 have GPS coords; 138 villages have null coords. Identifies nearest bus stop within 1km, 2km, 5km thresholds. |
| `Madurai_Location_Master.csv` | 610 | 8 | Complete 2011 Census listing (570 villages, 40 towns) with state, district, subdistrict, and census location codes. |
| `Madurai_Locations_with_Nearby_Bus_Stops.csv` | 610 | 14 | Precomputed exact name matches between Census villages and bus stops. |
| `Madurai_Transit_Graph.graphml` | 30 nodes | 55 edges | Directed transit graph of Madurai regional network and connecting inter-town hubs. |
| `Madurai_Transit_Graph_Edges.csv` | 55 | 23 | Graph edge data. `travel_time_minutes` present on 46 edges; `fare` is explicitly marked `NOT_VERIFIED`; `waiting_time_minutes` is explicitly marked `NOT_DEFINED`. |
| `Madurai_Transit_Route_Master_Connected.csv` | 26 | 8 | Curated TNSTC bus routes connecting Madurai and surrounding taluk hubs. |

### 2.4 Integrity and Missing Data Handling
- **Fares & Waiting Times:** The underlying transit dataset currently lacks verified fare tables and waiting-time schedules for rural services. The existing code correctly labels missing fare as `NOT_VERIFIED` and missing waiting time as `NOT_DEFINED`, gracefully renormalizing remaining criteria without inventing fake prices.
- **Uncertainty Labelling:** When a route cannot be found in the local transit graph, the system uses AI/geographic road corridor reasoning, explicitly flagging results as `LEVEL 2: AI-ASSISTED ROUTE` or `LEVEL 3: AI-GEOGRAPHIC ESTIMATE` with disclaimers that bus service is unverified.
- **No Hallucination Policy:** The AI engine validates intermediate stops against the Census and transit master before accepting candidate paths.

---

## 3. Ordered Implementation Checklist

- [x] **Phase 1: Repository Audit & Verification**
  - [x] Inspect all frontend, backend, dataset, and configuration files.
  - [x] Run existing test suite (39/39 passed).
  - [x] Test frontend build (successful with Vite).
  - [x] Verify dataset schemas, sample counts, and null distributions.
  - [x] Generate `PROJECT_AUDIT.md`.

- [ ] **Phase 2: Complete Backend OCR & Translation Services**
  - [ ] Implement `backend/app/services/ocr_service.py` with:
    - Image validation (MIME types: image/jpeg, image/png, image/webp; max size 10MB).
    - Image pre-processing and region bounding.
    - Google Gemini Multimodal Vision API integration for Tamil script recognition.
    - Deterministic extraction of route numbers, numerals, and Tamil town names.
    - Graceful offline fallback / test mode when API key is unconfigured.
  - [ ] Implement `backend/app/services/translation_service.py` with:
    - Multilingual translation to English, Malayalam, Telugu, Kannada, Hindi.
    - Rule-based preservation of digits, route codes, and transport abbreviations.
    - Local dictionary for Madurai region transit terms and place names.
  - [ ] Implement `backend/app/services/destination_matcher.py` with:
    - Fuzzy and phonetic matching of recognized Tamil/translated destination names against 610 Census locations and transit hubs.
    - Comparison with planned journey destination.
    - Clear safety disclaimers (never advise boarding purely on uncertain OCR).
  - [ ] Add Pydantic schemas in `backend/app/models/schemas.py` for OCR, translation, and matching.
  - [ ] Expose endpoints in `backend/app/api/routes.py`:
    - `POST /ocr/signboard`
    - `POST /translate/signboard`
    - `POST /signboard/match`
    - `GET /signboard/sample-boards` (curated test signboard images/texts for testing).

- [ ] **Phase 3: Frontend Signboard Camera & Translation Module**
  - [ ] Create `frontend/src/components/SignboardScanner.jsx`:
    - Photo capture via device camera and file upload drag-and-drop.
    - Image preview with client-side validation and crop/bounding box indicator.
    - Loading states with progress animation.
  - [ ] Create `frontend/src/components/SignboardOcrReview.jsx`:
    - Side-by-side presentation of captured board, recognized Tamil text, and editable input field for user correction.
  - [ ] Create `frontend/src/components/SignboardTranslationResult.jsx`:
    - Target language selector (English, Malayalam, Telugu, Kannada, Hindi).
    - Side-by-side display of Tamil text and translated destination.
    - Matched destination card with distance and route comparison.
    - Explicit safety warnings and uncertainty badges.
  - [ ] Create `frontend/src/pages/SignboardPage.jsx` and integrate into `RoutezaNavbar.jsx` and `App.jsx` routing (`/signboard`).
  - [ ] Connect journey planning with signboard: "Scan Bus Board" button inside route cards and timeline to verify if the approaching bus matches the planned journey destination!

- [ ] **Phase 4: Automated Testing & Verification**
  - [ ] Add unit tests in `backend/tests/test_ocr_translation.py`:
    - Image format validation (valid vs invalid formats).
    - File size limits.
    - Tamil text extraction.
    - Multilingual translation across supported languages.
    - Preservation of route numbers and numerals.
    - Destination matching and confidence scoring.
    - Error handling on unreadable or blurry inputs.
  - [ ] Run complete test suite and record outcomes.

- [ ] **Phase 5: Research Documentation Suite**
  - [ ] Create/update root `README.md`.
  - [ ] Create `ARCHITECTURE.md`.
  - [ ] Create `METHODOLOGY.md`.
  - [ ] Create `DATASET_DOCUMENTATION.md`.
  - [ ] Create `TESTING_REPORT.md`.
  - [ ] Create `RESEARCH_LIMITATIONS.md`.
  - [ ] Ensure `.env.example` in root, backend, and frontend.
