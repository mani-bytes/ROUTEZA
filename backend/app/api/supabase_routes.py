from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from app.services.supabase_service import supabase_service

router = APIRouter(prefix="/supabase", tags=["Supabase"])

class RouteHistoryPayload(BaseModel):
    from_location: str = Field(..., description="Origin location")
    to_location: str = Field(..., description="Destination location")
    preference: str = Field(default="Fastest", description="Routing preference")
    user_id: Optional[str] = Field(default=None, description="Optional Supabase user UUID")

class SavedJourneyPayload(BaseModel):
    user_id: str = Field(..., description="Supabase user UUID")
    from_location: str = Field(..., description="Origin location")
    to_location: str = Field(..., description="Destination location")
    preference: str = Field(default="Fastest", description="Routing preference")
    title: Optional[str] = Field(default=None, description="User friendly label")

@router.get("/status")
def get_supabase_status():
    """Check Supabase database connectivity and configuration state."""
    return supabase_service.get_status()

@router.post("/history")
def log_history(payload: RouteHistoryPayload):
    """Log an origin-destination transit query to Supabase route_history."""
    success = supabase_service.log_search_history(
        from_location=payload.from_location,
        to_location=payload.to_location,
        preference=payload.preference,
        user_id=payload.user_id,
    )
    return {"success": success, "logged": success}

@router.get("/saved-journeys")
def get_saved_journeys(user_id: str = Query(..., description="Supabase user UUID")):
    """Retrieve saved journeys for a user from Supabase."""
    journeys = supabase_service.get_saved_journeys(user_id=user_id)
    return {"user_id": user_id, "journeys": journeys}

@router.post("/saved-journeys")
def create_saved_journey(payload: SavedJourneyPayload):
    """Save a transit journey for a user to Supabase."""
    journey = supabase_service.save_journey(
        user_id=payload.user_id,
        from_location=payload.from_location,
        to_location=payload.to_location,
        preference=payload.preference,
        title=payload.title,
    )
    if not journey:
        raise HTTPException(
            status_code=500,
            detail="Failed to save journey. Ensure Supabase is configured and tables are created."
        )
    return journey

@router.delete("/saved-journeys/{journey_id}")
def delete_saved_journey(journey_id: str, user_id: str = Query(..., description="Supabase user UUID")):
    """Delete a saved journey from Supabase."""
    success = supabase_service.delete_saved_journey(journey_id=journey_id, user_id=user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Journey not found or could not be deleted")
    return {"success": True, "deleted_id": journey_id}
