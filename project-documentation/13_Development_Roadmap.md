# ROUTEZA — Comprehensive 10-Phase Development Roadmap

**Document Identifier:** `ROUTEZA-DOC-13`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. Roadmap Overview & Phasing Strategy

The ROUTEZA development lifecycle is structured across ten distinct phases. To preserve system stability, existing verified modules are never rebuilt unnecessarily; future phases incrementally build upon the audited codebase.

```
+----------------------------------------------------------------------------------------------------+
|                                    10-PHASE DEVELOPMENT ROADMAP                                    |
+----------------------------------------------------------------------------------------------------+
| Phase 1: Existing Application Stabilization       [ COMPLETED & AUDITED ]                          |
| Phase 2: Dataset Preparation & Validation         [ COMPLETED & AUDITED ]                          |
| Phase 3: Transportation Graph Development         [ COMPLETED & AUDITED ]                          |
| Phase 4: Route Generation Algorithm               [ COMPLETED & AUDITED ]                          |
| Phase 5: Machine Learning Reliability Engine      [ PLANNED / NEXT STAGE ]                         |
| Phase 6: Multi-Criteria Ranking Optimization      [ COMPLETED & AUDITED ]                          |
| Phase 7: API, Vision & Map Integration            [ COMPLETED & AUDITED ]                          |
| Phase 8: UI/UX Optimization & Accessibility       [ PARTIALLY COMPLETED - ENHANCEMENTS IDENTIFIED ]|
| Phase 9: Rigorous Testing & Academic Verification [ COMPLETED - 54/54 TESTS PASSED ]               |
| Phase 10: Production Deployment & Viva Readiness  [ CURRENT STAGE ]                                |
+----------------------------------------------------------------------------------------------------+
```

---

## 2. Phase-by-Phase Detailed Specifications

### Phase 1 — Existing Application Stabilization
- **Status:** **Completed & Audited**
- **Objective:** Audit the baseline repository, fix broken endpoints, ensure dependency compatibility with Python 3.14 and Node.js 22, and establish clean linting and startup.
- **Tasks:**
  1. Inspect root and backend file trees; verify `requirements.txt` and `package.json`.
  2. Implement lifespan context manager in `main.py` for preloading datasets.
  3. Ensure CORS policies allow development frontend ports (`localhost:5173`, `127.0.0.1:5173`).
- **Required Files:** `backend/app/main.py`, `backend/app/config.py`, `frontend/vite.config.js`.
- **Expected Output:** API server boots with zero runtime errors; frontend compiles cleanly.
- **Completion Criteria:** `GET /health` returns status `ok`.

---

### Phase 2 — Dataset Preparation & Validation
- **Status:** **Completed & Audited**
- **Objective:** Curate, validate, and index empirical datasets across Madurai district.
- **Tasks:**
  1. Integrate Census 2011 location master (610 locations: 570 villages, 40 towns).
  2. Index OpenStreetMap bus stops (169 stops) with complete GPS coordinates.
  3. Implement spatial Haversine distance functions and 4-tier access classification.
  4. Anchor 138 villages with missing GPS coordinates to Taluk centroids.
- **Required Files:** `backend/data/*.csv`, `backend/app/services/data_loader.py`.
- **Expected Output:** Unified spatial index loaded into memory on server boot in $<2.0\text{s}$.
- **Completion Criteria:** `data_loader.load()` loads 610 nodes and 30 graph hubs without null pointer exceptions.

---

### Phase 3 — Transportation Graph Development
- **Status:** **Completed & Audited**
- **Objective:** Construct the directed transit multi-graph for Madurai district and surrounding taluk hubs.
- **Tasks:**
  1. Define 30 regional transit nodes (Madurai, Usilampatti, Thirumangalam, Melur, Vadipatti, etc.).
  2. Construct 55 directed edges representing verified TNSTC bus routes.
  3. Encode edge travel times and road distances in GraphML format.
- **Required Files:** `backend/data/Madurai_Transit_Graph.graphml`, `backend/data/Madurai_Transit_Graph_Edges.csv`.
- **Expected Output:** GraphML model readable by NetworkX and desktop GIS tools (QGIS).
- **Completion Criteria:** Multi-digraph verifies connectivity between all major taluk terminals.

---

### Phase 4 — Route Generation Algorithm
- **Status:** **Completed & Audited**
- **Objective:** Implement path discovery, candidate route generation, and composite rural feeder assembly.
- **Tasks:**
  1. Implement `nx.all_simple_paths` with cutoff horizon $H \le 8$ hops.
  2. Expand distinct bus service options across multi-route edges using Cartesian products.
  3. Assemble composite journeys connecting rural villages to nearest transit hubs.
  4. Integrate controlled AI/OSRM fallback for disconnected interior habitations.
- **Required Files:** `backend/app/services/route_generator.py`, `backend/app/services/ai_route_engine.py`.
- **Expected Output:** Up to 10 candidate routes generated per query with detailed stage breakdowns.
- **Completion Criteria:** Automated routing tests pass for village-to-village, village-to-town, and town-to-town queries.

---

### Phase 5 — Machine Learning Implementation (Planned / Next Stage)
- **Status:** **Planned / Detailed in Documentation**
- **Objective:** Collect arrival delay telemetry and train a supervised machine learning model for route reliability prediction.
- **Tasks:**
  1. Ingest departure and arrival logs from terminal timekeepers and crowd-sourced check-ins.
  2. Engineer 16 domain features (hour of day, peak hour, market day, weather, road class).
  3. Train LightGBM and Random Forest regressors to predict delay variance and Buffer Index ($BI$).
  4. Formulate the normalized reliability score $R_{\text{rel}}(r) \in [0.0, 1.0]$.
  5. Integrate $R_{\text{rel}}$ as the 6th criterion in `route_scorer.py`.
- **Required Files:** `backend/app/services/ml_reliability_engine.py`, model checkpoint `.pkl`.
- **Dependencies:** LightGBM, Scikit-learn, empirical arrival timestamps.
- **Expected Output:** Quantile regression model producing 95th percentile travel times and reliability indices.
- **Completion Criteria:** Cross-validated $R^2 \ge 0.75$, $\text{RMSE} \le 12.0\text{ minutes}$.

---

### Phase 6 — Multi-Criteria Ranking Optimization
- **Status:** **Completed & Audited**
- **Objective:** Formulate and implement the preference-based multi-criteria scoring engine.
- **Tasks:**
  1. Implement inverse min-max normalization (`lower-is-better`) with equal-value guardrails.
  2. Implement five user preference weighting vectors (Fastest, Cheapest, Least Waiting, Fewest Transfers, Balanced).
  3. Implement dynamic weight renormalization to handle unverified fares or undefined waiting times safely.
  4. Implement deterministic lexical sorting and tie-breaking.
- **Required Files:** `backend/app/utils/normalization.py`, `backend/app/services/route_scorer.py`.
- **Expected Output:** Ranked candidate routes with normalized scores $\in [0.0, 1.0]$.
- **Completion Criteria:** Unit tests in `test_scoring.py` pass with 100% assertion accuracy.

---

### Phase 7 — API, Vision & Map Integration
- **Status:** **Completed & Audited**
- **Objective:** Integrate Google Gemini multimodal vision OCR, translation, destination matching, and Leaflet mapping.
- **Tasks:**
  1. Implement `POST /ocr/signboard` with PIL image validation and route number regex extraction.
  2. Implement `POST /translate/signboard` across English, Malayalam, Telugu, Kannada, Hindi, and Tamil.
  3. Implement `POST /signboard/match` to compare detected destination with planned itinerary.
  4. Build responsive `RoutezaMap.jsx` Leaflet map with stop pins and road polylines.
  5. Build `SignboardPage.jsx` with camera capture and human-in-the-loop review input.
- **Required Files:** `ocr_service.py`, `translation_service.py`, `destination_matcher.py`, `RoutezaMap.jsx`, `SignboardPage.jsx`.
- **Expected Output:** Working camera OCR workflow and interactive geospatial map.
- **Completion Criteria:** Test suite `test_ocr_translation.py` (15 tests) passes cleanly.

---

### Phase 8 — UI/UX Optimization & Accessibility
- **Status:** **Partially Completed — Enhancements Identified**
- **Objective:** Enhance performance, mobile usability, and accessibility for rural commuters.
- **Tasks:**
  1. Code-split monolithic frontend bundle using `React.lazy()` to reduce chunk size below $200\text{ KB}$.
  2. Add front/back camera toggle in `SignboardPage.jsx`.
  3. Integrate HTML5 Web Speech Synthesis API to read out translated destinations aloud.
- **Required Files:** `frontend/src/App.jsx`, `frontend/src/pages/SignboardPage.jsx`.
- **Expected Output:** Faster initial load times and voice-assisted translation for non-literate travelers.

---

### Phase 9 — Rigorous Testing & Academic Verification
- **Status:** **Completed & Audited**
- **Objective:** Execute exhaustive automated unit, integration, and contract test suites.
- **Tasks:**
  1. Run 54 automated pytest test cases covering all edge conditions.
  2. Execute Vite production build and verify bundle integrity.
  3. Compile comprehensive test verification report (`TESTING_REPORT.md`).
- **Required Files:** `backend/tests/*.py`, `TESTING_REPORT.md`.
- **Expected Output:** 100% test pass rate (54 passed, 0 failed).
- **Completion Criteria:** Verified zero regressions across entire backend and frontend.

---

### Phase 10 — Production Deployment & Viva Readiness
- **Status:** **Current Active Stage**
- **Objective:** Package publication-grade academic project documentation, system architecture blueprints, and viva defense guides.
- **Tasks:**
  1. Generate complete 15-document technical repository guide in `project-documentation/`.
  2. Prepare final-year B.Tech project report with mathematical formulations and literature citations.
  3. Create viva defense presentation summary and guide Q&A sheet.
- **Required Files:** `project-documentation/*.md`.
- **Expected Output:** Complete, self-contained documentation enabling seamless academic defense and future engineering handover.

