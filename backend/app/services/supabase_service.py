import logging
from typing import Optional, Dict, Any, List
from supabase import create_client, Client
from app.config import settings

logger = logging.getLogger("madurai_transit.supabase")

class SupabaseService:
    """Service wrapper for interacting with Supabase PostgreSQL and Auth."""

    def __init__(self):
        self._client: Optional[Client] = None
        self._initialized: bool = False

    @property
    def is_configured(self) -> bool:
        """Check if required Supabase URL and Key are present."""
        url = settings.SUPABASE_URL.strip()
        key = (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_KEY).strip()
        return bool(url and key and not url.startswith("your-") and not key.startswith("your-"))

    def get_client(self) -> Optional[Client]:
        """Lazy-initialize and return the Supabase client."""
        if not self.is_configured:
            return None

        if not self._initialized:
            try:
                url = settings.SUPABASE_URL.strip()
                if url and not url.startswith("http://") and not url.startswith("https://"):
                    if ".supabase.co" in url:
                        url = f"https://{url}"
                    else:
                        url = f"https://{url}.supabase.co"
                # Prefer service role key on backend if provided to bypass RLS for server-side maintenance
                key = (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_KEY).strip()
                self._client = create_client(url, key)
                self._initialized = True
                logger.info("Successfully connected Supabase Python client.")
            except Exception as exc:
                logger.error(f"Failed to initialize Supabase client: {exc}")
                self._client = None
                self._initialized = True

        return self._client

    def get_status(self) -> Dict[str, Any]:
        """Return connectivity and configuration health for Supabase."""
        if not self.is_configured:
            return {
                "configured": False,
                "connected": False,
                "message": "Supabase credentials are not set in backend/.env",
                "url": None
            }

        client = self.get_client()
        if not client:
            return {
                "configured": True,
                "connected": False,
                "message": "Supabase client failed to initialize",
                "url": settings.SUPABASE_URL
            }

        try:
            # Quick probe check
            client.table("profiles").select("id").limit(1).execute()
            return {
                "configured": True,
                "connected": True,
                "message": "Connected to Supabase PostgreSQL successfully",
                "url": settings.SUPABASE_URL
            }
        except Exception as exc:
            return {
                "configured": True,
                "connected": False,
                "message": f"Connection check failed: {str(exc)}",
                "url": settings.SUPABASE_URL
            }

    def log_search_history(
        self,
        from_location: str,
        to_location: str,
        preference: str = "Fastest",
        user_id: Optional[str] = None
    ) -> bool:
        """Log a user route query to route_history table."""
        client = self.get_client()
        if not client:
            return False

        try:
            payload = {
                "from_location": from_location,
                "to_location": to_location,
                "preference": preference,
            }
            if user_id and str(user_id).strip() and str(user_id).strip() != "undefined":
                payload["user_id"] = str(user_id).strip()

            client.table("route_history").insert(payload).execute()
            return True
        except Exception as exc:
            logger.warning(f"Could not log route history to Supabase: {exc}")
            return False

    def get_saved_journeys(self, user_id: str) -> List[Dict[str, Any]]:
        """Fetch all saved journeys for a specific user ID."""
        client = self.get_client()
        if not client or not user_id:
            return []

        try:
            res = (
                client.table("saved_journeys")
                .select("*")
                .eq("user_id", user_id)
                .order("saved_at", desc=True)
                .execute()
            )
            return res.data or []
        except Exception as exc:
            logger.warning(f"Failed to query saved journeys for {user_id}: {exc}")
            return []

    def save_journey(
        self,
        user_id: str,
        from_location: str,
        to_location: str,
        preference: str = "Fastest",
        title: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Insert a new saved journey record."""
        client = self.get_client()
        if not client or not user_id:
            return None

        try:
            payload = {
                "user_id": user_id,
                "from_location": from_location,
                "to_location": to_location,
                "preference": preference,
                "title": title or f"{from_location} → {to_location}"
            }
            res = client.table("saved_journeys").insert(payload).execute()
            return res.data[0] if res.data else None
        except Exception as exc:
            logger.warning(f"Failed to save journey to Supabase: {exc}")
            return None

    def delete_saved_journey(self, journey_id: str, user_id: str) -> bool:
        """Delete a saved journey by ID for a specific user."""
        client = self.get_client()
        if not client or not user_id:
            return False

        try:
            client.table("saved_journeys").delete().eq("id", journey_id).eq("user_id", user_id).execute()
            return True
        except Exception as exc:
            logger.warning(f"Failed to delete journey {journey_id}: {exc}")
            return False

# Global singleton service
supabase_service = SupabaseService()
