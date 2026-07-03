"""Sentrix v2 — Router registry.

Import all routers here and expose them via ``all_routers`` so that
``main.py`` can mount them with a single loop.
"""

from __future__ import annotations

from fastapi import APIRouter

# ── Individual routers ──────────────────────────────────────────────────
# Each file defines its own ``router = APIRouter(prefix=..., tags=...)``
from app.routers.auth import router as auth_router
from app.routers.tourists import router as tourists_router
from app.routers.tracking import router as tracking_router
from app.routers.sos import router as sos_router
from app.routers.risk import router as risk_router
from app.routers.anomaly import router as anomaly_router
from app.routers.blockchain import router as blockchain_router
from app.routers.dispatch import router as dispatch_router
from app.routers.efir import router as efir_router
from app.routers.privacy import router as privacy_router
from app.routers.health import router as health_router


# Ordered list — mounted in this order by main.py
all_routers: list[APIRouter] = [
    health_router,
    auth_router,
    tourists_router,
    tracking_router,
    sos_router,
    risk_router,
    anomaly_router,
    blockchain_router,
    dispatch_router,
    efir_router,
    privacy_router,
]
