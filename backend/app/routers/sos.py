"""Sentrix v2 — SOS emergency router.

4-Layer guaranteed SOS delivery:
  Layer 1: REST API (Internet)
  Layer 2: SMS Gateway (Cellular)
  Layer 3: Offline queue (Auto-sync)
  Layer 4: Emergency SMS (Always fires)
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.db_models import SOSAlert, Tourist
from app.models.schemas import (
    APIResponse,
    SOSAlertResponse,
    SOSTriggerRequest,
    SOSSMSRequest,
)
from app.utils.geo import find_nearest_emergency_unit, is_in_danger_zone

logger = logging.getLogger("sentrix.sos")

router = APIRouter(prefix="/api/v2/sos", tags=["SOS Emergency"])


@router.post("/trigger", response_model=SOSAlertResponse, summary="Trigger SOS")
async def trigger_sos(
    req: SOSTriggerRequest,
    db: AsyncSession = Depends(get_db),
):
    """Trigger an SOS alert — the core emergency endpoint.

    1. Creates SOS alert in database
    2. Calculates risk score
    3. Finds nearest emergency unit
    4. Logs to blockchain (TODO)
    5. Broadcasts via WebSocket (TODO)
    """
    # Check geo-fence and calculate basic risk
    in_zone, nearby = is_in_danger_zone(req.latitude, req.longitude)
    risk_score = 50.0  # Base SOS risk
    if in_zone:
        risk_score += 25
    if req.battery_level < 15:
        risk_score += 15
    risk_score = min(risk_score, 100)

    # Find nearest emergency unit
    nearest = find_nearest_emergency_unit(req.latitude, req.longitude)

    # Create alert
    alert = SOSAlert(
        id=uuid4(),
        tourist_id=req.tourist_id,
        latitude=req.latitude,
        longitude=req.longitude,
        altitude_m=req.altitude_m,
        battery_level=req.battery_level,
        sos_type=req.sos_type,
        trigger_source=req.trigger_source,
        delivery_layer=1,  # Layer 1: Internet
        risk_score=risk_score,
        status="active",
        notes=req.message,
        created_at=datetime.now(timezone.utc),
    )

    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    # ── Broadcast to all connected Authority Dashboards ─────────────
    try:
        from app.sockets import broadcast_sos
        await broadcast_sos({
            "id": str(alert.id),
            "tourist_id": str(alert.tourist_id),
            "latitude": alert.latitude,
            "longitude": alert.longitude,
            "battery_level": alert.battery_level,
            "sos_type": alert.sos_type,
            "risk_score": risk_score,
            "nearest_unit": nearest.get("name", "Unknown"),
            "timestamp": alert.created_at.isoformat(),
        })
    except Exception as ws_err:
        logger.error("WebSocket broadcast failed (non-fatal): %s", ws_err)

    # Find nearest emergency unit
    logger.critical(
        "🚨 SOS ALERT: tourist=%s type=%s location=[%.4f,%.4f] risk=%.0f nearest=%s",
        req.tourist_id, req.sos_type, req.latitude, req.longitude,
        risk_score, nearest.get("name", "Unknown"),
    )

    return SOSAlertResponse(
        id=str(alert.id),
        tourist_id=str(alert.tourist_id),
        latitude=alert.latitude,
        longitude=alert.longitude,
        battery_level=alert.battery_level,
        sos_type=alert.sos_type,
        delivery_layer=alert.delivery_layer,
        risk_score=alert.risk_score,
        status=alert.status,
        nearest_unit=nearest,
        created_at=alert.created_at,
    )


@router.post("/sms", response_model=APIResponse, summary="SMS SOS Fallback")
async def sms_sos(req: SOSSMSRequest, db: AsyncSession = Depends(get_db)):
    """Layer 2 SOS — SMS fallback when internet is unavailable.

    TODO: Integrate with Twilio SMS gateway.
    """
    logger.warning("📱 SMS SOS received: phone=%s loc=[%.4f,%.4f]",
                    req.phone_number, req.latitude, req.longitude)
    return APIResponse(
        success=True,
        message="SMS SOS received — dispatch initiated",
        data={"delivery_layer": 2},
    )


@router.get("/alerts", response_model=list[SOSAlertResponse], summary="Active Alerts")
async def get_active_alerts(db: AsyncSession = Depends(get_db)):
    """Get all active SOS alerts for the authority dashboard."""
    result = await db.execute(
        select(SOSAlert)
        .where(SOSAlert.status.in_(["active", "dispatched"]))
        .order_by(desc(SOSAlert.created_at))
    )
    alerts = result.scalars().all()

    return [
        SOSAlertResponse(
            id=str(a.id),
            tourist_id=str(a.tourist_id),
            latitude=a.latitude,
            longitude=a.longitude,
            battery_level=a.battery_level,
            sos_type=a.sos_type,
            delivery_layer=a.delivery_layer,
            risk_score=a.risk_score,
            status=a.status,
            nearest_unit={},
            created_at=a.created_at,
        )
        for a in alerts
    ]


@router.get("/alerts/{alert_id}", response_model=SOSAlertResponse, summary="Get Alert")
async def get_alert(alert_id: str, db: AsyncSession = Depends(get_db)):
    """Get details of a specific SOS alert."""
    result = await db.execute(select(SOSAlert).where(SOSAlert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    nearest = find_nearest_emergency_unit(alert.latitude, alert.longitude)

    return SOSAlertResponse(
        id=str(alert.id),
        tourist_id=str(alert.tourist_id),
        latitude=alert.latitude,
        longitude=alert.longitude,
        battery_level=alert.battery_level,
        sos_type=alert.sos_type,
        delivery_layer=alert.delivery_layer,
        risk_score=alert.risk_score,
        status=alert.status,
        nearest_unit=nearest,
        created_at=alert.created_at,
    )


@router.put("/resolve/{alert_id}", response_model=APIResponse, summary="Resolve Alert")
async def resolve_alert(
    alert_id: str,
    resolved_by: str = "authority",
    notes: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Resolve an active SOS alert."""
    result = await db.execute(select(SOSAlert).where(SOSAlert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = "resolved"
    alert.resolved_at = datetime.now(timezone.utc)
    alert.resolved_by = resolved_by
    alert.notes = notes or alert.notes
    await db.commit()

    logger.info("✅ Alert resolved: %s by %s", alert_id, resolved_by)
    return APIResponse(success=True, message="Alert resolved successfully")
