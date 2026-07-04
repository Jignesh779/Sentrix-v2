"""Sentrix v2 — FastAPI Application Entry Point.

This is the main entry point for the Sentrix v2 backend.
It configures the FastAPI app, mounts routers, sets up CORS,
Socket.IO, and database initialization.
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.database import init_db

# ── Logging ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-20s │ %(levelname)-8s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("sentrix.main")

# ── App start time (for uptime tracking) ────────────────────────────────
_start_time: float = time.time()


def get_uptime() -> float:
    """Return seconds since the application started."""
    return round(time.time() - _start_time, 2)


# ── Lifespan ────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — runs on startup and shutdown."""
    settings = get_settings()
    logger.info("=" * 60)
    logger.info("🛡️  SENTRIX v2 — Starting Up")
    logger.info("=" * 60)
    logger.info("  App:     %s", settings.APP_NAME)
    logger.info("  Env:     %s", settings.APP_ENV)
    logger.info("  Debug:   %s", settings.DEBUG)
    logger.info("  API:     %s", settings.API_VERSION)
    logger.info("=" * 60)

    # Initialize database tables
    await init_db()
    logger.info("✅ Database initialized")

    # Store start time in app state
    app.state.start_time = _start_time
    app.state.settings = settings

    logger.info("🚀 Sentrix v2 is READY!")
    logger.info("=" * 60)

    yield  # ── App runs here ──

    # Shutdown
    logger.info("🛑 Sentrix v2 shutting down...")


# ── Create FastAPI App ──────────────────────────────────────────────────
def create_app() -> FastAPI:
    """Factory function to create and configure the FastAPI application."""
    settings = get_settings()

    # Disable Swagger UI in production for security
    docs_url = None if settings.is_production else "/docs"
    redoc_url = None if settings.is_production else "/redoc"

    app = FastAPI(
        title="🛡️ Sentrix v2 API",
        description=(
            "AI-Powered Tourist Safety Monitoring & Incident Response System.\n\n"
            "Built for **SIH 2025 · Problem Statement SIH25002** — "
            "Ministry of Development of North Eastern Region (MoDoNER).\n\n"
            "Features:\n"
            "- 🆔 Blockchain-based Digital Tourist ID\n"
            "- 📍 Real-time GPS Tracking + Geo-Fencing\n"
            "- 🤖 AI/ML Risk Scoring + Anomaly Detection\n"
            "- 🚨 4-Layer SOS Emergency System\n"
            "- 🖥️ Authority Command Center\n"
            "- ⛓️ Tamper-proof Blockchain Audit Trail\n"
            "- 🌐 11 Indian Language Support\n"
            "- 🔒 DPDP-compliant Privacy Controls"
        ),
        version="2.0.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        lifespan=lifespan,
    )

    # ── CORS (restricted) ──────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # ── Security Headers Middleware ────────────────────────────────────
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.requests import Request
    from starlette.responses import Response

    class SecurityHeadersMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            response: Response = await call_next(request)
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-XSS-Protection"] = "1; mode=block"
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            response.headers["Permissions-Policy"] = "geolocation=(self), camera=(), microphone=()"
            return response

    app.add_middleware(SecurityHeadersMiddleware)

    # ── Mount Routers ───────────────────────────────────────────────────
    _mount_routers(app)

    # ── Mount Socket.IO ─────────────────────────────────────────────────
    from app.sockets import sio_app
    app.mount("/ws", sio_app)
    logger.info("🔌 Socket.IO mounted at /ws")

    return app


def _mount_routers(app: FastAPI) -> None:
    """Import and mount all API routers.

    Uses a lazy-import approach so router import errors don't
    prevent the app from starting — they're logged instead.
    """
    router_modules = [
        ("app.routers.health", "Health"),
        ("app.routers.auth", "Authentication"),
        ("app.routers.tourists", "Tourists"),
        ("app.routers.tracking", "GPS Tracking"),
        ("app.routers.sos", "SOS Emergency"),
        ("app.routers.risk", "Risk Assessment"),
        ("app.routers.anomaly", "Anomaly Detection"),
        ("app.routers.blockchain", "Blockchain"),
        ("app.routers.dispatch", "Unit Dispatch"),
        ("app.routers.efir", "E-FIR"),
        ("app.routers.privacy", "DPDP Privacy"),
    ]

    mounted = 0
    for module_path, name in router_modules:
        try:
            import importlib
            mod = importlib.import_module(module_path)
            app.include_router(mod.router)
            mounted += 1
            logger.info("  ✅ Mounted router: %s", name)
        except Exception as exc:
            logger.warning(
                "  ⚠️  Skipped router %s: %s", name, exc
            )

    logger.info("📡 Mounted %d/%d routers", mounted, len(router_modules))


# ── App instance ────────────────────────────────────────────────────────
app = create_app()


# ── Run directly ────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
    )
