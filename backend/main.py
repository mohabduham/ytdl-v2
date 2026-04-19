"""
YTDL API Server

A FastAPI application for managing video downloads using yt-dlp.
Provides REST endpoints for fetching video info and queuing downloads.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os
import logging

from routers import video, download, search, playlist
from core.config import settings
from core.cleanup import start_cleanup_scheduler

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Lifespan
# ─────────────────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage app lifecycle:
    - Startup: Create download directory, start cleanup scheduler
    - Shutdown: Stop scheduler gracefully
    """
    os.makedirs(settings.DOWNLOAD_DIR, exist_ok=True)
    logger.info(f"Created download directory: {settings.DOWNLOAD_DIR}")

    scheduler = start_cleanup_scheduler()
    logger.info("Started cleanup scheduler")

    yield

    scheduler.shutdown(wait=False)
    logger.info("Shutdown cleanup scheduler")


# ─────────────────────────────────────────────────────────────────────────────
# FastAPI Application
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="YTDL API",
    description="YouTube video downloader API powered by yt-dlp",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for all origins (adjust if needed for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(video.router, prefix="/api/video", tags=["video"])
app.include_router(download.router, prefix="/api/download", tags=["download"])
app.include_router(search.router, prefix="/api/search", tags=["search"])
app.include_router(playlist.router, prefix="/api/playlists", tags=["playlists"])

# ─────────────────────────────────────────────────────────────────────────────
# Frontend Serving
# ─────────────────────────────────────────────────────────────────────────────

# Try multiple paths for frontend (handles both local dev and Docker)
_candidates = [
    "/app/frontend",                                          # Docker volume mount
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend"),
]
frontend_dir = next((p for p in _candidates if os.path.isdir(p)), None)

if frontend_dir:
    frontend_dir = os.path.realpath(frontend_dir)
    logger.info(f"Serving frontend from: {frontend_dir}")

    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_frontend():
        """Serve the frontend HTML."""
        return FileResponse(os.path.join(frontend_dir, "index.html"))

else:
    logger.warning("Frontend directory not found. API-only mode.")

    @app.get("/", include_in_schema=False)
    async def no_frontend():
        """Fallback when frontend is not available."""
        return {
            "status": "API running",
            "docs": "/docs",
            "warning": "Frontend not found. Check deployment configuration."
        }


# ─────────────────────────────────────────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/health", include_in_schema=False)
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok"}
