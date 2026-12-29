# ROUTEZA — Research Limitations & Data Integrity Disclosure

**Project Title:** ROUTEZA: An AI-Assisted Multilingual Public Transport Route Recommendation and Tamil Signboard Translation System for Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai, Tamil Nadu, India  
**Date:** October 2026  

---

## 1. Public Transport Data Incompleteness in Rural Tamil Nadu

### 1.1 Absence of Standardized GTFS & Real-Time Feeds
Public road passenger transport in Madurai district is operated primarily by the Tamil Nadu State Transport Corporation (TNSTC - Madurai Ltd), alongside private stage carriages and mini-bus operators in rural feeders. Unlike major metropolitan transit systems, mofussil (inter-town) and rural feeder services do not publish standardized General Transit Feed Specification (GTFS) data, real-time vehicle location (AVL) feeds, or automated fare collection (AFC) transaction logs.

### 1.2 Unverified Fares & Undefined Waiting Times
- **Fare Tables:** Rural stage fares vary by service classification (Ordinary, Semi-Deluxe, Express) and stage distance points. Because a complete, officially verified stage-to-stage fare matrix across all 610 habitations was unavailable in open datasets, fare values in the transit edge dataset are explicitly recorded as `NOT_VERIFIED`.
- **Waiting Times & Headways:** Formal timetables exist for departures at major terminals (Periyar, Arapalayam, Mattuthavani), but intermediate rural bus stop arrival times depend on road congestion and operational adjustments. Consequently, waiting times are recorded as `NOT_DEFINED`.
- **Research Integrity Standard:** ROUTEZA refuses to fabricate synthetic fares or artificial bus timings. When a traveler requests "Cheapest" or "Least Waiting" optimization, the system dynamically renormalizes weights across verified criteria and alerts the traveler that the preferred metric is unverified.

### 1.3 Bus Stop Mapping Sparsity
OpenStreetMap (OSM) contains **169 mapped bus stop entities** in Madurai district, concentrated around Madurai city, taluk headquarters, and national highway corridors. In contrast, Madurai district contains **570 rural revenue villages**. Interior hamlets often use informal boarding shelters or crossroads without formal signage. To address this gap, ROUTEZA computes straight-line Haversine access distances to the nearest mapped transit stop, explicitly distinguishing between verified stop coordinates and straight-line access estimates.

---

## 2. Spatial Coordinate Limitations in the Census Layer

- **472 of 610 locations** have verified GPS coordinates in the integrated Census-GIS dataset.
- **138 of 610 locations** (all rural villages) lack valid latitude and longitude coordinates in the open Census 2011 directory.
- **Bounding Strategy:** Rather than fabricating arbitrary coordinates, the system anchors these 138 settlements to their respective Subdistrict / Taluk centroids (`Melur`, `Vadipatti`, `Usilampatti`, `Peraiyur`, `Thirumangalam`, `Thiruparankundram`). Journeys involving these habitations are explicitly classified as `LEVEL 3: AI-GEOGRAPHIC ESTIMATE` with visible uncertainty notices.

---

## 3. Machine Learning & Model Provenance Clarification

To maintain academic and research integrity, the following model statuses are explicitly stated:
1. **No Locally Trained Weight Artifacts:** ROUTEZA does not contain custom-trained convolutional neural networks (CNNs), YOLO weights, or proprietary OCR checkpoints in this repository.
2. **Foundation Model API Integration:** OCR and neural translation rely on Google Gemini 2.5 Flash through structured multimodal prompts.
3. **Deterministic Multi-Attribute Utility Scoring:** Route ranking is governed by an analytical multi-criteria preference model (inverse min-max normalization with renormalized weight vectors), not an empirical machine learning regression or reinforcement learning policy.
4. **Offline Deterministic Fallbacks:** To prevent service failure when external cloud APIs are unavailable, the system integrates a deterministic regional transit dictionary covering all 30 hubs, prominent Madurai towns, and standard transit vocabulary.

---

## 4. Optical Character Recognition (OCR) Environmental Challenges

Tamil bus destination boards in rural and semi-urban Tamil Nadu present distinct computer-vision challenges:
- **Non-Standard Calligraphy & Fonts:** Mofussil buses frequently feature hand-painted Tamil lettering with stylized vowel modifiers (*kombu*, *thunaiezhuthu*).
- **Physical Wear & Weathering:** Faded paint, road dust accumulation, and vibration during vehicle motion degrade character segmentation.
- **Sun Glare & Poor Low-Light Contrast:** Night departures and high-noon sunlight create severe contrast disparities on metal and glass destination boards.
- **Architectural Mitigation:** ROUTEZA explicitly rejects automated silent substitution. The human-in-the-loop review interface displays the recognized Tamil text in an editable text field, empowering the traveler to verify and correct letters before initiating translation.

---

## 5. Travel Safety & Advisory Constraints

Automated OCR and translation systems cannot replace official transit personnel or guaranteed vehicle schedules:
1. **Advisory Tool Only:** Signboard translation and destination matching are intended as linguistic and navigational aids for travelers unfamiliar with Tamil script.
2. **Mandatory Safety Rule:** Travellers must **never board a public bus based solely on an automated smartphone scan**. Travelers must always confirm the vehicle's destination and halting stages with the bus conductor, driver, or station timekeeper.
