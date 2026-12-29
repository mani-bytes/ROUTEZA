# ROUTEZA: AI-Assisted Multilingual Public Transport Route Recommendation and Tamil Signboard Translation System

**Target Area:** Madurai District, Tamil Nadu, India  
**Target Population:** Commuters, rural villagers, non-Tamil speakers, and interstate travellers  
**Technology Stack:** React 18, Vite, Leaflet, FastAPI, Python 3.14, NetworkX, Pandas, Google Gemini Multimodal Vision  

---

## 1. Project Overview

**ROUTEZA** is a full-stack transit accessibility and multilingual translation platform designed specifically for rural and semi-urban Tamil Nadu. It solves two critical travel challenges:

1. **Multi-Criteria Rural Transit Navigation:** Discovering and ranking public transport journeys between 610 Census locations (570 rural revenue villages, 40 towns) in Madurai district and surrounding regional corridors (including NH-744 / NH-44 hubs: Krishnan Kovil, Srivilliputhur, T.Kallupatti) using a directed transit network graph (33 regional hubs, 69 verified edges), multi-criteria preference optimization (Fastest, Most Reliable, Cheapest, Least Waiting, Fewest Transfers, Balanced), corridor reliability modeling (Delay Variance, Buffer Index, Planning Time Index), and controlled AI/Geographic road corridor estimation.
2. **Tamil Bus Destination Signboard OCR & Translation:** A camera-based computer vision workflow that enables travellers unfamiliar with Tamil script to capture or upload bus destination boards (with front/rear camera switching), extract the Tamil lettering with human-in-the-loop review, translate into five Indian languages (English, Malayalam, Telugu, Kannada, Hindi) with native voice readout (SpeechSynthesis), and verify if an approaching bus serves their planned destination.

---

## 2. Repository Structure

```
CSP_P/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes.py                 # Core routing, OCR, translation & matching endpoints
│   │   │   └── supabase_routes.py        # Cloud telemetry & history endpoints
│   │   ├── models/
│   │   │   └── schemas.py               # Pydantic v2 domain schemas & validation
│   │   ├── services/
│   │   │   ├── data_loader.py           # GIS spatial indexing & 610 Census locations
│   │   │   ├── route_generator.py       # Graph search & composite rural feeder assembly
│   │   │   ├── route_scorer.py          # Multi-criteria inverse min-max preference scoring
│   │   │   ├── reliability_engine.py    # Delay variance, Buffer Index (BI) & Planning Time Index (PTI)
│   │   │   ├── ai_route_engine.py       # Controlled Gemini fallback & OSRM road corridors
│   │   │   ├── ocr_service.py           # Image validation & multimodal Tamil signboard OCR
│   │   │   ├── translation_service.py   # Multilingual translation preserving route numbers
│   │   │   └── destination_matcher.py   # Census location matching & journey safety checks
│   │   ├── config.py                    # Environment settings loader
│   │   └── main.py                      # FastAPI application with CORS & lifespan loader
│   ├── data/                            # Verified Census, OSM bus stops & transit graph
│   │   ├── Madurai_Bus_Stops.csv        # 169 mapped bus stops with GPS coordinates
│   │   ├── Madurai_Location_Access_Integrated.csv # 610 Census settlements with access tiers
│   │   ├── Madurai_Location_Master.csv  # 610 Census habitations master registry
│   │   ├── Madurai_Transit_Graph.graphml# 33-node, 69-edge directed transit graph
│   │   └── Madurai_Transit_Graph_Edges.csv
│   ├── tests/                           # 54 automated unit & integration tests
│   │   ├── test_routes.py               # Village-to-village, town-to-town routing tests
│   │   ├── test_ocr_translation.py      # Image validation, OCR, translation & matching tests
│   │   ├── test_gemini_and_features.py  # AI candidate validation & error fallback tests
│   │   ├── test_scoring.py              # Preference scoring & missing data fallback tests
│   │   └── test_health.py               # API health & location search tests
│   ├── requirements.txt                 # Backend Python dependencies
│   └── run.py                           # Development entrypoint
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── RoutezaNavbar.jsx        # Navigation bar with Plan Journey & Signboard OCR
│   │   │   ├── RoutezaMap.jsx           # Interactive Leaflet map with stop markers & routes
│   │   │   ├── RoutezaTimeline.jsx      # Chronological stage breakdown
│   │   │   ├── LocationAutocomplete.jsx # Auto-suggest search across all 610 Census locations
│   │   │   └── RoutezaFooter.jsx
│   │   ├── pages/
│   │   │   ├── AppPage.jsx              # Main Journey Planner with route cards & map
│   │   │   ├── SignboardPage.jsx        # Camera OCR, text correction, translation & matching
│   │   │   ├── SavedPage.jsx            # Offline saved journeys
│   │   │   ├── ProfilePage.jsx          # Traveler profile & preferences
│   │   │   ├── LoginPage.jsx            # Authentication with local demo fallback
│   │   │   └── AboutPage.jsx            # Project overview & research documentation
│   │   ├── context/
│   │   │   ├── AuthContext.jsx          # Session state with Supabase & LocalStorage demo
│   │   │   └── SavedJourneysContext.jsx
│   │   ├── services/
│   │   │   └── api.js                   # Unified frontend API client
│   │   ├── App.jsx                      # App router configuration
│   │   └── index.css                    # Comprehensive design tokens & styles
│   ├── package.json
│   └── vite.config.js
├── PROJECT_AUDIT.md                     # Comprehensive audit of existing codebase
├── ARCHITECTURE.md                      # Full architectural and sequence diagrams
├── METHODOLOGY.md                       # Routing, scoring, OCR and translation algorithms
├── DATASET_DOCUMENTATION.md             # Empirical dataset inventory & field schemas
├── TESTING_REPORT.md                    # Automated test results (54/54 passed)
├── RESEARCH_LIMITATIONS.md              # Research constraints & data integrity disclosure
├── .env.example                         # Root configuration template
└── README.md                            # Main project guide
```

---

## 3. Installation & Setup

### Prerequisites
- **Python 3.10+** (Audited with Python 3.14.5)
- **Node.js 18+** & **npm 9+** (Audited with Node.js 22 & npm 11.17.0)
- (Optional) **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/) for live multimodal OCR on novel images.

### Backend Setup
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. (Optional) Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On Linux/macOS:
   source venv/bin/activate
   ```
3. Install backend dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure environment variables:
   - Copy `.env.example` to `.env`:
     ```bash
     copy .env.example .env
     ```
   - (Optional) Add your `GEMINI_API_KEY=""` in `backend/.env`. If omitted, the system seamlessly runs in offline demonstration mode with internal regional dictionaries and curated test boards.

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install frontend dependencies:
   ```bash
   npm install
   ```
3. Configure frontend environment:
   - Copy `.env.example` to `.env`:
     ```bash
     copy .env.example .env
     ```

---

## 4. Running the Application

### 1. Start the Backend API Server
In a terminal window from `backend/`:
```bash
python run.py
```
- API will be accessible at: `http://127.0.0.1:8000`
- Interactive Swagger API Documentation: `http://127.0.0.1:8000/docs`
- Redoc API Documentation: `http://127.0.0.1:8000/redoc`

### 2. Start the Frontend Development Server
In a second terminal window from `frontend/`:
```bash
npm run dev
```
- Web application will be accessible at: `http://localhost:5173`

---

## 5. Running Automated Tests

ROUTEZA includes a comprehensive test suite of 54 automated unit and integration tests covering:
- Multi-criteria route generation between rural villages and towns
- Census name normalization and fuzzy auto-completion
- Preference weighting and missing data fallback (renormalization)
- Image upload validation and size constraints
- Tamil signboard OCR, human-in-the-loop review, and route number preservation
- Multilingual translation to Malayalam, English, Telugu, Kannada, and Hindi
- Destination matching and travel mismatch warnings

### Execute All Backend Tests:
```powershell
# From the backend directory:
pytest -v
# Or with explicit Python path:
python -m pytest -v
```
**Outcome:** 54 passed in ~25 seconds.

### Test Frontend Build:
```powershell
# From the frontend directory:
npm run build
```
**Outcome:** 1,551 modules transformed, compiled into `dist/` without errors.

---

## 6. Demonstration Workflow

1. **Plan a Public Transport Journey:**
   - Open `http://localhost:5173/app`.
   - Select starting location: e.g. `Vadipatti (TP)` or `Kidaripatti`.
   - Select destination: e.g. `Poolampatti` or `Usilampatti (M)`.
   - Choose a preference: `Fastest`, `Cheapest`, `Least Waiting`, `Fewest Transfers`, or `Balanced`.
   - Click **Find Routes**.
   - Review the candidate route cards, verification badges (`Verified Transit Route` vs `AI-Assisted Candidate` vs `Geographic Estimate`), Leaflet route map, and step-by-step timeline.
2. **Scan an Approaching Bus Signboard:**
   - On the recommended journey card, click **Verify Bus Board** (or select **Signboard OCR** in the top navigation).
   - Click one of the curated test samples (e.g. `Madurai City Bus (77B)` or `Usilampatti via Vadipatti`), or upload your own bus destination board photo.
   - The system validates image quality and runs Tamil OCR.
   - **Human-in-the-Loop:** Inspect the recognized Tamil text in the editable field and make any corrections if desired.
   - Select target translation language: **Malayalam (മലയാളം)**, **English**, **Telugu (తెలుగు)**, **Kannada (ಕನ್ನಡ)**, or **Hindi (हिन्दी)**.
   - Review the side-by-side translated destination and route number.
   - Check the **Network Destination Match & Journey Verification** card:
     - Shows green **Destination Matches Planned Journey** if the approaching bus serves your trip.
     - Shows urgent red/amber **Caution: Destination Does Not Match** if the bus is heading elsewhere!
     - Displays mandatory travel safety advice.

---

## 7. Troubleshooting

| Issue | Cause | Solution |
| :--- | :--- | :--- |
| `Python was not found` on Windows | Python launcher not added to PATH | Execute using `py -m pytest` or full binary path (e.g. `& "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe"`). |
| `CORS Error` in browser console | Backend running on non-default port | Ensure backend is on port 8000; verify `CORS_ORIGINS` in `backend/app/config.py`. |
| `Gemini API key not configured` | Missing key in `backend/.env` | The system runs automatically in offline fallback mode with regional dictionaries and curated test boards. To enable live multimodal AI, add a free API key from Google AI Studio. |
| Missing Map Tiles | No internet connection | Leaflet OpenStreetMap tiles require internet connectivity. Transit coordinates and route geometries will still compute locally. |

---

## 8. License & Research Attribution

Developed as an applied research platform for rural and semi-urban transit accessibility in Tamil Nadu.  
Census data &copy; Directorate of Census Operations, Census of India 2011.  
Geographic stop data &copy; OpenStreetMap contributors.
