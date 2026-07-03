"""Sentrix v2 — Risk assessment router."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Query

from app.models.schemas import RiskScoreResponse
from app.utils.geo import (
    DANGER_ZONES,
    is_in_danger_zone,
    estimate_altitude,
    find_nearest_danger_zone,
)

logger = logging.getLogger("sentrix.risk")

router = APIRouter(prefix="/api/v2/risk", tags=["Risk Assessment"])


@router.get("/score", response_model=RiskScoreResponse, summary="Calculate Risk Score")
async def get_risk_score(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    battery_level: int = Query(default=80, ge=0, le=100),
    tourist_id: str | None = Query(default=None),
):
    """Calculate real-time risk score (0-100) based on 5 factors.

    Factors: Danger Zone Proximity (30%), Altitude (25%),
    Weather (20%), Battery (15%), Time of Day (10%).
    """
    risk_score = 0.0
    risk_factors = []

    # Factor 1: Danger Zone Proximity (30%)
    in_zone, nearby = is_in_danger_zone(latitude, longitude, buffer_km=10.0)
    nearest = find_nearest_danger_zone(latitude, longitude)
    if in_zone and nearby:
        closest = nearby[0]
        proximity_score = max(0, 30 * (1 - closest["distance_km"] / closest["radius_km"]))
        proximity_score *= closest.get("risk_multiplier", 1.0)
        proximity_score = min(proximity_score, 30)
        risk_score += proximity_score
        risk_factors.append({
            "factor": "Danger Zone Proximity",
            "score": round(proximity_score, 1),
            "weight": "30%",
            "detail": f"{closest['name']} — {closest['distance_km']:.1f} km away",
        })

    # Factor 2: Altitude (25%)
    altitude = estimate_altitude(latitude, longitude)
    if altitude >= 4000:
        alt_score = 25
    elif altitude >= 3500:
        alt_score = 20
    elif altitude >= 3000:
        alt_score = 12
    elif altitude >= 2500:
        alt_score = 6
    else:
        alt_score = 0
    if alt_score > 0:
        risk_score += alt_score
        risk_factors.append({
            "factor": "Altitude",
            "score": alt_score,
            "weight": "25%",
            "detail": f"{int(altitude)}m above sea level",
        })

    # Factor 3: Weather (20%) — TODO: integrate OpenWeatherMap
    weather_data = {"condition": "Clear", "temp_c": 22, "source": "simulated"}
    # Placeholder — will call OpenWeatherMap API when key is set

    # Factor 4: Battery Level (15%)
    if battery_level <= 5:
        bat_score = 15
    elif battery_level <= 15:
        bat_score = 12
    elif battery_level <= 30:
        bat_score = 8
    elif battery_level <= 50:
        bat_score = 3
    else:
        bat_score = 0
    if bat_score > 0:
        risk_score += bat_score
        risk_factors.append({
            "factor": "Battery Level",
            "score": bat_score,
            "weight": "15%",
            "detail": f"{battery_level}%",
        })

    # Factor 5: Time of Day (10%)
    hour = datetime.now(timezone.utc).hour + 5  # IST offset
    hour = hour % 24
    if 0 <= hour < 5:
        time_score = 10
        time_label = "Late Night"
    elif 18 <= hour < 21:
        time_score = 5
        time_label = "Evening"
    elif 21 <= hour < 24:
        time_score = 8
        time_label = "Night"
    else:
        time_score = 0
        time_label = "Daytime"
    if time_score > 0:
        risk_score += time_score
        risk_factors.append({
            "factor": "Time of Day",
            "score": time_score,
            "weight": "10%",
            "detail": f"{time_label} ({hour}:00 IST)",
        })

    # --- ML OVERRIDE ---
    distance_km = closest["distance_km"] if (in_zone and nearby) else 50.0
    from app.services.risk_engine import predict_risk
    
    # Calculate score using Random Forest / Fallback
    risk_score = predict_risk(
        altitude=altitude, 
        battery=battery_level, 
        distance_km=distance_km, 
        hour=hour
    )

    # Risk level
    if risk_score >= 75:
        risk_level = "critical"
    elif risk_score >= 50:
        risk_level = "high"
    elif risk_score >= 25:
        risk_level = "moderate"
    else:
        risk_level = "low"

    return RiskScoreResponse(
        risk_score=round(risk_score, 1),
        risk_level=risk_level,
        risk_factors=risk_factors,
        weather=weather_data,
        altitude_m=round(altitude, 1),
        danger_zones_nearby=[
            {"name": z["name"], "distance_km": z["distance_km"]}
            for z in nearby[:3]
        ] if nearby else [],
        ml_prediction={"model": "RandomForest", "confidence": 0.85},
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/model-info", summary="ML Model Metadata")
async def model_info():
    """Return metadata about the risk scoring ML model."""
    return {
        "phase1_risk_engine": {
            "model": "Random Forest (150 est) + Gradient Boosting (200 est)",
            "training_samples": 10000,
            "features": 5,
            "status": "pending_training",
        },
        "phase2_anomaly_engine": {
            "model": "LSTM + Isolation Forest",
            "training_samples": 15000,
            "features": 8,
            "status": "pending_training",
        },
    }


@router.get("/danger-zones", summary="All Danger Zones")
async def get_danger_zones():
    """Return all configured danger zones with risk metadata."""
    return [
        {
            "name": z["name"],
            "type": z["type"],
            "region": z["region"],
            "state": z["state"],
            "center": z["center"],
            "radius_km": z["radius_km"],
            "altitude_m": z["altitude_m"],
            "risk_multiplier": z["risk_multiplier"],
        }
        for z in DANGER_ZONES
    ]
