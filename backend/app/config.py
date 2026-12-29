import json
import os
from pathlib import Path
from typing import List

# Base backend directory
BACKEND_DIR = Path(__file__).resolve().parent.parent

# Data directory
DEFAULT_DATA_DIR = BACKEND_DIR / "data"

# Pure-python .env loader
def load_env_file(env_path: Path) -> None:
    if env_path.is_file():
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, val = line.split("=", 1)
                        key = key.strip()
                        val = val.strip().strip('"').strip("'")
                        if key and key not in os.environ:
                            os.environ[key] = val
        except Exception:
            pass

# Load .env from backend and project root if present
load_env_file(BACKEND_DIR / ".env")
load_env_file(BACKEND_DIR.parent / ".env")


def _parse_cors_origins() -> List[str]:
    default_origins = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]
    raw = os.getenv("CORS_ORIGINS", "").strip()
    if not raw:
        return default_origins
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            extra = [str(o).strip().rstrip("/") for o in parsed if str(o).strip()]
            return list(dict.fromkeys(default_origins + extra))
    except Exception:
        pass
    extra = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return list(dict.fromkeys(default_origins + extra))


class Settings:
    """Application settings and configuration parameters."""
    
    APP_NAME: str = os.getenv("APP_NAME", "Madurai Transit Route Recommendation API")
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = (
        "Multi-criteria public transit route recommendation system for Madurai district, "
        "Tamil Nadu. Evaluates routes across travel time, transfers, fare, waiting time, "
        "and walking accessibility using graph-based path analysis and preference-based scoring."
    )
    
    API_HOST: str = os.getenv("API_HOST", "127.0.0.1")
    API_PORT: int = int(os.getenv("API_PORT", 8000))
    
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", DEFAULT_DATA_DIR))
    
    CORS_ORIGINS: List[str] = _parse_cors_origins()
    
    # Graph routing configuration
    MAX_HOPS: int = 8
    MAX_CANDIDATE_ROUTES: int = 10

    # AI Route Engine & Estimation Configuration
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Configurable travel metrics
    ROAD_DISTANCE_FACTOR: float = float(os.getenv("ROAD_DISTANCE_FACTOR", "1.25"))
    AVERAGE_BUS_SPEED_KMPH: float = float(os.getenv("AVERAGE_BUS_SPEED_KMPH", "30.0"))
    TRANSFER_DWELL_MINUTES: float = float(os.getenv("TRANSFER_DWELL_MINUTES", "5.0"))

    # Supabase Cloud Database & Auth Configuration
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # Caching
    CACHE_DIR: Path = BACKEND_DIR / ".cache"

settings = Settings()
