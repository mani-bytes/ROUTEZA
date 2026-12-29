# ROUTEZA — Machine Learning Methodology & Reliability Engineering

**Document Identifier:** `ROUTEZA-DOC-05`  
**System Title:** Machine Learning-Based Reliability-Aware Multi-Criteria Route Recommendation System for Public Transportation in Rural and Semi-Urban Tamil Nadu  
**Target District:** Madurai District, Tamil Nadu, India  

---

## 1. Truthful State of Machine Learning in the Audited Codebase

To maintain complete academic, scientific, and professional integrity, the operational status of machine learning in the ROUTEZA repository is documented with strict empirical accuracy:

### 1.1 What Is Currently Implemented
1. **Corridor Reliability Engine (`backend/app/services/reliability_engine.py`):** Calculates empirical delay variance, 95th-percentile buffer time ($T_{95}$), Buffer Index ($BI$), Planning Time Index ($PTI$), and qualitative punctuality ratings (`High`, `Moderate`, `Fair Reliability`) across regional highways (NH-744, NH-44, SH-72, Feeder) and peak dispatch windows.
2. **Reliability-Aware Multi-Criteria Scorer (`backend/app/services/route_scorer.py`):** Incorporates `reliability_score` alongside travel time, transfers, fares, waiting times, and walking distance, introducing the `"Most Reliable"` routing preference mode with direct min-max normalization.
3. **Foundation Model Multimodal Vision (Google Gemini 2.5 Flash):** Implemented in `backend/app/services/ocr_service.py` for Tamil bus destination board optical character recognition, route number isolation, and image clarity assessment.
4. **Generative Neural Translation:** Implemented in `backend/app/services/translation_service.py` to translate verified Tamil place names and transit terminology into five major Indian languages (English, Malayalam, Telugu, Kannada, Hindi) while strictly preserving alphanumeric route codes.
5. **Structured Prompt Route Reasoning:** Implemented in `backend/app/services/ai_route_engine.py` to propose candidate road corridors for disconnected habitations, strictly validated against the Census location registry.
6. **Web Speech Synthesis Accessibility:** Implemented in `frontend/src/pages/SignboardPage.jsx` providing native voice pronunciation of translated destinations in regional Indian dialects.

### 1.2 Data Availability Boundary & Supervised Training Roadmap
1. **Absence of Real-Time AVL Telematics Feeds:** In rural and semi-urban Tamil Nadu, the Tamil Nadu State Transport Corporation (TNSTC) and private mini-bus operators do not publish open real-time GPS feeds or live AVL APIs.
2. **Deterministic & Statistical Reliability Implementation:** To prevent fabricating synthetic delay distributions, ROUTEZA implements transportation-engineering reliability indicators (FHWA Buffer Index & Planning Time Index) parameterized by road classification, junction counts, and historical peak hours.
3. **Future Supervised Model Training:** When live crowd-sourced or open AVL data is collected, the supervised XGBoost / LightGBM regressors detailed below can be seamlessly loaded into the existing engine.

---

## 2. Proposed Machine Learning Reliability Architecture (B.Tech Project Phase 5)

To advance ROUTEZA from an analytical multi-criteria recommender to a machine learning-based reliability-aware routing system, this section details the complete, production-grade machine learning methodology designed for implementation.

```mermaid
graph TD
    subgraph DataCollection [1. Empirical Data Ingestion]
        GPSLogs[Crowd-Sourced Commuter GPS Traces]
        DepTimes[Terminal Dispatch Station Timekeeper Logs]
        WeatherAPI[Open-Meteo Historic Rain / Temperature]
        CalendarFeats[Regional Market / Shandy / Festival Calendar]
    end

    subgraph FeaturePipeline [2. Feature Engineering & Preprocessing]
        Impute[Median & KNN Imputation]
        SpatialFeats[Road Class, Stops, Route Length]
        TemporalFeats[Hour, Day of Week, Market Day Flag]
        VarianceCalc[Historical Buffer Index & Variance]
        Scaler[Robust / StandardScaler]
    end

    subgraph MLModels [3. Supervised Model Training & Evaluation]
        XGBoost[XGBoost Regressor]
        LightGBM[LightGBM Regressor]
        RandomForest[Random Forest Ensemble]
        CrossVal[5-Fold Time-Series Cross-Validation]
    end

    subgraph InferenceEngine [4. Reliability Metric Generation]
        PredDelay[Predicted Travel Time & Delay Variance]
        RelScore[Reliability Index: RBI & On-Time Probability]
    end

    subgraph Integration [5. Multi-Criteria Route Ranking]
        MCDM[6-Criterion Preference Scorer: Travel Time, Fare, Waiting, Transfers, Walking, Reliability]
    end

    GPSLogs --> Impute
    DepTimes --> Impute
    WeatherAPI --> SpatialFeats
    CalendarFeats --> TemporalFeats
    Impute --> SpatialFeats
    SpatialFeats --> VarianceCalc
    TemporalFeats --> VarianceCalc
    VarianceCalc --> Scaler
    Scaler --> XGBoost
    Scaler --> LightGBM
    Scaler --> RandomForest
    XGBoost --> CrossVal
    LightGBM --> CrossVal
    RandomForest --> CrossVal
    CrossVal --> PredDelay
    PredDelay --> RelScore
    RelScore --> MCDM
```

---

## 3. Data Collection & Preprocessing Strategy

### 3.1 Data Sources
Because centralized AVL data is unavailable, an empirical data collection protocol is established:
1. **Terminal Timekeeper Departure Logs:** Manual collection of actual departure and arrival times across three major Madurai terminals:
   - Periyar Bus Stand (Central town services)
   - Arapalayam Bus Stand (Western & northern mofussil services: Theni, Dindigul, Batlagundu)
   - Mattuthavani / MGR Bus Stand (Eastern & southern express services: Melur, Sivagangai, Thirumangalam)
2. **Crowd-Sourced Journey Logs:** Commuter check-ins via the ROUTEZA mobile interface recording scheduled departure vs actual arrival timestamp at destinated bus stands.
3. **Synthetic Calibrated Simulation:** For unmapped rural interior corridors, a physics-based transit simulation incorporates road surface quality, village crossing speed penalties, and bridge bottlenecks.

### 3.2 Preprocessing & Missing Value Imputation
- **Outlier Elimination:** Journeys with GPS speeds exceeding $100\text{ km/h}$ or durations exceeding $4\times$ the median corridor time (caused by vehicle breakdown or driver app closure) are removed using the Interquartile Range ($IQR$) filter:
  $$\text{Valid Range} = [Q_1 - 1.5 \cdot IQR, \; Q_3 + 1.5 \cdot IQR]$$
- **Missing Value Handling:** For intermittent GPS dropouts in rural interior taluks (e.g., Sedapatti or Usilampatti hillocks), linear interpolation along the road geometry polyline is applied.
- **Categorical Encoding:** One-Hot Encoding for categorical transit features (Bus Service Tier: Ordinary, Semi-Deluxe, Express; Taluk Identifier).

---

## 4. Feature Engineering

To predict transit travel time and route reliability, each transit corridor segment $e = (u, v)$ is enriched with 16 domain-specific features:

| Feature Category | Feature Name | Data Type | Description & Mathematical Definition |
| :--- | :--- | :---: | :--- |
| **Spatial / Network** | `road_length_km` | Float | OSRM road distance between hubs $u$ and $v$ |
| | `road_classification` | Categorical | National Highway (`NH`), State Highway (`SH`), Major District Road (`MDR`), Rural Link (`ODR`) |
| | `stop_count` | Integer | Total mapped and informal request stops along edge |
| | `turn_complexity` | Float | Cumulative angular directional deviation along polyline (degrees per km) |
| **Temporal** | `hour_of_day` | Integer | Departure hour ($0 \le h \le 23$) |
| | `is_peak_hour` | Binary | 1 if $07:30 \le t \le 10:00$ or $16:30 \le t \le 19:30$; 0 otherwise |
| | `day_of_week` | Integer | Monday (0) through Sunday (6) |
| | `is_weekend` | Binary | 1 for Saturday and Sunday; 0 for weekdays |
| **Socio-Economic** | `is_shandy_market_day` | Binary | 1 if destination hub hosts a regional weekly market (e.g., Usilampatti cattle market on Thursdays) |
| | `festival_surge_flag` | Binary | 1 during major regional temple festivals (e.g., Chithirai Festival in Madurai) |
| **Meteorological** | `precipitation_mm` | Float | Live or historical rainfall intensity from Open-Meteo API |
| **Operational** | `service_type` | Categorical | `ORDINARY` (halts at all stops), `SEMI_DELUXE`, `POINT_TO_POINT` |
| | `historical_avg_speed` | Float | Baseline corridor speed over preceding 30 days ($\text{km/h}$) |
| | `scheduled_duration_min` | Float | Timetable duration published by depot |
| **Reliability Targets** | `actual_duration_min` | Float | Ground-truth observed transit run time (Target $Y_1$) |
| | `delay_minutes` | Float | $\max(0, \text{actual\_duration} - \text{scheduled\_duration})$ (Target $Y_2$) |

---

## 5. Mathematical Formulations of Route Reliability

In transportation engineering, reliability is defined as the consistency and predictability of travel times across repeat trips under identical nominal conditions. ROUTEZA formulates route reliability using three rigorous metrics:

### 5.1 Buffer Index ($BI$) & Reliability Buffer Index ($RBI$)
The Buffer Index represents the percentage of extra time a passenger must budget above the median travel time to arrive on time with 95% confidence:

$$BI(r) = \frac{T_{95}(r) - T_{50}(r)}{T_{50}(r)}$$

where:
- $T_{95}(r)$ is the 95th percentile travel time for route $r$.
- $T_{50}(r)$ is the median (50th percentile) travel time for route $r$.

A lower Buffer Index indicates a highly reliable corridor where traffic congestion and boarding delays fluctuate minimally.

### 5.2 Planning Time Index ($PTI$)
The Planning Time Index compares the 95th percentile travel time to free-flow travel time:

$$PTI(r) = \frac{T_{95}(r)}{T_{\text{free-flow}}(r)}$$

where $T_{\text{free-flow}}(r) = \frac{\text{Distance}}{\text{SpeedLimit}}$.

### 5.3 Normalized Route Reliability Score ($R_{\text{rel}}(r)$)
To incorporate reliability into ROUTEZA's multi-criteria utility function, the estimated delay variance and buffer index are mapped onto the unit interval $[0.0, 1.0]$, where **$1.0$ indicates perfect schedule consistency** and **$0.0$ indicates severe volatility**:

$$R_{\text{rel}}(r) = \exp \left( - \lambda \cdot BI(r) - \gamma \cdot \frac{\sigma(r)}{\mu(r)} \right)$$

where:
- $\sigma(r)$ is the standard deviation of travel time along route $r$.
- $\mu(r)$ is the expected (mean) travel time along route $r$.
- $\lambda, \gamma > 0$ are calibration scaling coefficients (default $\lambda = 0.5, \gamma = 0.5$).

---

## 6. Model Selection, Training & Evaluation

### 6.1 Candidate Algorithms
Three supervised machine learning architectures are designated for transit delay and reliability regression:

1. **LightGBM (Light Gradient Boosting Machine):**
   - *Advantage:* Highly efficient histogram-based gradient boosting capable of handling sparse categorical features (taluk IDs, road classes) with low memory overhead.
   - *Primary Task:* Predicting expected travel duration $\hat{T}(r)$ and 95th percentile duration $\hat{T}_{95}(r)$ via quantile loss:
     $$\mathcal{L}_{\alpha}(y, \hat{y}) = \max(\alpha(y - \hat{y}), (1 - \alpha)(\hat{y} - y)), \quad \alpha \in \{0.50, 0.95\}$$
2. **XGBoost (Extreme Gradient Boosting):**
   - *Advantage:* Robust regularization ($L_1$ and $L_2$) preventing overfitting on unmapped rural road segments with limited sample counts.
3. **Random Forest Regressor:**
   - *Advantage:* Non-parametric ensemble capable of generating empirical variance estimates directly across individual decision tree predictions.

### 6.2 Evaluation Metrics
The predictive models must be evaluated against ground-truth validation splits using four standard metrics:

$$\text{RMSE} = \sqrt{\frac{1}{N} \sum_{i=1}^N (y_i - \hat{y}_i)^2}$$

$$\text{MAE} = \frac{1}{N} \sum_{i=1}^N |y_i - \hat{y}_i|$$

$$\text{MAPE} = \frac{100\%}{N} \sum_{i=1}^N \left| \frac{y_i - \hat{y}_i}{y_i} \right|$$

$$R^2 = 1 - \frac{\sum_{i=1}^N (y_i - \hat{y}_i)^2}{\sum_{i=1}^N (y_i - \bar{y})^2}$$

---

## 7. Integration into Route Recommendation Engine

Once trained, the machine learning reliability module integrates directly into `backend/app/services/route_scorer.py`:

### 7.1 Expanded 6-Criterion Preference Weight Matrix

| Preference Mode | Travel Time ($T$) | Fare ($C$) | Waiting Time ($W$) | Transfers ($X$) | Walking ($D$) | Reliability ($R_{\text{rel}}$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Fastest** | **0.55** | 0.00 | 0.00 | 0.10 | 0.15 | **0.20** |
| **Most Reliable** | 0.15 | 0.00 | 0.10 | 0.10 | 0.10 | **0.55** |
| **Cheapest** | 0.10 | **0.60** | 0.00 | 0.05 | 0.10 | 0.15 |
| **Least Waiting**| 0.10 | 0.00 | **0.60** | 0.10 | 0.10 | 0.10 |
| **Fewest Transfers**| 0.10 | 0.00 | 0.00 | **0.60** | 0.15 | 0.15 |
| **Balanced** | 0.25 | 0.18 | 0.14 | 0.12 | 0.11 | **0.20** |

### 7.2 Composite Multi-Criteria Scoring Formula

For every candidate route $r \in \mathcal{R}$:

$$\text{Score}(r) = \sum_{c \in \text{CostCriteria}} w'_c \cdot \left[ 1.0 - \frac{c(r) - \min_{r'} c(r')}{\max_{r'} c(r') - \min_{r'} c(r')} \right] + w'_{\text{rel}} \cdot \left[ \frac{R_{\text{rel}}(r) - \min_{r'} R_{\text{rel}}(r')}{\max_{r'} R_{\text{rel}}(r') - \min_{r'} R_{\text{rel}}(r')} \right]$$

where $w'_c$ represents the dynamically renormalized weight vector taking into account data availability. Notice that while cost criteria ($T, C, W, X, D$) use **inverse** min-max scaling (lower is better), the reliability score $R_{\text{rel}}$ uses **direct** min-max scaling (higher is better).

