"""Sentrix v2 — Emergency unit dispatch router."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.db_models import Dispatch, SOSAlert, EmergencyUnit
from app.models.schemas import APIResponse, DispatchRequest, DispatchResponse
from app.utils.geo import (
    EMERGENCY_UNITS,
    find_nearest_emergency_unit,
    find_emergency_units_in_range,
    haversine_km,
)

logger = logging.getLogger("sentrix.dispatch")

router = APIRouter(prefix="/api/v2/dispatch", tags=["Unit Dispatch"])


@router.post("/send", response_model=DispatchResponse, summary="Dispatch Unit")
async def dispatch_unit(req: DispatchRequest, db: AsyncSession = Depends(get_db)):
    """Dispatch the nearest (or specified) emergency unit to an SOS alert."""
    # Get the alert
    result = await db.execute(select(SOSAlert).where(SOSAlert.id == str(req.alert_id)))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    # Find unit — auto-select nearest if unit_id not provided
    if req.unit_id:
        unit_data = next((u for u in EMERGENCY_UNITS if u["id"] == req.unit_id), None)
        if not unit_data:
            raise HTTPException(status_code=404, detail="Emergency unit not found")
        distance = haversine_km(
            alert.latitude, alert.longitude,
            unit_data["latitude"], unit_data["longitude"],
        )
    else:
        unit_data = find_nearest_emergency_unit(alert.latitude, alert.longitude)
        distance = unit_data.get("distance_km", 0)

    # Create dispatch record
    dispatch = Dispatch(
        id=uuid4(),
        alert_id=alert.id,
        unit_id=unit_data["id"],
        status="dispatched",
        dispatched_at=datetime.now(timezone.utc),
    )
    db.add(dispatch)

    # Update alert status
    alert.status = "dispatched"
    await db.commit()
    await db.refresh(dispatch)

    logger.info("🚔 Dispatched %s (%s) to alert %s — %.1f km away",
                unit_data["name"], unit_data["type"], alert.id, distance)

    return DispatchResponse(
        id=str(dispatch.id),
        alert_id=str(dispatch.alert_id),
        unit_id=unit_data["id"],
        unit_name=unit_data["name"],
        unit_type=unit_data["type"],
        status="dispatched",
        dispatched_at=dispatch.dispatched_at,
        estimated_distance_km=round(distance, 2),
    )


@router.get("/units", summary="All Emergency Units")
async def list_units():
    """Return all configured emergency units."""
    return EMERGENCY_UNITS


@router.get("/units/nearest", summary="Nearest Unit")
async def nearest_unit(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    range_km: float = Query(default=50, ge=1),
):
    """Find the nearest emergency unit to given coordinates."""
    nearest = find_nearest_emergency_unit(latitude, longitude)
    in_range = find_emergency_units_in_range(latitude, longitude, range_km)

    return {
        "nearest": nearest,
        "units_in_range": in_range,
        "total_in_range": len(in_range),
    }


@router.put("/status/{dispatch_id}", response_model=APIResponse, summary="Update Dispatch Status")
async def update_dispatch_status(
    dispatch_id: str,
    new_status: str = Query(..., pattern="^(en_route|on_scene|resolved|cancelled)$"),
    db: AsyncSession = Depends(get_db),
):
    """Update the status of a dispatch."""
    result = await db.execute(select(Dispatch).where(Dispatch.id == dispatch_id))
    dispatch = result.scalar_one_or_none()
    if not dispatch:
        raise HTTPException(status_code=404, detail="Dispatch not found")

    dispatch.status = new_status
    if new_status == "on_scene":
        dispatch.arrived_at = datetime.now(timezone.utc)
    elif new_status == "resolved":
        dispatch.resolved_at = datetime.now(timezone.utc)

    await db.commit()

    logger.info("Dispatch %s → %s", dispatch_id, new_status)
    return APIResponse(success=True, message=f"Dispatch status updated to {new_status}")
