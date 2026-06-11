"""
app/main.py
-----------
FastAPI application factory.
Firebase Auth + Firestore — no MongoDB.
Startup/shutdown handled via lifespan context manager.
"""
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.firebase import init_firebase
from app.db.database import close_db, connect_db
from app.tasks.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup → yield → Shutdown."""
    logger.info("Starting %s v%s …", settings.APP_NAME, settings.APP_VERSION)
    # 1. Initialise Firebase Admin SDK (for Auth token verification)
    init_firebase()
    # 2. Initialise Firestore async client (for all DB operations)
    await connect_db()
    # 3. Start APScheduler (background tasks)
    start_scheduler()
    yield
    stop_scheduler()
    await close_db()
    logger.info("%s shut down.", settings.APP_NAME)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "DairyBook SaaS Backend — multi-tenant dairy management API. "
            "Auth via Firebase Authentication. Database: Cloud Firestore."
        ),
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix="/api/v1")

    @app.get("/", include_in_schema=False)
    async def root():
        return {"message": settings.APP_NAME, "version": settings.APP_VERSION}

    @app.get("/api/health", tags=["Health"])
    async def health():
        return {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    return app


app = create_app()
