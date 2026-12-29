# ROUTEZA — Comprehensive Project Gap Analysis & Priority Matrix

**Document Identifier:** `ROUTEZA-DOC-11`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. Master Gap Analysis Table

The following matrix contrasts the conceptual vision of ROUTEZA against the actual codebase implementation, identifying unfinished work, architectural risks, and required engineering enhancements.

| Module | Current Implementation Status | Missing Components & Deficiencies | Required Engineering Improvements | Priority Level |
| :--- | :--- | :--- | :--- | :---: |
| **Machine Learning Reliability Engine** | **Missing** (Analytical MCDM used; test guardrail blocks false reliability) | No locally trained regression model; no empirical arrival delay dataset | Collect arrival logs; train LightGBM/Random Forest regressor; integrate $R_{\text{rel}}$ into scoring formula | **Critical** |
| **Spatial Coordinates Coverage** | **Partially Implemented** (472/610 have GPS; 138 anchored to taluk centroids) | 138 rural revenue villages lack validated GPS coordinates in Census 2011 directory | Ingest village shapefiles from Tamil Nadu GIS / Survey of India; resolve missing coordinates | **High** |
| **Transit Fare & Headway Schedules** | **Partially Implemented** (Labeled `NOT_VERIFIED` & `NOT_DEFINED`; weights dynamically renormalized) | Complete stage-to-stage bus fare matrix and intermediate village timetable headways missing | Digitize TNSTC stage fare gazette; record morning/evening rural mini-bus departure frequencies | **High** |
| **Frontend Code Splitting & Performance** | **Implemented** (Vite builds in 22s; clean `dist/` output) | Monolithic JS bundle is 674 KB; may load sluggishly on 2G/3G rural networks | Implement dynamic `React.lazy()` imports for `SignboardPage`, `AboutPage`, and Leaflet map components | **Medium** |
| **Voice & Speech Accessibility** | **Missing** (Text-only translation across 5 Indian languages) | Audio read-out of translated bus destinations is absent | Integrate HTML5 Web Speech Synthesis API for audio output in Malayalam, Telugu, Kannada, Hindi | **Medium** |
| **Live Vehicle Tracking (AVL)** | **Missing** (No public API exists for rural TNSTC buses) | Real-time GPS bus location transponders | Integrate crowd-sourced commuter location beacons or state transport open API when released | **Low** |
| **Progressive Web App (PWA) Offline Caching** | **Partially Implemented** (API and auth fallbacks exist; map tiles require network) | Offline Leaflet tile caching via Service Worker | Implement Workbox service worker caching for offline map tiles and static assets | **Low** |

---

## 2. Priority Ranking & Task Sequencing Justification

```
+----------------------------------------------------------------------------------------------------+
|                                    IMPLEMENTATION SEQUENCING                                       |
+----------------------------------------------------------------------------------------------------+
|  Phase 1 (Immediate) ---> Academic Viva Defense Alignment & Honest Machine Learning Provenance     |
|  Phase 2 (Near-Term)  ---> Census Village Spatial Coordinate Ingestion (Resolve 138 Villages)      |
|  Phase 3 (Mid-Term)   ---> Empirical Arrival Log Logging & LightGBM Reliability Model Training     |
|  Phase 4 (Long-Term)  ---> Web Speech Synthesis & PWA Vector Tile Offline Caching                  |
+----------------------------------------------------------------------------------------------------+
```

### Priority 1: Critical — Academic Defense Alignment & ML Model Provenance
- **Why First:** In B.Tech project evaluations and guide reviews, claiming that an ML model is running when the source code only contains analytical formulas (`inverse_minmax` with NetworkX) will lead to immediate loss of credibility and viva failure. 
- **Immediate Resolution:** Document the system truthfully: ROUTEZA currently utilizes **Analytical Multi-Attribute Utility Theory (MCDM)** alongside **Foundation Model Multimodal Vision (Gemini 2.5 Flash)**. Frame the trained supervised ML reliability model as Phase 5 of the research roadmap, complete with the detailed mathematical formulations, feature pipelines, and evaluation metrics established in `05_Machine_Learning_Methodology.md`.

### Priority 2: High — Coordinate Resolution for 138 Rural Villages
- **Why Second:** 138 of 610 Census locations currently produce `LEVEL 3: AI-GEOGRAPHIC ESTIMATE` journeys because their coordinates are anchored to taluk centroids.
- **Immediate Resolution:** Ingest village shapefiles from the Survey of India or Tamil Nadu Directorate of Town and Country Planning (DTCP) to assign true centroids, upgrading all journeys to `LEVEL 1` or `LEVEL 2`.

### Priority 3: High — Empirical Transit Delay Logging & ML Model Training
- **Why Third:** To complete the transition from analytical scoring to empirical machine learning.
- **Immediate Resolution:** Deploy the crowd-sourced journey logging endpoint (`POST /supabase/history`) to collect real-world trip durations between Madurai, Usilampatti, and Melur. Train a LightGBM regressor on the 16 engineered features.

### Priority 4: Medium — Frontend Bundle Optimization
- **Why Fourth:** The 674 KB production bundle can be reduced below 200 KB by dynamically importing `SignboardPage.jsx` and `RoutezaMap.jsx`. This directly improves loading speed on budget mobile devices in rural areas.

