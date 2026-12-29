# ROUTEZA — Comprehensive API Integration & Interface Documentation

**Document Identifier:** `ROUTEZA-DOC-08`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. API Architecture Overview

The ROUTEZA platform integrates internal REST micro-endpoints with external geospatial, multimodal artificial intelligence, and cloud database APIs:

```
+----------------------------------------------------------------------------------------------------+
|                                    ROUTEZA API COMMUNICATIONS                                      |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [ React Frontend (Vite) ]                                                                         |
|            |                                                                                       |
|            |-- HTTP/JSON & Multipart Form-Data                                                     |
|            v                                                                                       |
|  [ FastAPI Backend (Port 8000) ]                                                                   |
|            |                                                                                       |
|            |-- HTTPS REST --> [ Google Gemini 2.5 Flash API ] (Multimodal Tamil OCR & Translation) |
|            |-- HTTP REST  --> [ OSRM Public Routing Gateway ] (Road Geometry & Driving Corridors)  |
|            |-- HTTPS REST --> [ Supabase Cloud Database ] (PostgreSQL Telemetry & History)         |
|                                                                                                    |
|  [ Leaflet Map Component ]                                                                         |
|            |                                                                                       |
|            |-- HTTPS Tile --> [ OpenStreetMap Carto Tiles ] (Base Map Visuals)                     |
|                                                                                                    |
+----------------------------------------------------------------------------------------------------+
```

---

## 2. Internal Backend REST API Specification

### 2.1 Core Transit Routing Endpoints

#### `POST /recommend`
- **Purpose:** Primary recommendation endpoint. Computes candidate transit routes between any two Census locations, calculates multi-criteria metrics, applies inverse min-max normalization, renormalizes weights for missing data, and returns ranked recommendations.
- **Handler Function:** `post_recommend()` in `backend/app/api/routes.py`
- **Request Body:**
  ```json
  {
    "from": "Kidaripatti",
    "to": "Usilampatti",
    "date": "2026-10-10",
    "time": "08:00",
    "preference": "Fastest"
  }
  ```
- **Response Structure (200 OK):**
  ```json
  {
    "from": "Kidaripatti",
    "to": "Usilampatti",
    "date": "2026-10-10",
    "time": "08:00",
    "preference": "Fastest",
    "scoring_mode": "Fastest",
    "origin": { "name": "Kidaripatti", "type": "VILLAGE", "location_id": "L0037" },
    "destination": { "name": "Usilampatti", "type": "TOWN", "location_id": "L0342" },
    "routes": [
      {
        "rank": 1,
        "route_id": "CAND-01",
        "path": ["Kidaripatti", "Melur", "Madurai", "Usilampatti"],
        "travel_time_min": 140.0,
        "fare": null,
        "waiting_time_min": null,
        "transfers": 1,
        "walking_distance_km": null,
        "score": 1.0,
        "source": "VALIDATED_ROUTE",
        "validation_status": "VERIFIED_TRANSIT_GRAPH",
        "geometry": [[9.9252, 78.1198], [9.9698, 77.7963]]
      }
    ],
    "level": "LEVEL 1: VALIDATED ROUTE",
    "warnings": []
  }
  ```

#### `GET /locations/search`
- **Purpose:** Substring, prefix, and typo-tolerant search across all 610 Census habitations.
- **Handler Function:** `search_locations()` in `backend/app/api/routes.py`
- **Query Parameters:** `q` (search string), `limit` (default 50, max 610).

#### `GET /coverage`
- **Purpose:** Returns calculated district accessibility coverage statistics.
- **Response Structure:**
  ```json
  {
    "total_locations": 610,
    "villages": 570,
    "towns": 40,
    "locations_with_coordinates": 472,
    "locations_with_direct_access": 4,
    "locations_with_nearby_access": 468,
    "locations_without_access": 0,
    "unresolved_locations": 138
  }
  ```

---

### 2.2 Tamil Signboard Vision & Translation Endpoints

#### `POST /ocr/signboard`
- **Purpose:** Ingests an uploaded bus destination board photo, verifies MIME type and dimensions, extracts Tamil lettering, isolates bus route numbers, and evaluates image clarity.
- **Handler Function:** `post_signboard_ocr()` in `backend/app/api/routes.py`
- **Request Format:** `multipart/form-data` with form field `file`.
- **Validation Constraints:** Size $\le 10\text{ MB}$; formats: JPEG, PNG, WEBP.
- **Response Structure (200 OK):**
  ```json
  {
    "success": true,
    "raw_text": "77B மதுரை (பெரியார் பேருந்து நிலையம்)",
    "cleaned_text": "மதுரை",
    "primary_destination": "மதுரை",
    "via_places": ["பெரியார் பேருந்து நிலையம்"],
    "route_numbers": ["77B"],
    "clarity": "clear",
    "confidence_score": 0.95,
    "requires_user_correction": false,
    "source": "GEMINI_VISION_OCR"
  }
  ```

#### `POST /translate/signboard`
- **Purpose:** Translates verified/corrected Tamil text into English, Malayalam, Telugu, Kannada, or Hindi while preserving route numbers.
- **Request Body:**
  ```json
  {
    "tamil_text": "77B மதுரை",
    "target_language": "ml",
    "route_numbers": ["77B"]
  }
  ```
- **Response Structure (200 OK):**
  ```json
  {
    "success": true,
    "original_text": "77B மதுரை",
    "translated_text": "77B മധുര",
    "destination_name": "Madurai",
    "target_lang": "ml",
    "target_lang_name": "Malayalam",
    "route_numbers": ["77B"],
    "source": "GEMINI_TRANSLATION"
  }
  ```

#### `POST /signboard/match`
- **Purpose:** Cross-references recognized/translated destination against 610 Census locations and compares it with the traveler's active route itinerary.
- **Request Body:**
  ```json
  {
    "tamil_text": "77B மதுரை",
    "translated_destination": "Madurai",
    "planned_destination": "Madurai",
    "planned_route_path": ["Kidaripatti", "Melur", "Madurai"]
  }
  ```
- **Response Structure (200 OK):**
  ```json
  {
    "success": true,
    "primary_match": {
      "location_name": "Madurai",
      "location_type": "TOWN",
      "matched_via": "TAMIL_SCRIPT_EXACT",
      "confidence": 0.98,
      "is_transit_hub": true
    },
    "comparison_with_planned_journey": {
      "has_planned_journey": true,
      "status": "MATCH_CONFIRMED",
      "is_match": true,
      "alert_level": "success",
      "title": "Bus Destination Matches Your Route",
      "message": "This bus travels to Madurai, matching your planned itinerary."
    },
    "safety_warning": "Safety Disclaimer: Automated signboard translation and destination matching are advisory tools. Never board a bus based solely on automated signboard recognition. Always confirm with the conductor or station timekeeper."
  }
  ```

#### `GET /signboard/samples`
- **Purpose:** Provides 5 curated test cases of real Tamil bus boards (`SAMPLE-01` to `SAMPLE-05`) for instant evaluation and live demonstration.

---

## 3. External API Integrations

### 3.1 Google Gemini 2.5 Flash API
- **Provider:** Google DeepMind / Google AI Studio
- **Purpose:** Multimodal visual optical character recognition of weathered Tamil bus boards; neural translation into five Indian languages; structured corridor reasoning for unmapped rural routes.
- **Endpoints Used:**
  - `POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}`
- **Authentication:** Secret API key loaded via `backend/.env` (`GEMINI_API_KEY`).
- **Where Called:** `backend/app/services/ocr_service.py`, `backend/app/services/translation_service.py`, `backend/app/services/ai_route_engine.py`.
- **Fault-Tolerance Strategy:**
  - 15-second client timeout via `httpx`.
  - If API key is empty, network times out, or quota is exhausted (HTTP 429), the system transparently falls back to internal regional dictionaries (`REGIONAL_STATION_DICTIONARY`) and deterministic road corridor calculators.

### 3.2 OSRM (Open Source Routing Machine)
- **Provider:** Project OSRM Public Routing Gateway
- **Purpose:** Generates road geometry polylines and road travel distances for display on Leaflet maps.
- **Endpoint Used:**
  - `GET http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson`
- **Authentication:** Unauthenticated public gateway.
- **Where Called:** `backend/app/services/data_loader.py` (`fetch_road_geometry()`).
- **Fault-Tolerance Strategy:**
  - 3.0-second strict HTTP timeout.
  - If the server is offline, down, or rate-limited, the system falls back to straight-line connecting polylines between waypoints.

### 3.3 Supabase Cloud Database & Auth API
- **Provider:** Supabase Inc. (Hosted PostgreSQL + GoTrue Auth)
- **Purpose:** User registration, session persistence, saved journey storage, and route search telemetry.
- **Endpoints Used:**
  - REST Table APIs (`/rest/v1/profiles`, `/rest/v1/saved_journeys`, `/rest/v1/route_history`)
  - Auth APIs (`/auth/v1/signup`, `/auth/v1/token`)
- **Authentication:** Supabase Anon Key and Service Role Key via HTTP Headers (`apikey`, `Authorization: Bearer <token>`).
- **Where Called:** `backend/app/services/supabase_service.py`, `frontend/src/services/supabase.js`.
- **Fault-Tolerance Strategy:**
  - If credentials are left unconfigured, frontend `AuthContext.jsx` activates automatic `localStorage` demo mode, allowing 100% of user-facing features to operate offline.

---

## 4. API Security Best Practices

1. **Zero Secret Exposure in Client Bundles:** Frontend Vite environment variables never include backend service keys. Only public anon keys are exposed if Supabase is active.
2. **Input Sanitization & MIME Guardrails:** Uploaded images are checked for valid magic bytes using the Python Imaging Library (PIL). File extensions alone are never trusted.
3. **Structured Output Enforcement:** Generative AI responses from Gemini are forced into strict JSON mode with Pydantic schema validation, completely preventing prompt injection or unstructured markdown leaks.

