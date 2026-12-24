from contextlib import asynccontextmanager
import logging
from pathlib import Path
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.database import SessionLocal, init_db
from app.database.seed import seed_sample_garments
from app.routes.router import api_router
from app.utils.paths import PROJECT_ROOT

configure_logging(settings.log_level)
logger = logging.getLogger("veyra.app")

FRONTEND_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"


def _seed_startup_data() -> None:
    """Idempotently seed sample garments on startup (safe across ephemeral disk wipes)."""
    db = SessionLocal()
    try:
        summary = seed_sample_garments(db)
        logger.info(
            "Startup seed verified (%s total, %s created, %s updated)",
            summary["total"],
            summary["created"],
            summary["updated"],
        )
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info(
        "Starting %s v%s (%s)",
        settings.app_name,
        settings.app_version,
        settings.environment,
    )
    init_db()
    _seed_startup_data()
    yield
    logger.info("Shutting down %s", settings.app_name)


def _mount_spa(app: FastAPI, dist_dir: Path) -> None:
    """Serve the built React SPA and support browser refresh on client routes."""
    if not dist_dir.is_dir():
        return

    index_html = dist_dir / "index.html"
    if not index_html.is_file():
        return

    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="spa-assets")

    resolved_dist = dist_dir.resolve()
    api_prefix = f"/{settings.api_prefix.strip('/')}"

    @app.middleware("http")
    async def spa_fallback_middleware(request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if (
            request.method in ("GET", "HEAD")
            and response.status_code == 404
            and path != api_prefix
            and not path.startswith(f"{api_prefix}/")
        ):
            rel = path.lstrip("/")
            if rel:
                candidate = (resolved_dist / rel).resolve()
                if candidate.is_relative_to(resolved_dist) and candidate.is_file():
                    return FileResponse(candidate)
            return FileResponse(index_html)
        return response


def create_app(frontend_dist_dir: Path | None = None) -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Backend API foundation for VEYRA — Fashion Without Barriers "
            "(HackTheFashion Global'26)."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s -> %s (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)
    _mount_spa(app, frontend_dist_dir or FRONTEND_DIST_DIR)
    return app


app = create_app()
