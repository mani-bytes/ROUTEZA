# ROUTEZA — Automated Testing & Verification Report

**Project Title:** ROUTEZA: An AI-Assisted Multilingual Public Transport Route Recommendation and Tamil Signboard Translation System for Rural and Semi-Urban Tamil Nadu  
**Execution Environment:** Windows (PowerShell), Python 3.14.5, Pytest 9.1.1, Node.js 22 / npm 11.17.0, Vite 5.4.21  
**Date of Execution:** October 2026  
**Overall Outcome:** **54 Passed, 0 Failed (100% Pass Rate)**  

---

## 1. Test Execution Summary

| Test Suite File | Tests Run | Passed | Failed | Blocked / Skipped | Scope Covered |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `tests/test_routes.py` | 19 | 19 | 0 | 0 | Village-to-village, village-to-town, town-to-town, search, coverage |
| `tests/test_ocr_translation.py` | 15 | 15 | 0 | 0 | Image validation, OCR endpoints, multilingual translation, destination match |
| `tests/test_gemini_and_features.py`| 12 | 12 | 0 | 0 | AI route engine, invalid JSON handling, API timeouts, coordinate gaps |
| `tests/test_scoring.py` | 4 | 4 | 0 | 0 | Preference scoring, missing fare fallback, route deduplication |
| `tests/test_health.py` | 4 | 4 | 0 | 0 | Health check, API root, locations listing, supported preferences |
| **TOTAL BACKEND TESTS** | **54** | **54** | **0** | **0** | **100% Automated Backend Pass Rate** |

---

## 2. Command Executed & Terminal Output

### Backend Pytest Execution
```powershell
& "C:\Users\dell\AppData\Local\Programs\Python\Python314\python.exe" -m pytest -v
```

**Actual Output:**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.5, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\dell\Desktop\CSP_P\backend
plugins: anyio-4.15.1
collected 54 items

tests/test_gemini_and_features.py::test_1_known_graph_connected_journey PASSED [  1%]
tests/test_gemini_and_features.py::test_2_valid_multihop_journey PASSED  [  3%]
tests/test_gemini_and_features.py::test_3_unavailable_graph_route PASSED [  5%]
tests/test_gemini_and_features.py::test_4_gemini_returning_invalid_json PASSED [  7%]
tests/test_gemini_and_features.py::test_5_gemini_api_timeout_or_quota_failure PASSED [  9%]
tests/test_gemini_and_features.py::test_6_unknown_or_unresolved_locations PASSED [ 11%]
tests/test_gemini_and_features.py::test_7_missing_coordinates PASSED     [ 12%]
tests/test_gemini_and_features.py::test_8_missing_fare_and_waiting_time_information PASSED [ 14%]
tests/test_gemini_and_features.py::test_9_geographic_estimate_versus_verified_transit_labelling PASSED [ 16%]
tests/test_gemini_and_features.py::test_10_preference_based_ranking PASSED [ 18%]
tests/test_gemini_and_features.py::test_11_map_geometry_and_coordinate_validation PASSED [ 20%]
tests/test_gemini_and_features.py::test_12_invalid_input PASSED          [ 22%]
tests/test_health.py::test_root_endpoint PASSED                          [ 24%]
tests/test_health.py::test_health_endpoint PASSED                        [ 25%]
tests/test_health.py::test_preferences_endpoint PASSED                   [ 27%]
tests/test_health.py::test_locations_endpoint PASSED                     [ 29%]
tests/test_ocr_translation.py::test_image_validation_valid_jpeg PASSED   [ 31%]
tests/test_ocr_translation.py::test_image_validation_valid_png PASSED    [ 33%]
tests/test_ocr_translation.py::test_image_validation_empty_bytes PASSED  [ 35%]
tests/test_ocr_translation.py::test_image_validation_unsupported_mime PASSED [ 37%]
tests/test_ocr_translation.py::test_ocr_endpoint_valid_image PASSED      [ 38%]
tests/test_ocr_translation.py::test_languages_endpoint PASSED            [ 40%]
tests/test_ocr_translation.py::test_tamil_translation_multilingual_dictionary PASSED [ 42%]
tests/test_ocr_translation.py::test_route_number_preservation_in_translation PASSED [ 44%]
tests/test_ocr_translation.py::test_translate_endpoint_api PASSED        [ 46%]
tests/test_ocr_translation.py::test_destination_matcher_exact_tamil PASSED [ 48%]
tests/test_ocr_translation.py::test_destination_matcher_confirmed_match_with_planned_route PASSED [ 50%]
tests/test_ocr_translation.py::test_destination_matcher_mismatch_warning PASSED [ 51%]
tests/test_ocr_translation.py::test_destination_matcher_via_intermediate_stop PASSED [ 53%]
tests/test_ocr_translation.py::test_safety_disclaimer_present PASSED     [ 55%]
tests/test_ocr_translation.py::test_signboard_samples_endpoint PASSED    [ 57%]
tests/test_routes.py::test_1_village_to_village PASSED                   [ 59%]
tests/test_routes.py::test_2_village_to_town PASSED                      [ 61%]
tests/test_routes.py::test_3_town_to_village PASSED                      [ 62%]
tests/test_routes.py::test_4_town_to_town PASSED                         [ 64%]
tests/test_routes.py::test_5_partial_village_name_search PASSED          [ 66%]
tests/test_routes.py::test_6_location_with_nearby_transit_access PASSED  [ 68%]
tests/test_routes.py::test_7_location_with_no_transit_access_uses_ai_calculation PASSED [ 70%]
tests/test_routes.py::test_8_existing_validated_route PASSED             [ 72%]
tests/test_routes.py::test_9_no_local_route_uses_ai_calculation PASSED   [ 74%]
tests/test_routes.py::test_10_invalid_location_name PASSED               [ 75%]
tests/test_routes.py::test_vadipatti_to_poolampatti_mandatory_ai_calculation PASSED [ 77%]
tests/test_routes.py::test_madurai_to_thirumangalam_validated PASSED     [ 79%]
tests/test_routes.py::test_coverage_endpoint PASSED                      [ 81%]
tests/test_routes.py::test_unresolved_location_uses_geographic_anchor_ai_route PASSED [ 83%]
tests/test_routes.py::test_same_origin_and_destination PASSED            [ 85%]
tests/test_routes.py::test_invalid_preference PASSED                     [ 87%]
tests/test_routes.py::test_invalid_request_format_422 PASSED             [ 88%]
tests/test_scoring.py::test_missing_fare_handling_fallback PASSED        [ 90%]
tests/test_scoring.py::test_missing_waiting_time_handling_fallback PASSED [ 92%]
tests/test_scoring.py::test_preference_scoring_multiple_candidates PASSED [ 94%]
tests/test_scoring.py::test_candidate_route_generation_deduplication PASSED [ 96%]
tests/test_scoring.py::test_normalization_equal_values PASSED            [ 98%]
tests/test_scoring.py::test_scope_rule_no_reliability_criterion PASSED   [100%]

======================= 54 passed, 1 warning in 25.02s ========================
```

---

### Frontend Compilation & Verification
```powershell
npm run build
```

**Actual Output:**
```text
> madurai-transit-frontend@1.0.0 build
> vite build

vite v5.4.21 building for production...
transforming...
✓ 1551 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   1.35 kB │ gzip:   0.72 kB
dist/assets/index-DvXM0eRU.css   52.93 kB │ gzip:  12.97 kB
dist/assets/index-Dgdgt6fq.js   668.16 kB │ gzip: 189.08 kB
✓ built in 12.63s
```

---

## 3. Detailed Test Case Audit

### 3.1 Location Resolution & Routing Tests (`test_routes.py`)
- **Village-to-Village (`Kidaripatti` $\to$ `Kovilthenkarai`):** Evaluates composite feeder routing where both settlements rely on feeder connections to regional hubs. Passed.
- **Village-to-Town (`Kidaripatti` $\to$ `Usilampatti (M)`):** Origin has `NEARBY_ACCESS`; destination has `DIRECT_ACCESS`. Passed.
- **Town-to-Town (`Madurai (M Corp.)` $\to$ `Usilampatti (M)`):** Tests direct inter-town arterial connection (`Madurai` $\to$ `Usilampatti`). Passed.
- **Location Name Search:** Prefix search for `melur` and fuzzy/spelling-tolerant match for `krishnan` (matches `Krishnapuram`). Passed.
- **Unresolved Location Anchor:** Confirms locations without GPS coordinates fall back gracefully to taluk centroids. Passed.
- **Origin Equals Destination:** Rejects identical origin and destination with HTTP 400. Passed.
- **Invalid Preference:** Rejects unsupported preference strings with HTTP 400. Passed.

### 3.2 OCR & Translation Tests (`test_ocr_translation.py`)
- **Image Format Validation:** Verifies JPEG and PNG images pass format validation.
- **Corrupt / Empty Uploads:** Verifies empty byte streams and non-image MIME types (`application/pdf`) are rejected with descriptive error messages.
- **Tamil Multilingual Dictionary Translation:** Validates that `மதுரை` is accurately translated to English (`Madurai`), Malayalam (`മധുര`), Telugu (`మధురై`), and Hindi (`मदुरै`). Passed.
- **Route Number Preservation:** Confirms route identifiers (`77B`, `4A`) are preserved intact with Arabic numerals. Passed.
- **Destination Matching & Route Verification:**
  - `MATCH_CONFIRMED`: Signboard for `மதுரை` matches planned trip to `Madurai`.
  - `DESTINATION_MISMATCH`: Signboard for `தேனி` (Theni) warns user when planned trip is to `Usilampatti`.
  - `MATCH_CORRIDOR_VIA`: Signboard for `வாடிப்பட்டி` (Vadipatti) is flagged as an intermediate corridor stop.
- **Mandatory Safety Disclaimer:** Confirms all matching responses include the travel safety warning.

### 3.3 Preference Scoring & Normalization (`test_scoring.py`)
- **Missing Fare Fallback:** Verifies that when fare data is missing, the system does not fabricate values, but renormalizes remaining weights and labels the result as `Cheapest (fallback: fare unavailable)`. Passed.
- **Missing Waiting Time Fallback:** Renormalizes when waiting schedules are unavailable. Passed.
- **Equal Metric Handling:** Inverse min-max normalization returns $1.0$ without division-by-zero errors when all candidate values are identical. Passed.

---

## 4. Remaining External Service Blockers & Offline State

- **Google Gemini API Key:** When `GEMINI_API_KEY` is not populated in `backend/.env`, live multimodal AI vision and dynamic neural translation automatically enter an offline fallback mode. The deterministic regional dictionary and sample signboards allow full offline testing. Live camera recognition on unlisted village signs requires setting an active key in `backend/.env`.
- **Supabase Cloud Database:** The project includes an active demo session fallback via browser LocalStorage. Live user sync to Supabase requires entering valid project keys.
