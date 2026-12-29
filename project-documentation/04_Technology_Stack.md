# ROUTEZA — Complete Technology Stack & Toolchain Analysis

**Document Identifier:** `ROUTEZA-DOC-04`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. Complete Technology Inventory

Every technology listed below was empirically verified through codebase inspection across `backend/requirements.txt`, `backend/app/`, `frontend/package.json`, `frontend/src/`, and database migration scripts.

```
+----------------------------------------------------------------------------------------------------+
|                                      ROUTEZA TECHNOLOGY STACK                                      |
+----------------------------------------------------------------------------------------------------+
| Presentation Tier: React 18.3.1 | Vite 5.4.21 | React Router DOM 7.18.4 | Leaflet 1.9.4 | Lucide   |
| Computation Tier:  FastAPI 0.110 | Uvicorn 0.28 | Pydantic v2.6 | Python 3.14.5                    |
| Graph & GIS Tier:  NetworkX 3.2.1 | Pandas 2.2.0 | NumPy 1.26.4 | GraphML | OSRM Engine           |
| Vision & AI Tier:  Google Gemini 2.5 Flash (Multimodal OCR & Translation) | Regional Dictionary    |
| Persistence Tier:  Supabase Cloud PostgreSQL | Row Level Security (RLS) | LocalStorage Fallback   |
| Testing & QA Tier: Pytest 9.1.1 | Starlette TestClient | AnyIO 4.15 | Automated Verification Suite |
+----------------------------------------------------------------------------------------------------+
```

---

## 2. Exhaustive Technology Stack Table

| Technology | Purpose | Where It Is Used | Why It Is Used | Implementation Status |
| :--- | :--- | :--- | :--- | :--- |
| **Python 3.14.5** | Core backend runtime environment | Entire `backend/` engine | High-performance execution, native async IO, superior scientific and geospatial ecosystem | **Currently Implemented** |
| **FastAPI 0.110+** | High-performance asynchronous REST API framework | `backend/app/main.py`, `backend/app/api/routes.py` | Native async support, automatic OpenAPI (Swagger) documentation, dependency injection, and high throughput | **Currently Implemented** |
| **Pydantic v2.6+** | Data validation, domain modeling, and schema serialization | `backend/app/models/schemas.py` | Blazing-fast Rust-based data validation, strict JSON schema generation, type safety, and clean error messages | **Currently Implemented** |
| **NetworkX 3.2+** | Directed multi-graph data modeling and path traversal | `backend/app/services/route_generator.py` | Mature graph data structures, native GraphML serialization, depth-limited `all_simple_paths` traversal | **Currently Implemented** |
| **Pandas 2.2+** | Tabular data manipulation, CSV ingestion, and vector math | `backend/app/services/data_loader.py`, `route_scorer.py` | Efficient vectorized filtering across 610 Census habitations and multi-criteria normalization | **Currently Implemented** |
| **NumPy 1.26+** | Numerical operations and array indexing | `backend/app/utils/normalization.py` | Vectorized math, NaN handling, and array transformation for inverse min-max normalization | **Currently Implemented** |
| **Uvicorn 0.28+** | Lightning-fast ASGI production web server | `backend/run.py` | Production-grade asynchronous request handling with auto-reloading during development | **Currently Implemented** |
| **HTTPX 0.27+** | Asynchronous and synchronous HTTP client | `backend/app/services/ai_route_engine.py`, `ocr_service.py` | Modern HTTP client supporting connection pooling, timeouts, and REST requests to Gemini and OSRM | **Currently Implemented** |
| **Pytest 9.1+** | Automated testing framework | `backend/tests/` (54 automated test cases) | Parametrized test execution, modular fixtures, detailed tracebacks, and comprehensive assertion reporting | **Currently Implemented** |
| **React 18.3.1** | Component-based interactive UI library | Entire `frontend/src/` | Declarative virtual DOM, modular state hooks (`useState`, `useEffect`, `useContext`), component reusability | **Currently Implemented** |
| **Vite 5.4.21** | Modern next-generation frontend build tool | `frontend/vite.config.js` | Near-instant Hot Module Replacement (HMR), lightning-fast Rollup-based production builds (22s) | **Currently Implemented** |
| **React Router DOM 7.18.4** | Client-side routing and page navigation | `frontend/src/App.jsx` | Declarative route protection, dynamic navigation, client-side history management without page refreshes | **Currently Implemented** |
| **Leaflet 1.9.4** | Mobile-friendly interactive geospatial mapping | `frontend/src/components/RoutezaMap.jsx` | Lightweight, open-source mapping engine without vendor lock-in or expensive commercial API keys | **Currently Implemented** |
| **Lucide React 0.350+** | Modern icon set for intuitive UI semantics | Throughout all frontend pages and components | Crisp SVG iconography representing buses, transfers, walking, arrows, alerts, and navigation actions | **Currently Implemented** |
| **OSRM Engine** | Open-source road network routing engine | `backend/app/services/data_loader.py` | Computes realistic driving geometries and road distances along highway corridors without Google Maps charges | **Currently Implemented** |
| **Google Gemini 2.5 Flash** | Multimodal computer vision & neural translation API | `backend/app/services/ocr_service.py`, `translation_service.py` | State-of-the-art multimodal vision capability for complex regional scripts (Tamil) and Indian languages | **Configured & Conditionally Used** (Runs live when API key is provided; graceful offline fallback when key is absent) |
| **Supabase (PostgreSQL + Auth)** | Cloud database, Row Level Security, and JWT user auth | `backend/app/services/supabase_service.py`, `frontend/src/services/supabase.js` | Cloud-hosted PostgreSQL with built-in user authentication, RLS security policies, and real-time synchronization | **Configured & Conditionally Used** (Fully functional when credentials are set; automatic LocalStorage fallback when unconfigured) |

---

## 3. Technology Categorization & Provenance

### 3.1 Category 1: Currently Implemented & Verified in Production
These technologies are deeply integrated and execute directly in the running codebase:
- **FastAPI, Uvicorn, Pydantic v2:** Powering all 14 API endpoints with strict validation.
- **NetworkX, Pandas, NumPy:** Ingesting 610 Census locations, 169 bus stops, and 55 transit edges.
- **React 18, Vite 5, React Router v7, Leaflet 1.9:** Rendering the complete user interface, responsive map, autocomplete search, and signboard camera workflow.
- **OSRM Public Gateway:** Decoding road geometry polylines for candidate routes.
- **Pure-Python Regional Transit Glossaries:** Providing instant, zero-latency translations for major Madurai transit hubs and keywords offline.

### 3.2 Category 2: Configured, Integrated, and Conditionally Active
These technologies are fully coded and tested, but dynamically activate based on environment variable configuration:
- **Google Gemini API (`gemini-2.5-flash`):** Fully integrated in `ocr_service.py`, `translation_service.py`, and `ai_route_engine.py`. Activated by providing `GEMINI_API_KEY` in `backend/.env`. When omitted, comprehensive offline regional transit dictionaries and deterministic road corridor calculators engage automatically.
- **Supabase Cloud PostgreSQL & Auth (`@supabase/supabase-js`, `supabase-py`):** Fully configured with database schema (`supabase_schema.sql`), user triggers, and RLS policies. Activated by setting `SUPABASE_URL` and `SUPABASE_KEY`. When omitted, `AuthContext.jsx` and `SavedJourneysContext.jsx` automatically manage user state via browser `localStorage`.

### 3.3 Category 3: Recommended Technologies for Next-Phase Expansion
Based on architectural analysis, the following technologies are recommended for future milestones:
- **LightGBM / XGBoost / Scikit-Learn:** For training the Phase 5 Route Reliability Prediction Regressor once empirical delay logs or crowd-sourced arrival timestamps are collected.
- **Redis (In-Memory Key-Value Cache):** To replace the disk/memory cache in `ai_route_engine.py` for distributed multi-user deployments.
- **PostGIS (Spatial Extension for PostgreSQL):** To migrate the local CSV spatial queries (`haversine_km`) to database-level indexing (`ST_DWithin`, `ST_Distance`) if scaling beyond Madurai district to all 38 districts of Tamil Nadu.
- **Workbox / PWA Service Worker:** To cache frontend assets and Leaflet map tiles for complete offline operation in areas with zero mobile cellular coverage.

---

## 4. Architectural Justification of Technology Choices

### 4.1 Why FastAPI Over Django or Flask?
- **Asynchronous IO Performance:** FastAPI is built on Starlette and Uvicorn, providing asynchronous concurrency essential for handling external calls to Gemini Vision and OSRM without blocking incoming route search requests.
- **Automatic Type Safety & Documentation:** Pydantic models automatically validate incoming requests and generate interactive OpenAPI documentation (`/docs` and `/redoc`), eliminating documentation drift.
- **Lightweight Footprint:** Unlike Django, FastAPI does not impose an unnecessary monolithic ORM or template engine on a project designed for headless API consumption.

### 4.2 Why React 18 + Vite Over Next.js?
- **Target Deployment Context:** ROUTEZA is designed as a lightweight Single Page Application (SPA) that can be served from low-cost static object storage or packaged into mobile wrappers (Capacitor/Cordova) for rural passengers.
- **No Heavy Server-Side Rendering (SSR) Overhead:** SSR with Next.js requires active Node.js server maintenance. A static Vite bundle (`dist/` created in 22s) can be hosted anywhere with zero server maintenance.
- **Instant Development Feedback:** Vite's native ES module Hot Module Replacement provides sub-second update cycles during UI development.

### 4.3 Why Leaflet Over Google Maps JavaScript SDK?
- **Zero API Quota Incurred:** Commercial map SDKs (Google Maps JavaScript API) charge substantial per-load fees ($7 per 1,000 map loads), which is economically unsustainable for public service tools in developing regions.
- **Lightweight Open-Source Ecosystem:** Leaflet weighs only ~40 KB gzipped, loads instantly on 3G mobile networks, and renders OpenStreetMap tiles without proprietary vendor restrictions.

### 4.4 Why NetworkX Over Low-Level Adjacency Matrices?
- **Algorithmic Expressiveness:** NetworkX provides robust, battle-tested implementations of graph search (`all_simple_paths`, `has_path`, `shortest_path`) with native support for multi-digraphs where multiple distinct bus routes connect the same pair of towns.
- **Standardized Serialization:** Native GraphML export/import allows the transit network to be visualized, edited, and audited in standard desktop GIS software such as Gephi or QGIS.

