from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class RootResponse(BaseModel):
    """Response returned by root endpoint."""
    message: str = Field(..., description="API title or greeting message")
    version: str = Field(..., description="API semantic version")


class HealthResponse(BaseModel):
    """Response returned by health check endpoint."""
    status: str = Field(..., description="System health status", examples=["ok"])
    service: str = Field(..., description="Service name identifier")


class PreferencesResponse(BaseModel):
    """Response containing list of supported user routing preferences."""
    preferences: List[str] = Field(
        ...,
        description="Supported routing preference modes",
        examples=[["Fastest", "Cheapest", "Least Waiting", "Fewest Transfers", "Balanced"]]
    )


class LocationItem(BaseModel):
    """Census location details with geographic coordinates and accessibility summary."""
    location_id: str = Field(..., description="Unique Census location identifier", examples=["L0001"])
    location_name: str = Field(..., description="Official Census village or town name", examples=["Melur (M)"])
    location_type: str = Field(..., description="Location administrative classification", examples=["VILLAGE", "TOWN"])
    rural_urban: str = Field(..., description="Rural or Urban designation", examples=["Rural", "Urban"])
    latitude: Optional[float] = Field(None, description="Geographic latitude coordinate (null if unavailable)")
    longitude: Optional[float] = Field(None, description="Geographic longitude coordinate (null if unavailable)")
    subdistrict_code: Optional[int] = Field(None, description="Taluk / subdistrict census code")
    census_location_code: Optional[int] = Field(None, description="Official Census 2011 location code")
    access_status: Optional[str] = Field(None, description="DIRECT_ACCESS, NEARBY_ACCESS, NO_ACCESS_FOUND, or UNRESOLVED")
    nearest_stop_name: Optional[str] = Field(None, description="Name or identifier of nearest validated bus stop")
    access_distance_km: Optional[float] = Field(None, description="Straight-line distance in km to nearest validated transit stop")


class LocationSearchResponse(BaseModel):
    """Response model for location search queries across all 610 Census locations."""
    query: str = Field(..., description="Search query string")
    total: int = Field(..., description="Total matching location count")
    results: List[LocationItem] = Field(..., description="Matching Census village and town records")


class LocationsResponse(BaseModel):
    """Response listing available transit locations across Madurai district."""
    total_locations: int = Field(..., description="Total count of available Census transit locations")
    locations: List[str] = Field(..., description="Alphabetically sorted location names available for routing")


class CoverageResponse(BaseModel):
    """District-wide Census location transit accessibility coverage statistics."""
    total_locations: int = Field(..., description="Total Madurai district Census locations (610)")
    villages: int = Field(..., description="Total villages (570)")
    towns: int = Field(..., description="Total towns (40)")
    locations_with_coordinates: int = Field(..., description="Locations with validated coordinates (472)")
    locations_with_direct_access: int = Field(..., description="Locations with direct transit hub association")
    locations_with_nearby_access: int = Field(..., description="Locations with bus stop within 5 km threshold")
    locations_without_access: int = Field(..., description="Locations with no mapped stop within 5 km")
    unresolved_locations: int = Field(..., description="Locations where coordinates are unavailable (138)")


class CandidateAccessPoint(BaseModel):
    """Candidate transit access point near a village."""
    stop_id: Optional[str] = Field(None, description="Bus stop ID")
    name: str = Field(..., description="Access point name")
    distance_km: float = Field(..., description="Straight-line distance to access point in km")
    distance_type: str = Field(default="STRAIGHT_LINE", description="Distance metric type")


class AccessPointDetail(BaseModel):
    """Accessibility summary for a route endpoint (origin or destination)."""
    status: str = Field(..., description="DIRECT_ACCESS, NEARBY_ACCESS, NO_ACCESS_FOUND, or UNRESOLVED")
    access_point: Optional[str] = Field(None, description="Resolved transit access stop name")
    distance_km: Optional[float] = Field(None, description="Straight-line distance in km to access point (labeled straight-line)")
    distance_type: Optional[str] = Field(None, description="DIRECT or STRAIGHT_LINE")
    transit_hub: Optional[str] = Field(None, description="Connecting transit graph node for inter-town routing")
    candidate_access_points: Optional[List[CandidateAccessPoint]] = Field(None, description="Multiple nearby access points")
    message: Optional[str] = Field(None, description="Informative status message regarding accessibility")


class LocationBrief(BaseModel):
    """Brief representation of an origin or destination Census location."""
    name: str = Field(..., description="Location name")
    type: str = Field(..., description="VILLAGE or TOWN")
    location_id: Optional[str] = Field(None, description="Census location ID")
    latitude: Optional[float] = Field(None, description="Geographic latitude if validated")
    longitude: Optional[float] = Field(None, description="Geographic longitude if validated")


class RouteWaypoint(BaseModel):
    """Geographic waypoint or stop along a route."""
    name: str = Field(..., description="Stop or waypoint name")
    latitude: Optional[float] = Field(None, description="Latitude coordinate (null if unavailable)")
    longitude: Optional[float] = Field(None, description="Longitude coordinate (null if unavailable)")
    is_verified: bool = Field(False, description="True if coordinates are from validated dataset")
    stop_type: str = Field("stop", description="origin, destination, transfer, or stop")


class RouteStage(BaseModel):
    """Individual segment or leg of a journey."""
    stage_number: int = Field(..., description="1-indexed sequence number of this journey stage")
    from_stop: str = Field(..., description="Boarding stop or station")
    to_stop: str = Field(..., description="Alighting stop or station")
    transit_route_id: Optional[str] = Field(None, description="Operating bus route identifier")
    travel_time_min: Optional[float] = Field(None, description="Travel time for this leg in minutes")
    distance_km: Optional[float] = Field(None, description="Distance for this leg in km")
    service_type: Optional[str] = Field(None, description="TRANSIT, FEEDER, or ROAD_LINK")
    is_verified: bool = Field(False, description="True if based on verified transit schedule")


class CandidateRoute(BaseModel):
    """Calculated criteria for an individual candidate transit route before preference scoring."""
    route_id: str = Field(..., description="Unique candidate route identifier", examples=["CAND-01"])
    path: List[str] = Field(..., description="Ordered sequence of transit stops/towns along the route")
    route: Optional[List[str]] = Field(None, description="Alias for path sequence")
    travel_time_min: Optional[float] = Field(None, description="Total in-vehicle travel time estimate in minutes (null if unmeasured)")
    travel_time_minutes: Optional[float] = Field(None, description="Alias for travel_time_min")
    fare: Optional[float] = Field(None, description="Total verified fare in INR (null if not verified in dataset)")
    waiting_time_min: Optional[float] = Field(None, description="Estimated waiting time in minutes (null if not defined in dataset)")
    waiting_time_minutes: Optional[float] = Field(None, description="Alias for waiting_time_min")
    transfers: int = Field(..., description="Total number of transit vehicle transfers along the route")
    walking_distance_km: Optional[float] = Field(None, description="Walking distance in kilometers (null if not mapped for hub)")
    access_distance_km: Optional[float] = Field(None, description="Straight-line distance to transit access points")
    in_vehicle_distance_km: Optional[float] = Field(None, description="Estimated transit road distance in kilometers")
    reliability_score: Optional[float] = Field(None, description="Calculated reliability score between 0.0 and 1.0")
    reliability_rating: Optional[str] = Field(None, description="High, Moderate, or Fair Reliability")
    expected_delay_min: Optional[float] = Field(None, description="Predicted average delay in minutes")
    buffer_time_min: Optional[float] = Field(None, description="Recommended buffer time in minutes for 95% on-time arrival")
    buffer_index: Optional[float] = Field(None, description="Buffer Index (BI = buffer_time / travel_time)")
    planning_time_index: Optional[float] = Field(None, description="Planning Time Index (PTI)")
    reliability_model_mode: Optional[str] = Field(None, description="PRIOR_CALIBRATED or SELF_LEARNING_RECALIBRATED")
    reliability_explanation: Optional[str] = Field(None, description="Explanation of corridor reliability")
    feedback_count: Optional[int] = Field(0, description="Number of crowdsourced rider trip reports for this corridor")
    fare_source: Optional[str] = Field(None, description="VERIFIED_DATASET or COMMUNITY_VERIFIED")
    waiting_time_source: Optional[str] = Field(None, description="VERIFIED_DATASET or COMMUNITY_VERIFIED")
    on_time_rate: Optional[float] = Field(None, description="Empirical on-time ratio from community reports (0.0 to 1.0)")
    avg_reported_delay_min: Optional[float] = Field(None, description="Average reported delay in minutes")
    transit_route_ids: Optional[List[str]] = Field(None, description="Underlying transit route service IDs (e.g., TNSTC route IDs)")
    status: Optional[str] = Field(None, description="Detailed validation status code")
    source: Optional[str] = Field("VALIDATED_ROUTE", description="VALIDATED_ROUTE, AI_ASSISTED, or GEOGRAPHIC_ESTIMATE")
    title: Optional[str] = Field(None, description="Journey title or strategy label")
    strategy: Optional[str] = Field(None, description="Candidate strategy")
    reason: Optional[str] = Field(None, description="Explanation of journey construction")
    geometry: Optional[List[List[float]]] = Field(None, description="List of [latitude, longitude] polyline points")
    waypoints: Optional[List[RouteWaypoint]] = Field(default_factory=list, description="Validated waypoint coordinates along route")
    stages: Optional[List[RouteStage]] = Field(default_factory=list, description="Journey stage breakdown")
    validation_status: Optional[str] = Field(None, description="Human-readable verification status")
    metrics_status: Optional[Dict[str, str]] = Field(default_factory=dict, description="Status of each metric (verified, estimated, unavailable)")
    warnings: Optional[List[str]] = Field(default_factory=list, description="Explicit limitations or disclaimers")


class RankedRoute(BaseModel):
    """Recommended transit route with preference score and assigned rank."""
    rank: int = Field(..., description="Recommendation rank (1 is best)", examples=[1])
    route_id: str = Field(..., description="Candidate route identifier", examples=["CAND-01"])
    path: List[str] = Field(..., description="Ordered sequence of transit stops along the route", examples=[["Madurai", "Usilampatti"]])
    route: Optional[List[str]] = Field(None, description="Alias for path sequence")
    travel_time_min: Optional[float] = Field(None, description="Total travel time in minutes")
    travel_time_minutes: Optional[float] = Field(None, description="Alias for travel_time_min")
    fare: Optional[float] = Field(None, description="Total route fare in INR")
    waiting_time_min: Optional[float] = Field(None, description="Total waiting time in minutes")
    waiting_time_minutes: Optional[float] = Field(None, description="Alias for waiting_time_min")
    transfers: int = Field(..., description="Number of transfers between routes")
    walking_distance_km: Optional[float] = Field(None, description="Walking distance in kilometers")
    access_distance_km: Optional[float] = Field(None, description="Total straight-line distance to transit access points in km")
    score: float = Field(..., description="Normalized composite multi-criteria preference score between 0.0 and 1.0", examples=[1.0])
    in_vehicle_distance_km: Optional[float] = Field(None, description="Total road distance in kilometers")
    reliability_score: Optional[float] = Field(None, description="Calculated reliability score between 0.0 and 1.0")
    reliability_rating: Optional[str] = Field(None, description="High, Moderate, or Fair Reliability")
    expected_delay_min: Optional[float] = Field(None, description="Predicted average delay in minutes")
    buffer_time_min: Optional[float] = Field(None, description="Recommended buffer time in minutes for 95% on-time arrival")
    buffer_index: Optional[float] = Field(None, description="Buffer Index (BI = buffer_time / travel_time)")
    planning_time_index: Optional[float] = Field(None, description="Planning Time Index (PTI)")
    reliability_model_mode: Optional[str] = Field(None, description="PRIOR_CALIBRATED or SELF_LEARNING_RECALIBRATED")
    reliability_explanation: Optional[str] = Field(None, description="Explanation of corridor reliability")
    feedback_count: Optional[int] = Field(0, description="Number of crowdsourced rider trip reports for this corridor")
    fare_source: Optional[str] = Field(None, description="VERIFIED_DATASET or COMMUNITY_VERIFIED")
    waiting_time_source: Optional[str] = Field(None, description="VERIFIED_DATASET or COMMUNITY_VERIFIED")
    on_time_rate: Optional[float] = Field(None, description="Empirical on-time ratio from community reports (0.0 to 1.0)")
    avg_reported_delay_min: Optional[float] = Field(None, description="Average reported delay in minutes")
    transit_route_ids: Optional[List[str]] = Field(None, description="Operating transit route IDs")
    status: Optional[str] = Field(None, description="Detailed validation status code")
    source: Optional[str] = Field("VALIDATED_ROUTE", description="VALIDATED_ROUTE, AI_ASSISTED, or GEOGRAPHIC_ESTIMATE")
    title: Optional[str] = Field(None, description="Journey title or strategy label")
    strategy: Optional[str] = Field(None, description="Candidate strategy")
    reason: Optional[str] = Field(None, description="Explanation of journey construction")
    geometry: Optional[List[List[float]]] = Field(None, description="List of [latitude, longitude] polyline points")
    waypoints: Optional[List[RouteWaypoint]] = Field(default_factory=list, description="Validated waypoint coordinates along route")
    stages: Optional[List[RouteStage]] = Field(default_factory=list, description="Journey stage breakdown")
    validation_status: Optional[str] = Field(None, description="Human-readable verification status")
    metrics_status: Optional[Dict[str, str]] = Field(default_factory=dict, description="Status of each metric (verified, estimated, unavailable)")
    warnings: Optional[List[str]] = Field(default_factory=list, description="Explicit limitations or disclaimers")


class CandidateRoutesRequest(BaseModel):
    """Request model to query candidate routes before ranking."""
    from_location: str = Field(..., alias="from", description="Origin transit location name", examples=["Madurai"])
    to_location: str = Field(..., alias="to", description="Destination transit location name", examples=["Usilampatti"])
    date: str = Field("2026-10-10", description="Travel date in YYYY-MM-DD format", examples=["2026-10-10"])
    time: str = Field("08:00", description="Travel departure time in HH:MM format", examples=["08:00"])

    model_config = ConfigDict(populate_by_name=True)


class CandidateRoutesResponse(BaseModel):
    """Response containing generated candidate routes before preference scoring."""
    from_location: str = Field(..., alias="from", description="Origin transit location")
    to_location: str = Field(..., alias="to", description="Destination transit location")
    date: str = Field(..., description="Travel date")
    time: str = Field(..., description="Travel time")
    origin: Optional[LocationBrief] = Field(None, description="Origin Census location details")
    destination: Optional[LocationBrief] = Field(None, description="Destination Census location details")
    origin_access: Optional[AccessPointDetail] = Field(None, description="Origin transit access point details")
    destination_access: Optional[AccessPointDetail] = Field(None, description="Destination transit access point details")
    total_candidates: int = Field(..., description="Number of candidate routes found")
    candidates: List[CandidateRoute] = Field(..., description="List of generated candidate routes and metrics")
    level: Optional[str] = Field("LEVEL 1: VALIDATED ROUTE", description="LEVEL 1: VALIDATED ROUTE, LEVEL 2: AI-ASSISTED ROUTE, or LEVEL 3: GEOGRAPHIC ESTIMATE")
    source: Optional[str] = Field("VALIDATED_ROUTE", description="VALIDATED_ROUTE, AI_ASSISTED, or GEOGRAPHIC_ESTIMATE")
    calculation_explanation: Optional[str] = Field(None, description="Explanation of how the route was calculated")
    warnings: List[str] = Field(default_factory=list, description="System-level route warnings and missing information notices")

    model_config = ConfigDict(populate_by_name=True)


class RouteRecommendRequest(BaseModel):
    """Request model for transit route recommendation."""
    from_location: str = Field(..., alias="from", description="Origin transit location name", examples=["Madurai"])
    to_location: str = Field(..., alias="to", description="Destination transit location name", examples=["Usilampatti"])
    date: str = Field("2026-10-10", description="Travel date in YYYY-MM-DD format", examples=["2026-10-10"])
    time: str = Field("08:00", description="Travel departure time in HH:MM format", examples=["08:00"])
    preference: str = Field(
        default="Fastest",
        description="Routing preference: Fastest, Cheapest, Least Waiting, Fewest Transfers, or Balanced",
        examples=["Fastest"]
    )

    model_config = ConfigDict(populate_by_name=True)


class RouteRecommendResponse(BaseModel):
    """Response model containing ranked route recommendations."""
    from_location: str = Field(..., alias="from", description="Origin transit location")
    to_location: str = Field(..., alias="to", description="Destination transit location")
    date: str = Field(..., description="Travel date")
    time: str = Field(..., description="Travel time")
    preference: str = Field(..., description="Requested user preference")
    scoring_mode: str = Field(..., description="Actual scoring mode applied (identifies fallback if criterion unavailable)")
    origin: Optional[LocationBrief] = Field(None, description="Origin Census location details")
    destination: Optional[LocationBrief] = Field(None, description="Destination Census location details")
    origin_access: Optional[AccessPointDetail] = Field(None, description="Origin transit access point details")
    destination_access: Optional[AccessPointDetail] = Field(None, description="Destination transit access point details")
    routes: List[RankedRoute] = Field(..., description="Ranked list of recommended routes")
    level: Optional[str] = Field("LEVEL 1: VALIDATED ROUTE", description="LEVEL 1: VALIDATED ROUTE, LEVEL 2: AI-ASSISTED ROUTE, or LEVEL 3: GEOGRAPHIC ESTIMATE")
    source: Optional[str] = Field("VALIDATED_ROUTE", description="VALIDATED_ROUTE, AI_ASSISTED, or GEOGRAPHIC_ESTIMATE")
    calculation_explanation: Optional[str] = Field(None, description="Explanation of how the route was calculated")
    warnings: List[str] = Field(default_factory=list, description="System-level route warnings and missing information notices")

    model_config = ConfigDict(populate_by_name=True)


# ==============================================================================
# Gemini Structured Output Schemas (Validated with Pydantic)
# ==============================================================================

class GeminiCandidateItem(BaseModel):
    """Individual candidate route suggested by Gemini."""
    title: str = Field(default="AI Candidate Journey", description="Route title")
    strategy: str = Field(default="AI-Assisted Corridor", description="Routing strategy")
    path: List[str] = Field(..., description="Ordered list of location names from origin to destination")
    transfers: int = Field(default=0, description="Estimated vehicle transfers")
    reason: str = Field(default="", description="Reason for intermediate connections")


class GeminiRouteResponse(BaseModel):
    """Top-level structured JSON response expected from Gemini."""
    candidates: List[GeminiCandidateItem] = Field(
        default_factory=list,
        description="List of candidate routes suggested by Gemini"
    )


# ==============================================================================
# Tamil Signboard OCR & Translation Schemas
# ==============================================================================

class SignboardOcrResponse(BaseModel):
    """Result returned after processing a Tamil signboard image."""
    success: bool = Field(..., description="True if image was processed without critical errors")
    error: Optional[str] = Field(None, description="Error message if processing failed")
    raw_text: str = Field(..., description="Recognized Tamil text exactly as extracted")
    cleaned_text: str = Field(..., description="Cleaned Tamil text")
    primary_destination: Optional[str] = Field(None, description="Isolated primary destination in Tamil")
    via_places: List[str] = Field(default_factory=list, description="Intermediate via towns mentioned on board")
    detected_language: str = Field(default="ta", description="Detected language code (default 'ta' for Tamil)")
    route_numbers: List[str] = Field(default_factory=list, description="Extracted bus route numbers (e.g. ['77B', '4A'])")
    clarity: str = Field(..., description="Image clarity assessment: 'clear', 'partially_blurred', or 'blurry'")
    confidence_score: float = Field(..., description="OCR extraction certainty score (0.0 to 1.0)")
    requires_user_correction: bool = Field(..., description="True if user should verify or correct the extracted text")
    source: str = Field(..., description="Extraction engine: GEMINI_VISION_OCR or MANUAL_INPUT_FALLBACK")
    notice: Optional[str] = Field(None, description="Informative user guidance or warning")


class SignboardTranslateRequest(BaseModel):
    """Request to translate verified/corrected Tamil text into another Indian language."""
    tamil_text: str = Field(..., description="Corrected or recognized Tamil text from the signboard")
    target_language: str = Field(default="en", description="Target language code: en, ml, te, kn, hi, ta")
    route_numbers: Optional[List[str]] = Field(default_factory=list, description="Optional route numbers to preserve")


class SignboardTranslateResponse(BaseModel):
    """Multilingual translation result for a bus destination board."""
    success: bool = Field(..., description="True if translation succeeded")
    error: Optional[str] = Field(None, description="Error message if translation failed")
    original_text: str = Field(..., description="Original Tamil text")
    translated_text: str = Field(..., description="Translated signboard text in target language")
    destination_name: str = Field(..., description="Translated primary destination name")
    via_points: List[str] = Field(default_factory=list, description="Translated intermediate via stops")
    target_lang: str = Field(..., description="Target language code")
    target_lang_name: str = Field(..., description="Target language English name")
    target_lang_native: Optional[str] = Field(None, description="Target language native script name")
    route_numbers: List[str] = Field(default_factory=list, description="Preserved route numbers")
    source: str = Field(..., description="Translation source: GEMINI_TRANSLATION or REGIONAL_DICTIONARY_FALLBACK")
    explanation: Optional[str] = Field(None, description="Notes on translation or transliteration")


class SignboardMatchRequest(BaseModel):
    """Request to correlate recognized/translated destination with network locations and planned journey."""
    tamil_text: str = Field(..., description="Recognized or corrected Tamil text")
    translated_destination: Optional[str] = Field(None, description="Translated destination string")
    planned_destination: Optional[str] = Field(None, description="User's currently planned destination location")
    planned_route_path: Optional[List[str]] = Field(default_factory=list, description="Full node sequence of currently planned route")


class CandidateLocationMatch(BaseModel):
    """Matched Census location or transit hub."""
    location_name: str = Field(..., description="Matched English location name")
    location_id: Optional[str] = Field(None, description="Census location ID or hub code")
    location_type: str = Field(..., description="VILLAGE, TOWN, or TRANSIT_HUB")
    matched_via: str = Field(..., description="Match method: TAMIL_SCRIPT_EXACT, FUZZY_NAME_MATCH, or GRAPH_HUB_MATCH")
    confidence: float = Field(..., description="Confidence score between 0.0 and 1.0")
    latitude: Optional[float] = Field(None, description="Location latitude")
    longitude: Optional[float] = Field(None, description="Location longitude")
    is_transit_hub: bool = Field(False, description="True if location is a major transit graph hub")


class JourneyComparisonDetail(BaseModel):
    """Details of how the signboard compares with traveler's selected journey."""
    has_planned_journey: bool = Field(..., description="True if planned destination/route was provided")
    planned_destination: Optional[str] = Field(None, description="User's intended destination")
    status: str = Field(..., description="MATCH_CONFIRMED, MATCH_CORRIDOR_VIA, DESTINATION_MISMATCH, or NO_PLANNED_JOURNEY")
    is_match: Optional[bool] = Field(None, description="True if bus destination serves planned journey")
    alert_level: Optional[str] = Field(None, description="success, info, or warning")
    title: Optional[str] = Field(None, description="User-facing summary headline")
    message: str = Field(..., description="Detailed advice for the traveler")


class SignboardMatchResponse(BaseModel):
    """Full destination matching and journey comparison response."""
    success: bool = Field(..., description="True if match analysis completed")
    raw_tamil_text: str = Field(..., description="Evaluated Tamil text")
    translated_destination: Optional[str] = Field(None, description="Evaluated translated destination")
    primary_match: Optional[CandidateLocationMatch] = Field(None, description="Top matched Census location or hub")
    all_candidate_matches: List[CandidateLocationMatch] = Field(default_factory=list, description="Top candidate matches")
    comparison_with_planned_journey: JourneyComparisonDetail = Field(..., description="Comparison with user's planned trip")
    safety_warning: str = Field(..., description="Mandatory travel safety disclaimer")


class SampleSignboardItem(BaseModel):
    """Curated sample signboard for demonstration and testing."""
    sample_id: str
    title: str
    tamil_text: str
    destination_en: str
    route_number: str
    description: str


class SampleSignboardsResponse(BaseModel):
    """List of curated test Tamil signboards."""
    samples: List[SampleSignboardItem]


# ==============================================================================
# Crowdsourced Trip Feedback & Self-Learning Reliability Calibration Schemas
# ==============================================================================

class TripFeedbackRequest(BaseModel):
    """Rider-submitted actual trip observation for corridor verification & ML calibration."""
    origin: str = Field(..., min_length=1, description="Starting location name")
    destination: str = Field(..., min_length=1, description="Destination location name")
    fare_paid_inr: Optional[float] = Field(None, ge=1, le=2000, description="Actual ticket fare paid in INR")
    waiting_time_min: Optional[float] = Field(None, ge=0, le=240, description="Actual waiting time in minutes")
    actual_travel_time_min: Optional[float] = Field(None, ge=1, le=720, description="Actual in-vehicle travel time in minutes")
    expected_travel_time_min: Optional[float] = Field(None, ge=1, le=720, description="Predicted travel time shown before trip")
    transfers: int = Field(0, ge=0, le=8, description="Number of bus transfers made")
    distance_km: Optional[float] = Field(None, ge=0.1, le=500, description="Corridor distance in km")
    stop_count: int = Field(2, ge=2, le=50, description="Number of stops/nodes along path")
    departure_time: str = Field("08:00", description="Departure time (HH:MM)")
    status: str = Field("on_time", description="Arrival punctuality: on_time, delayed, or very_delayed")
    crowding: str = Field("medium", description="Bus crowding level: low, medium, or high")
    notes: Optional[str] = Field(None, max_length=240, description="Optional commuter observation")


class CorridorFeedbackStats(BaseModel):
    """Aggregated empirical community statistics for a transit corridor."""
    corridor_key: str
    origin: str
    destination: str
    report_count: int
    community_verified: bool
    median_fare_inr: Optional[float] = None
    avg_waiting_time_min: Optional[float] = None
    avg_actual_travel_time_min: Optional[float] = None
    mean_delay_min: Optional[float] = None
    delay_std_min: Optional[float] = None
    on_time_rate: Optional[float] = None
    last_reported_at: Optional[str] = None


class ReliabilityModelStatus(BaseModel):
    """Transparent status of the self-learning reliability regression model."""
    model_mode: str
    training_samples: int
    mae_min: Optional[float] = None
    weights: Dict[str, float]
    last_recalibrated_at: Optional[str] = None


class TripFeedbackResponse(BaseModel):
    """Response after recording a rider trip report and recalibrating the reliability model."""
    success: bool
    report_id: str
    corridor_key: str
    corridor_stats: CorridorFeedbackStats
    calibration_status: ReliabilityModelStatus
    message: str


class FeedbackStatsResponse(BaseModel):
    """Global & corridor-level crowdsourced feedback summary and model calibration status."""
    total_reports: int
    corridors_covered: int
    corridor_stats: Optional[CorridorFeedbackStats] = None
    calibration_status: ReliabilityModelStatus
    recent_reports: List[Dict[str, Any]] = Field(default_factory=list)


# ==============================================================================
# Grounded Multilingual Transit Chatbot Schemas
# ==============================================================================

class ChatMessage(BaseModel):
    """Single message turn in the conversation history."""
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., max_length=2000)


class ChatRouteAction(BaseModel):
    """Structured route action returned when the chatbot resolves a trip query."""
    model_config = ConfigDict(populate_by_name=True)

    from_location: str = Field(..., alias="from")
    to_location: str = Field(..., alias="to")
    time: str = "08:00"
    preference: str = "Fastest"
    travel_time_min: Optional[float] = None
    transfers: int = 0
    reliability_score: Optional[float] = None
    fare: Optional[float] = None
    fare_source: Optional[str] = None
    feedback_count: int = 0
    source: Optional[str] = None
    path: List[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    """Incoming request to ROUTEZA grounded transit chatbot."""
    message: str = Field(..., min_length=1, max_length=1000, description="User question or prompt")
    history: List[ChatMessage] = Field(default_factory=list, description="Recent conversation turns")
    context: Optional[Dict[str, Any]] = Field(None, description="Optional active journey context from UI")
    language: str = Field("en", description="Preferred response language hint (en, ta, ml, te, kn, hi)")


class ChatResponse(BaseModel):
    """Grounded response from ROUTEZA transit assistant."""
    success: bool
    reply: str
    source: str
    suggested_route: Optional[ChatRouteAction] = None
    quick_actions: List[str] = Field(default_factory=list)
    error: Optional[str] = None

