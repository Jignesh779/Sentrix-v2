"""Sentrix v2 — Health check router."""

from __future__ import annotations

import time
import logging

from fastapi import APIRouter, Request

from app.models.schemas import HealthResponse, APIResponse

logger = logging.getLogger("sentrix.health")

router = APIRouter(prefix="/api/v2", tags=["Health"])


@router.get("/", response_model=APIResponse, summary="Welcome")
async def root():
    """Root endpoint — returns welcome message."""
    return APIResponse(
        success=True,
        message="🛡️ Welcome to Sentrix v2 — AI-Powered Tourist Safety Platform",
        data={"version": "2.0.0", "docs": "/docs"},
    )


@router.get("/health", response_model=HealthResponse, summary="Health Check")
async def health_check(request: Request):
    """System health check — returns uptime, database status, and version."""
    uptime_seconds = time.time() - start_time
    uptime = f"{uptime_seconds:.2f}s"

    # Check database connectivity
    db_status = "connected"
    try:
        from app.db.database import engine
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = f"error: {exc}"
        logger.warning("Health check DB error: %s", exc)

    # Check Redis connectivity
    redis_status = "not_configured"

    return HealthResponse(
        status="healthy",
        version="2.0.0",
        uptime=uptime,
        database=db_status,
        redis=redis_status,
    )
