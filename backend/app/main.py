from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.services.data_loader import data_loader
from app.api.routes import router
from app.api.supabase_routes import router as supabase_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("madurai_transit")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager to preload datasets on startup."""
    logger.info("Initializing Madurai Transit datasets and transit graph...")
    try:
        data_loader.load()
        logger.info(
            f"Successfully loaded transit network: "
            f"{len(data_loader.locations)} nodes, "
            f"{len(data_loader.graph.edges)} edges, "
            f"{len(data_loader.routes_df)} transit route records."
        )
    except FileNotFoundError as fnf_err:
        logger.error(f"Startup error: {fnf_err}")
        raise fnf_err
    except Exception as exc:
        logger.error(f"Unexpected error loading transit data: {exc}")
        raise exc
    yield
    logger.info("Shutting down Madurai Transit API.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=settings.APP_DESCRIPTION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS configuration for development frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(router)
app.include_router(supabase_router)
