# Madurai Transit Route Recommendation API

**Project Title:** Machine Learning-Based Multi-Criteria Public Transit Route Recommendation System for Rural and Semi-Urban Tamil Nadu  
**District Focus:** Madurai District, Tamil Nadu  
**Version:** 1.0.0  

---

## 1. Overview

This backend service provides multi-criteria public transit route recommendations across Madurai district using NetworkX transit graph algorithms and preference-weighted multi-criteria decision scoring.

### Supported Routing Preferences
1. **Fastest** (Travel Time: 0.70, Transfers: 0.10, Walking Distance: 0.20)
2. **Cheapest** (Fare: 0.70, Travel Time: 0.10, Transfers: 0.05, Walking Distance: 0.15)
3. **Least Waiting** (Waiting Time: 0.70, Travel Time: 0.10, Transfers: 0.10, Walking Distance: 0.10)
4. **Fewest Transfers** (Transfers: 0.70, Travel Time: 0.15, Walking Distance: 0.15)
5. **Balanced** (Travel Time: 0.34, Fare: 0.22, Waiting Time: 0.16, Transfers: 0.14, Walking Distance: 0.14)

---

## 2. Data Integrity Policy

- **No Data Fabrication:** Missing values are explicitly preserved as `null`.
- **Fare Status:** `NOT_VERIFIED` in the current transit graph → returned as `null`.
- **Waiting Time:** `NOT_DEFINED` in the current graph → returned as `null`.
- **Missing Value Policy:** When a preference's dominant criterion is unavailable (such as fare for *Cheapest* or waiting time for *Least Waiting*), the algorithm eliminates unavailable criteria, renormalizes remaining weights to 1.0, and flags the response mode as a fallback (e.g., `"Cheapest (fallback: fare unavailable)"`).
- **Scope Rule:** No reliability scoring, prediction, or ranking is implemented anywhere in this project.

---

## 3. Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application, CORS, lifespan startup loader
│   ├── config.py            # Application configuration & paths
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py        # API endpoint routes
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py       # Pydantic request & response models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── data_loader.py   # Dataset preloading & graph caching
│   │   ├── route_generator.py # NetworkX simple paths & leg expansion
│   │   └── route_scorer.py  # Multi-criteria scoring & weight normalization
│   └── utils/
│       ├── __init__.py
│       └── normalization.py # Inverse min-max normalization
├── data/
│   ├── Madurai_Transit_Route_Master_Connected.csv
│   ├── Madurai_Transit_Graph_Edges.csv
│   ├── Madurai_Location_Access_Integrated.csv
│   └── Madurai_Transit_Graph.graphml
├── tests/
│   ├── __init__.py
│   ├── test_health.py       # Health, root, preferences, locations tests
│   ├── test_routes.py       # Route recommendation & candidate endpoint tests
│   └── test_scoring.py      # Fallback scoring, normalization, deduplication tests
├── requirements.txt
├── .env.example
├── README.md
└── run.py                   # Server startup runner script
```

---

## 4. Installation & Setup

### Requirements
- Python 3.11+
- pip

### Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

---

## 5. Running the API

### Start Server
```bash
cd backend
python run.py
```
Or with Uvicorn:
```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Interactive Documentation
- **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 6. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | API title and version |
| `GET` | `/health` | Health check (`ok`) |
| `GET` | `/preferences` | List of 5 supported routing preferences |
| `GET` | `/locations` | List of 30 available transit graph locations |
| `POST` | `/candidate-routes` | Candidate transit routes before scoring |
| `POST` | `/recommend` | Multi-criteria ranked route recommendation |

---

## 7. Example Requests & Responses

### Route Recommendation (`POST /recommend`)

**Request:**
```json
{
  "from": "Madurai",
  "to": "Usilampatti",
  "date": "2026-10-10",
  "time": "08:00",
  "preference": "Fastest"
}
```

**Response:**
```json
{
  "from": "Madurai",
  "to": "Usilampatti",
  "date": "2026-10-10",
  "time": "08:00",
  "preference": "Fastest",
  "scoring_mode": "Fastest",
  "routes": [
    {
      "rank": 1,
      "route_id": "CAND-01",
      "path": [
        "Madurai",
        "Usilampatti"
      ],
      "travel_time_min": 95.0,
      "fare": null,
      "waiting_time_min": null,
      "transfers": 0,
      "walking_distance_km": null,
      "score": 1.0,
      "in_vehicle_distance_km": 46.12,
      "transit_route_ids": [
        "TNSTC-USI-01"
      ]
    }
  ]
}
```

---

## 8. Running the Test Suite

Run all tests with pytest:
```bash
cd backend
pytest -v
```
