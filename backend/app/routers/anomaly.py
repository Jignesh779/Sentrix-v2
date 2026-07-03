"""Sentrix v2 — Anomaly detection router."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.db_models import AnomalyLog
from app.models.schemas import AnomalyResponse, APIResponse

logger = logging.getLogger("sentrix.anomaly")

router = APIRouter(prefix="/api/v2/anomaly", tags=["Anomaly Detection"])


@router.get("/model-info", summary="Anomaly Model Metadata")
async def anomaly_model_info():
    """Return metadata about the anomaly detection models."""
    return {
        "lstm_model": {
            "type": "LSTM (Encoder-Decoder)",
            "framework": "TensorFlow/Keras",
            "training_samples": 15000,
            "sequence_length": 60,
            "features": ["lat", "lng", "speed", "battery", "time", "altitude", "heading", "accuracy"],
            "status": "pending_training",
        },
        "isolation_forest": {
            "type": "Isolation Forest (Backup)",
            "framework": "scikit-learn",
            "contamination": 0.05,
            "status": "pending_training",
        },
        "anomaly_types": [
            "location_dropout", "erratic_movement", "prolonged_stillness",
            "route_deviation", "night_remote", "rapid_battery_drain",
        ],
    }


@router.get("/{tourist_id}", response_model=list[AnomalyResponse], summary="Tourist Anomalies")
async def get_tourist_anomalies(
    tourist_id: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """Get detected anomalies for a specific tourist."""
    result = await db.execute(
        select(AnomalyLog)
        .where(AnomalyLog.tourist_id == tourist_id)
        .order_by(desc(AnomalyLog.detected_at))
        .limit(limit)
    )
    anomalies = result.scalars().all()

    return [
        AnomalyResponse(
            id=str(a.id),
            tourist_id=str(a.tourist_id),
            anomaly_type=a.anomaly_type,
            severity=a.severity,
            anomaly_score=a.anomaly_score,
            latitude=a.latitude,
            longitude=a.longitude,
            details=a.details,
            detected_at=a.detected_at,
        )
        for a in anomalies
    ]


@router.put("/acknowledge/{anomaly_id}", response_model=APIResponse, summary="Acknowledge Anomaly")
async def acknowledge_anomaly(anomaly_id: str, db: AsyncSession = Depends(get_db)):
    """Mark an anomaly as acknowledged by authority."""
    result = await db.execute(select(AnomalyLog).where(AnomalyLog.id == anomaly_id))
    anomaly = result.scalar_one_or_none()
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")

    anomaly.is_acknowledged = True
    await db.commit()

    logger.info("Anomaly acknowledged: %s", anomaly_id)
    return APIResponse(success=True, message="Anomaly acknowledged")
