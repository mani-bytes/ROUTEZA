from fastapi import APIRouter, Query, status, UploadFile, File
from app.config import settings
from app.models.schemas import (
    RootResponse,
    HealthResponse,
    PreferencesResponse,
    LocationsResponse,
    LocationSearchResponse,
    CoverageResponse,
    CandidateRoutesRequest,
    CandidateRoutesResponse,
    RouteRecommendRequest,
    RouteRecommendResponse,
    SignboardOcrResponse,
    SignboardTranslateRequest,
    SignboardTranslateResponse,
    SignboardMatchRequest,
    SignboardMatchResponse,
    SampleSignboardsResponse,
    SampleSignboardItem,
    TripFeedbackRequest,
    TripFeedbackResponse,
    FeedbackStatsResponse,
    ReliabilityModelStatus,
    ChatRequest,
    ChatResponse,
)
from app.services.data_loader import data_loader
from app.services.route_generator import route_generator
from app.services.route_scorer import route_scorer
from app.services.feedback_service import feedback_service
from app.services.chatbot_service import chatbot_service
from app.services.ocr_service import signboard_ocr_service
from app.services.translation_service import translation_service
from app.services.destination_matcher import destination_matcher

router = APIRouter()



@router.get(
    "/",
    response_model=RootResponse,
    summary="API Root Information",
    description="Returns welcome message and API version for the Madurai Transit Route Recommendation API."
)
async def get_root() -> RootResponse:
    """Return API basic identity and version."""
    return RootResponse(
        message=settings.APP_NAME,
        version=settings.APP_VERSION,
    )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Returns the operational status and service identifier."
)
async def get_health() -> HealthResponse:
    """Return health check response."""
    return HealthResponse(
        status="ok",
        service=settings.APP_NAME,
    )


@router.get(
    "/preferences",
    response_model=PreferencesResponse,
    summary="List Supported Preferences",
    description="Returns list of available route optimization preference modes."
)
async def get_preferences() -> PreferencesResponse:
    """Return supported routing preferences."""
    return PreferencesResponse(
        preferences=route_scorer.get_supported_preferences()
    )


@router.get(
    "/locations",
    response_model=LocationsResponse,
    summary="List Transit Locations",
    description="Returns all 610 Madurai Census locations (570 villages, 40 towns) that can be used as origin or destination."
)
async def get_locations() -> LocationsResponse:
    """Return list of all 610 Census locations."""
    if not data_loader.is_loaded:
        data_loader.load()
    return LocationsResponse(
        total_locations=len(data_loader.locations),
        locations=data_loader.locations,
    )


@router.get(
    "/locations/search",
    response_model=LocationSearchResponse,
    summary="Search Census Locations",
    description="Search across all 610 Madurai Census locations (570 villages, 40 towns) by exact, partial, or case-insensitive match."
)
async def search_locations(
    q: str = Query("", description="Search query text for village or town name"),
    limit: int = Query(50, ge=1, le=610, description="Maximum number of results to return")
) -> LocationSearchResponse:
    """Search all 610 Madurai Census locations."""
    if not data_loader.is_loaded:
        data_loader.load()
    results = data_loader.search_locations(query=q, limit=limit)
    return LocationSearchResponse(
        query=q,
        total=len(results),
        results=results,
    )


@router.get(
    "/coverage",
    response_model=CoverageResponse,
    summary="Census Location Coverage Statistics",
    description="Returns calculated district-wide coverage metrics across all 610 Madurai Census locations."
)
async def get_coverage() -> CoverageResponse:
    """Return actual calculated district coverage statistics."""
    if not data_loader.is_loaded:
        data_loader.load()
    stats = data_loader.get_coverage_stats()
    return CoverageResponse(**stats)


from app.services.ai_route_engine import ai_route_engine


@router.get(
    "/candidate-routes",
    response_model=CandidateRoutesResponse,
    summary="Get Candidate Routes (Query Parameters)",
    description="Computes candidate transit paths between Census origin and destination with raw criteria before scoring."
)
async def get_candidate_routes(
    from_location: str = Query(..., alias="from", description="Origin transit location name", examples=["Madurai"]),
    to_location: str = Query(..., alias="to", description="Destination transit location name", examples=["Usilampatti"]),
    date: str = Query("2026-10-10", description="Travel date in YYYY-MM-DD format"),
    time: str = Query("08:00", description="Travel departure time in HH:MM format"),
    preference: str = Query("Fastest", description="User routing preference")
) -> CandidateRoutesResponse:
    """Generate candidate routes using query parameters."""
    result = route_generator.generate_candidate_routes(
        from_location=from_location,
        to_location=to_location,
        date=date,
        time=time,
        preference=preference,
    )
    return CandidateRoutesResponse(
        from_location=from_location,
        to_location=to_location,
        date=date,
        time=time,
        origin=result.get("origin"),
        destination=result.get("destination"),
        origin_access=result.get("origin_access"),
        destination_access=result.get("destination_access"),
        total_candidates=len(result.get("candidates", [])),
        candidates=result.get("candidates", []),
        level=result.get("level", "LEVEL 1: VALIDATED ROUTE"),
        source=result.get("source", "VALIDATED_ROUTE"),
        calculation_explanation=result.get("calculation_explanation"),
        warnings=result.get("warnings", []),
    )


@router.post(
    "/candidate-routes",
    response_model=CandidateRoutesResponse,
    summary="Generate Candidate Routes (JSON Body)",
    description="Computes candidate transit paths between Census origin and destination with raw criteria before scoring."
)
async def post_candidate_routes(request: CandidateRoutesRequest) -> CandidateRoutesResponse:
    """Generate candidate routes and calculate their multi-criteria metrics before ranking."""
    result = route_generator.generate_candidate_routes(
        from_location=request.from_location,
        to_location=request.to_location,
        date=request.date,
        time=request.time,
    )
    return CandidateRoutesResponse(
        from_location=request.from_location,
        to_location=request.to_location,
        date=request.date,
        time=request.time,
        origin=result.get("origin"),
        destination=result.get("destination"),
        origin_access=result.get("origin_access"),
        destination_access=result.get("destination_access"),
        total_candidates=len(result.get("candidates", [])),
        candidates=result.get("candidates", []),
        level=result.get("level", "LEVEL 1: VALIDATED ROUTE"),
        source=result.get("source", "VALIDATED_ROUTE"),
        calculation_explanation=result.get("calculation_explanation"),
        warnings=result.get("warnings", []),
    )


@router.post(
    "/ai/candidate-routes",
    response_model=CandidateRoutesResponse,
    summary="Generate AI Candidate Routes",
    description="Dedicated endpoint invoking Gemini AI and geographic route estimation directly."
)
async def post_ai_candidate_routes(request: CandidateRoutesRequest) -> CandidateRoutesResponse:
    """Dedicated endpoint for AI-assisted candidate generation."""
    result = ai_route_engine.calculate_ai_routes(
        from_location=request.from_location,
        to_location=request.to_location,
        date=request.date,
        time=request.time,
    )
    return CandidateRoutesResponse(
        from_location=request.from_location,
        to_location=request.to_location,
        date=request.date,
        time=request.time,
        origin=result.get("origin"),
        destination=result.get("destination"),
        origin_access=result.get("origin_access"),
        destination_access=result.get("destination_access"),
        total_candidates=len(result.get("candidates", [])),
        candidates=result.get("candidates", []),
        level=result.get("level", "LEVEL 2: AI-ASSISTED ROUTE"),
        source=result.get("source", "AI_ASSISTED"),
        calculation_explanation=result.get("calculation_explanation"),
        warnings=result.get("warnings", []),
    )


@router.post(
    "/recommend",
    response_model=RouteRecommendResponse,
    summary="Recommend Ranked Routes",
    description=(
        "Generates candidate transit routes, evaluates travel time, transfers, fare, waiting time, "
        "and walking distance, applies preference-based normalization, and returns ranked recommendations."
    )
)
async def post_recommend(request: RouteRecommendRequest) -> RouteRecommendResponse:
    """Generate, score, and rank transit routes based on user preference."""
    result = route_generator.generate_candidate_routes(
        from_location=request.from_location,
        to_location=request.to_location,
        date=request.date,
        time=request.time,
        preference=request.preference,
    )
    candidates = feedback_service.enrich_candidates_with_feedback(
        candidates=result.get("candidates", []),
        origin=request.from_location,
        destination=request.to_location,
    )
    ranked_routes, scoring_mode = route_scorer.score_routes(
        candidate_routes=candidates,
        preference=request.preference,
        departure_time=request.time,
    )
    return RouteRecommendResponse(
        from_location=request.from_location,
        to_location=request.to_location,
        date=request.date,
        time=request.time,
        preference=request.preference,
        scoring_mode=scoring_mode,
        origin=result.get("origin"),
        destination=result.get("destination"),
        origin_access=result.get("origin_access"),
        destination_access=result.get("destination_access"),
        routes=ranked_routes,
        level=result.get("level", "LEVEL 1: VALIDATED ROUTE"),
        source=result.get("source", "VALIDATED_ROUTE"),
        calculation_explanation=result.get("calculation_explanation"),
        warnings=result.get("warnings", []),
    )


# ==============================================================================
# Tamil Signboard OCR, Multilingual Translation, & Destination Matching
# ==============================================================================

@router.get(
    "/languages",
    summary="List Supported Translation Languages",
    description="Returns list of Indian languages supported for Tamil signboard translation."
)
async def get_languages():
    """Return supported translation target languages."""
    return {
        "total": len(translation_service.get_supported_languages()),
        "languages": translation_service.get_supported_languages()
    }


@router.post(
    "/ocr/signboard",
    response_model=SignboardOcrResponse,
    summary="Tamil Signboard OCR",
    description="Accepts an uploaded bus destination board photo, validates format/size, and extracts Tamil text."
)
async def post_signboard_ocr(file: UploadFile = File(...)) -> SignboardOcrResponse:
    """Validate image and perform Tamil OCR on destination board photo."""
    content = await file.read()
    mime = file.content_type or "image/jpeg"
    res = signboard_ocr_service.extract_tamil_text(image_bytes=content, mime_type=mime)
    return SignboardOcrResponse(**res)


@router.post(
    "/translate/signboard",
    response_model=SignboardTranslateResponse,
    summary="Translate Tamil Signboard Text",
    description="Translates recognized/corrected Tamil signboard text into English, Malayalam, Telugu, Kannada, or Hindi."
)
async def post_translate_signboard(request: SignboardTranslateRequest) -> SignboardTranslateResponse:
    """Translate signboard text preserving route numbers and numerals."""
    res = translation_service.translate_signboard(
        tamil_text=request.tamil_text,
        target_lang=request.target_language,
        route_numbers=request.route_numbers
    )
    return SignboardTranslateResponse(**res)


@router.post(
    "/signboard/match",
    response_model=SignboardMatchResponse,
    summary="Match Signboard to Census Locations & Planned Route",
    description="Correlates recognized/translated destination with 610 Census locations and traveler's planned journey."
)
async def post_signboard_match(request: SignboardMatchRequest) -> SignboardMatchResponse:
    """Compare signboard destination with real transit network and planned trip."""
    res = destination_matcher.match_signboard_to_network(
        tamil_text=request.tamil_text,
        translated_destination=request.translated_destination,
        planned_destination=request.planned_destination,
        planned_route_path=request.planned_route_path
    )
    return SignboardMatchResponse(**res)


@router.get(
    "/signboard/samples",
    response_model=SampleSignboardsResponse,
    summary="Curated Tamil Bus Signboard Test Cases",
    description="Provides pre-curated test cases of real Tamil bus boards for instant evaluation and demo."
)
async def get_signboard_samples() -> SampleSignboardsResponse:
    """Return curated test signboard samples."""
    samples = [
        SampleSignboardItem(
            sample_id="SAMPLE-01",
            title="Madurai City Bus (Periyar Bus Stand)",
            tamil_text="77B மதுரை (பெரியார் பேருந்து நிலையம்)",
            destination_en="Madurai (Periyar Bus Stand)",
            route_number="77B",
            description="High-frequency town service connecting western suburbs to central Madurai Periyar terminal."
        ),
        SampleSignboardItem(
            sample_id="SAMPLE-02",
            title="Usilampatti via Vadipatti Feeder",
            tamil_text="உசிலம்பட்டி (வழியாக: வாடிப்பட்டி)",
            destination_en="Usilampatti (Via: Vadipatti)",
            route_number="Local",
            description="Semi-urban connector linking Vadipatti agricultural hub with Usilampatti market town."
        ),
        SampleSignboardItem(
            sample_id="SAMPLE-03",
            title="Thirumangalam Express",
            tamil_text="திருமங்கலம் விரைவுப் பேருந்து",
            destination_en="Thirumangalam Express",
            route_number="TNSTC-EXP",
            description="Inter-town arterial express linking southern Madurai industrial belt."
        ),
        SampleSignboardItem(
            sample_id="SAMPLE-04",
            title="Melur Regional Corridor",
            tamil_text="4A மேலூர்",
            destination_en="Melur",
            route_number="4A",
            description="Frequent service along NH-38 connecting Madurai Mattuthavani to Melur taluk."
        ),
        SampleSignboardItem(
            sample_id="SAMPLE-05",
            title="Theni Inter-District Service",
            tamil_text="தேனி அரசு விரைவுப் பேருந்து",
            destination_en="Theni (TNSTC Express)",
            route_number="TNSTC",
            description="Inter-district link between Madurai and Theni agricultural valley."
        )
    ]
    return SampleSignboardsResponse(samples=samples)


# ==============================================================================
# Crowdsourced Trip Feedback & Self-Learning Reliability Calibration
# ==============================================================================

@router.post(
    "/feedback/trip",
    response_model=TripFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Actual Trip Feedback",
    description=(
        "Records a commuter's actual fare, waiting time, travel duration, and punctuality status. "
        "Upgrades corridor metrics to Community-Verified and triggers self-learning Ridge recalibration "
        "of the ReliabilityEngine once sufficient real reports accumulate."
    ),
)
async def post_trip_feedback(request: TripFeedbackRequest) -> TripFeedbackResponse:
    """Persist real trip feedback and recalibrate corridor reliability."""
    res = feedback_service.submit_report(request.model_dump())
    return TripFeedbackResponse(**res)


@router.get(
    "/feedback/stats",
    response_model=FeedbackStatsResponse,
    summary="Get Crowdsourced Feedback & Model Calibration Stats",
    description="Returns global report counts, optional corridor-level empirical metrics, and ML calibration state.",
)
async def get_feedback_stats(
    from_location: str = Query(None, alias="from", description="Optional origin location filter"),
    to_location: str = Query(None, alias="to", description="Optional destination location filter"),
    recent_limit: int = Query(10, ge=1, le=50, description="Number of recent reports to return"),
) -> FeedbackStatsResponse:
    """Return aggregated crowdsourced feedback stats and reliability model state."""
    res = feedback_service.get_summary_stats(
        origin=from_location,
        destination=to_location,
        recent_limit=recent_limit,
    )
    return FeedbackStatsResponse(**res)


@router.post(
    "/feedback/recalibrate",
    response_model=ReliabilityModelStatus,
    summary="Recalibrate Reliability Model",
    description="Explicitly refits ReliabilityEngine delay-variance weights from all logged rider reports.",
)
async def post_recalibrate_model() -> ReliabilityModelStatus:
    """Run Ridge-with-prior recalibration on logged trip observations."""
    model_status = feedback_service.recalibrate_reliability_model()
    return ReliabilityModelStatus(**model_status)


# ==============================================================================
# Grounded Multilingual Transit Assistant Chatbot
# ==============================================================================

@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat with ROUTEZA Transit Assistant",
    description=(
        "Grounded multilingual transit chatbot powered by Gemini with live access to ROUTEZA's "
        "transit graph, reliability engine, community feedback reports, and Tamil transit glossary. "
        "Falls back cleanly to deterministic replies when offline."
    ),
)
async def post_chat(request: ChatRequest) -> ChatResponse:
    """Process a natural-language transit question with live data grounding."""
    res = chatbot_service.chat(
        message=request.message,
        history=[m.model_dump() for m in request.history],
        context=request.context,
        language=request.language,
    )
    return ChatResponse(**res)

