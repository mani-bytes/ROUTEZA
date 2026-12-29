# ROUTEZA — Comprehensive Feature Implementation Analysis & UI/UX Audit

**Document Identifier:** `ROUTEZA-DOC-10`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. Feature Implementation Matrix

Every feature in the ROUTEZA repository was audited against working source code, automated test suites, and frontend components:

| Feature Identifier | Feature Description | Module / File | Verified Status |
| :--- | :--- | :--- | :--- |
| **F-01** | Census Location Autocomplete (610 settlements) | `LocationAutocomplete.jsx`, `routes.py` | **Fully Implemented** |
| **F-02** | Multi-Criteria Preference Optimization (6 modes) | `route_scorer.py`, `AppPage.jsx` | **Fully Implemented** |
| **F-03** | Directed Transit Graph Path Discovery ($H \le 8$) | `route_generator.py` | **Fully Implemented** |
| **F-04** | Composite Rural Feeder Assembly | `route_generator.py` | **Fully Implemented** |
| **F-05** | Dynamic Weight Renormalization for Missing Data | `route_scorer.py` | **Fully Implemented** |
| **F-06** | Interactive Geospatial Transit Map (Leaflet with ResizeObserver) | `RoutezaMap.jsx` | **Fully Implemented** |
| **F-07** | Chronological Journey Stage Breakdown | `RoutezaTimeline.jsx` | **Fully Implemented** |
| **F-08** | Provenance Uncertainty Badges (Levels 1, 2, 3) | `schemas.py`, `AppPage.jsx` | **Fully Implemented** |
| **F-09** | Tamil Bus Signboard Multimodal OCR | `ocr_service.py`, `SignboardPage.jsx` | **Fully Implemented** |
| **F-10** | Bus Route Number Isolation (Regex Engine) | `ocr_service.py` | **Fully Implemented** |
| **F-11** | Human-in-the-Loop OCR Text Review Field | `SignboardPage.jsx` | **Fully Implemented** |
| **F-12** | Multilingual Translation (En, Ml, Te, Kn, Hi, Ta) | `translation_service.py` | **Fully Implemented** |
| **F-13** | Signboard Destination Matcher & Safety Alerts | `destination_matcher.py` | **Fully Implemented** |
| **F-14** | Offline Regional Transit Dictionaries | `api.js`, `translation_service.py` | **Fully Implemented** |
| **F-15** | Curated Sample Signboard Test Ribbon | `SignboardPage.jsx`, `routes.py` | **Fully Implemented** |
| **F-16** | Offline Saved Favorite Journeys | `SavedPage.jsx`, `SavedJourneysContext.jsx` | **Fully Implemented** |
| **F-17** | Cloud Auth & Profile Sync with Demo Fallback | `AuthContext.jsx`, `supabase_service.py` | **Fully Implemented** |
| **F-18** | Controlled AI/OSRM Fallback Engine | `ai_route_engine.py` | **Fully Implemented** |
| **F-19** | Reliability Engine (Delay Variance, Buffer Index, PTI, Most Reliable Mode) | `reliability_engine.py`, `route_scorer.py` | **Fully Implemented** |
| **F-20** | Live GPS Automatic Vehicle Location (AVL) | Target: State Transit API | **Missing (Open API Unavailable)** |
| **F-21** | Offline Map Vector Tile Caching (PWA) | Target: Service Worker | **Recommended Advanced** |
| **F-22** | Voice Readout & Speech Synthesis in Tamil & Regional Dialects | `SignboardPage.jsx` (`SpeechSynthesis`) | **Fully Implemented** |
| **F-23** | Camera Flip Front/Rear Toggle for Signboard Capture | `SignboardPage.jsx` | **Fully Implemented** |
| **F-24** | Dynamic Route Code-Splitting & Zero-Warning Production Bundles | `App.jsx`, `vite.config.js` | **Fully Implemented** |

---

## 2. Detailed Page-by-Page UI/UX Audit

### 2.1 Journey Planner (`frontend/src/pages/AppPage.jsx`)
- **Key Elements:**
  - Origin and Destination inputs powered by `LocationAutocomplete.jsx`. Features clean location swap icon button.
  - Travel Date (native datepicker defaulting to active calendar) and Departure Time (time picker defaulting to 08:00 AM).
  - Routing Preference Mode Pills:
    - *Fastest* (Travel time weighted 0.70)
    - *Cheapest* (Fare weighted 0.70)
    - *Least Waiting* (Waiting time weighted 0.70)
    - *Fewest Transfers* (Transfers weighted 0.70)
    - *Balanced* (Harmonic multi-criteria distribution)
  - Results Panel: Displays candidate route cards sorted by recommendation rank. Includes badges:
    - `Verified Transit Route` (Emerald Green)
    - `AI-Assisted Candidate` (Blue)
    - `Geographic Estimate` (Amber Warning)
  - Map View (`RoutezaMap.jsx`): Interactive Leaflet map showing stop pins, transfer interchange nodes, and road polylines.
  - Journey Timeline (`RoutezaTimeline.jsx`): Chronological stage sequence with walking access distance, transit run time, and transfer dwell intervals.
  - One-Click Cross-Link: Direct action button *"Verify Approaching Bus Signboard"* linking active journey destination to the vision module.

### 2.2 Signboard Scanner & Translation (`frontend/src/pages/SignboardPage.jsx`)
- **Key Elements:**
  - Dual Input Modes: Live smartphone camera shutter or drag-and-drop file upload.
  - Curated Test Sample Ribbon: Instant buttons to test real Madurai signboards (`77B Madurai Periyar`, `Usilampatti via Vadipatti`, `Thirumangalam Express`, `4A Melur`, `Theni Express`).
  - Image Preview Card: Shows uploaded photo with crop and bounding box guide.
  - **Human-in-the-Loop Review Field:** Textarea displaying extracted Tamil text (`raw_text`), allowing commuters to correct weathered letters before triggering translation.
  - Language Selector Pills: Instant toggle between English (`en`), Malayalam (`ml`), Telugu (`te`), Kannada (`kn`), Hindi (`hi`), and Tamil (`ta`).
  - Destination Matching Card: Displays verified match status against user's planned itinerary (`MATCH_CONFIRMED`, `MATCH_CORRIDOR_VIA`, `DESTINATION_MISMATCH`).
  - Mandatory Safety Warning Banner: Prominently displayed notice cautioning travelers never to board without conductor verification.

### 2.3 User Account & Preferences (`ProfilePage.jsx`, `SavedPage.jsx`)
- **Key Elements:**
  - Displays commuter display name, email, and default routing preference selector.
  - Displays live Supabase cloud connectivity status with local demo mode indicators.
  - Saved Journeys list with one-click re-querying and bookmark deletion.

---

## 3. UI/UX Problems Identified & Professional Recommendations

| Observed UI/UX Friction | Root Cause | Proposed Professional Improvement |
| :--- | :--- | :--- |
| **Large JS Bundle Size (674 KB)** | Leaflet, Lucide, and React Router are bundled into a single monolithic bundle | Implement dynamic `React.lazy()` imports for `SignboardPage.jsx` and `AboutPage.jsx` to reduce initial page load to $<200\text{ KB}$ |
| **Map Rendering on Fast Window Resize** | Leaflet requires explicit size invalidation when DOM containers resize | Add a `ResizeObserver` listener calling `map.invalidateSize()` inside `RoutezaMap.jsx` |
| **Missing Native Camera Flip** | Mobile camera defaults to back camera (`facingMode: environment`) without toggle | Add a front/back camera switch toggle icon in the camera preview header |
| **No Speech Output for Rural Commuters** | Non-literate commuters who cannot read any script still struggle with text translations | Integrate the HTML5 Web Speech Synthesis API to read out translated destinations in Malayalam, Telugu, Kannada, or Hindi |

