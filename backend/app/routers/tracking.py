"""Sentrix v2 — GPS tracking & geo-fencing router."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.db_models import LocationPing, GeoFence
from app.models.schemas import (
    APIResponse,
    LocationPingRequest,
    LocationPingResponse,
    GeoFenceResponse,
    PaginatedResponse,
)
from app.utils.geo import (
    is_in_danger_zone,
    find_nearest_danger_zone,
    estimate_altitude,
    get_danger_zones_geojson,
    DANGER_ZONES,
)

logger = logging.getLogger("sentrix.tracking")

router = APIRouter(prefix="/api/v2/tracking", tags=["GPS Tracking"])


@router.post("/ping", response_model=LocationPingResponse, summary="GPS Ping")
async def receive_ping(
    req: LocationPingRequest,
    db: AsyncSession = Depends(get_db),
):
    """Receive a GPS ping from the tourist's device.

    - Stores location in database
    - Checks if tourist is inside any danger zone
    - Calculates basic risk factors
    - Returns risk info and nearby zones
    """
    # Save ping to database
    ping = LocationPing(
        id=uuid4(),
        tourist_id=req.tourist_id,
        latitude=req.latitude,
        longitude=req.longitude,
        altitude_m=req.altitude_m,
        speed_kmh=req.speed_kmh,
        battery_level=req.battery_level,
        accuracy_m=req.accuracy_m,
        source=req.source,
        timestamp=datetime.now(timezone.utc),
    )
    db.add(ping)
    await db.commit()

    # Check geo-fencing
    in_zone, nearby_zones = is_in_danger_zone(req.latitude, req.longitude, buffer_km=5.0)

    # Estimate altitude
    alt = estimate_altitude(req.latitude, req.longitude)

    # Basic risk factors
    risk_factors = []
    risk_score = 0.0

    if in_zone:
        for z in nearby_zones:
            zone_risk = min(z["distance_km"] / z["radius_km"], 1.0)
            factor_score = (1 - zone_risk) * 30 * z.get("risk_multiplier", 1.0)
            risk_score += factor_score
            risk_factors.append({
                "factor": f"Near {z['name']}",
                "score": round(factor_score, 1),
                "detail": f"{z['distance_km']:.1f} km away ({z['type']})",
            })

    # Battery risk
    if req.battery_level < 15:
        risk_score += 15
        risk_factors.append({"factor": "Critical Battery", "score": 15, "detail": f"{req.battery_level}%"})
    elif req.battery_level < 30:
        risk_score += 8
        risk_factors.append({"factor": "Low Battery", "score": 8, "detail": f"{req.battery_level}%"})

    # Altitude risk
    if alt >= 4000:
        risk_score += 25
        risk_factors.append({"factor": "Extreme Altitude", "score": 25, "detail": f"{int(alt)}m"})
    elif alt >= 3000:
        risk_score += 12
        risk_factors.append({"factor": "High Altitude", "score": 12, "detail": f"{int(alt)}m"})

    risk_score = min(risk_score, 100)

    # Determine risk level
    if risk_score >= 75:
        risk_level = "critical"
    elif risk_score >= 50:
        risk_level = "high"
    elif risk_score >= 25:
        risk_level = "moderate"
    else:
        risk_level = "low"

    logger.info(
        "Ping from %s: [%.4f, %.4f] risk=%s (%.1f)",
        req.tourist_id, req.latitude, req.longitude, risk_level, risk_score,
    )

    # Check for anomalies using the ML engine
    from app.services.anomaly_engine import predict_anomaly
    
    # We need the previous ping to calculate time delta and altitude change
    # For simplicity, if we don't have a previous ping, we assume no anomaly.
    is_anomaly = False
    anomaly_reason = ""
    
    result = await db.execute(
        select(LocationPing)
        .where(LocationPing.tourist_id == req.tourist_id)
        .order_by(desc(LocationPing.timestamp))
        .offset(1) # Get the second to last ping (since we just inserted one)
        .limit(1)
    )
    prev_ping = result.scalar_one_or_none()
    
    if prev_ping:
        time_delta_sec = (ping.timestamp - prev_ping.timestamp).total_seconds()
        alt_change_m = ping.altitude_m - prev_ping.altitude_m
        is_anomaly, anomaly_reason = predict_anomaly(req.speed_kmh, alt_change_m, time_delta_sec)
        
        if is_anomaly:
            logger.warning(f"Anomaly detected for {req.tourist_id}: {anomaly_reason}")
            # Insert anomaly log
            anomaly_log = AnomalyLog(
                tourist_id=req.tourist_id,
                anomaly_type="irregular_movement",
                description=anomaly_reason,
                severity="high",
                detected_at=datetime.now(timezone.utc)
            )
            db.add(anomaly_log)
            await db.commit()

    return LocationPingResponse(
        risk_score=round(risk_score, 1),
        risk_level=risk_level,
        risk_factors=risk_factors,
        in_danger_zone=in_zone,
        nearby_zones=[
            {"name": z["name"], "distance_km": z["distance_km"], "type": z["type"]}
            for z in nearby_zones
        ],
        anomalies=[{"type": "irregular_movement", "reason": anomaly_reason}] if is_anomaly else [],
    )



@router.get("/location/{tourist_id}", summary="Get Live Location")
async def get_live_location(tourist_id: str, db: AsyncSession = Depends(get_db)):
    """Get the latest known location for a tourist."""
    result = await db.execute(
        select(LocationPing)
        .where(LocationPing.tourist_id == tourist_id)
        .order_by(desc(LocationPing.timestamp))
        .limit(1)
    )
    ping = result.scalar_one_or_none()
    if not ping:
        raise HTTPException(status_code=404, detail="No location data found")

    return {
        "tourist_id": str(ping.tourist_id),
        "latitude": ping.latitude,
        "longitude": ping.longitude,
        "altitude_m": ping.altitude_m,
        "speed_kmh": ping.speed_kmh,
        "battery_level": ping.battery_level,
        "source": ping.source,
        "timestamp": ping.timestamp.isoformat(),
    }


@router.get("/geofences", response_model=list[GeoFenceResponse], summary="Get All Danger Zones")
async def get_geofences():
    """Return all configured danger zones."""
    return [
        GeoFenceResponse(
            id=str(i),
            name=z["name"],
            zone_type=z["type"],
            region=z["region"],
            state=z["state"],
            center_lat=z["center"][0],
            center_lng=z["center"][1],
            radius_km=z["radius_km"],
            altitude_m=z["altitude_m"],
            risk_multiplier=z["risk_multiplier"],
            color=z["color"],
        )
        for i, z in enumerate(DANGER_ZONES)
    ]


@router.get("/geofences/geojson", summary="Get Danger Zones as GeoJSON")
async def get_geofences_geojson():
    """Return all danger zones as a GeoJSON FeatureCollection for map rendering."""
    return get_danger_zones_geojson()


@router.get("/history/{tourist_id}", response_model=PaginatedResponse, summary="Location History")
async def get_location_history(
    tourist_id: str,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated location history for a tourist."""
    offset = (page - 1) * per_page

    # Get total count
    from sqlalchemy import func
    count_result = await db.execute(
        select(func.count()).where(LocationPing.tourist_id == tourist_id)
    )
    total = count_result.scalar() or 0

    # Get page of pings
    result = await db.execute(
        select(LocationPing)
        .where(LocationPing.tourist_id == tourist_id)
        .order_by(desc(LocationPing.timestamp))
        .offset(offset)
        .limit(per_page)
    )
    pings = result.scalars().all()

    items = [
        {
            "latitude": p.latitude,
            "longitude": p.longitude,
            "altitude_m": p.altitude_m,
            "speed_kmh": p.speed_kmh,
            "battery_level": p.battery_level,
            "timestamp": p.timestamp.isoformat(),
        }
        for p in pings
    ]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        pages=(total + per_page - 1) // per_page if total > 0 else 0,
    )
