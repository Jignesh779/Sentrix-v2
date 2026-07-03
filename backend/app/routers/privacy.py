"""Sentrix v2 — DPDP Privacy compliance router.

Implements data export and deletion rights per India's
Digital Personal Data Protection Act.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.db_models import Tourist, DigitalID, SOSAlert, LocationPing, AnomalyLog, EFIR
from app.models.schemas import APIResponse
from app.utils.encryption import get_encryption_service

logger = logging.getLogger("sentrix.privacy")

router = APIRouter(prefix="/api/v2/privacy", tags=["DPDP Privacy"])


@router.post("/export/{tourist_id}", response_model=APIResponse, summary="Export All Data")
async def export_data(tourist_id: str, db: AsyncSession = Depends(get_db)):
    """Export all data associated with a tourist (DPDP compliance).

    Returns decrypted PII and all associated records.
    """
    crypto = get_encryption_service()

    # Get tourist
    result = await db.execute(select(Tourist).where(Tourist.id == tourist_id))
    tourist = result.scalar_one_or_none()
    if not tourist:
        raise HTTPException(status_code=404, detail="Tourist not found")

    # Decrypt PII for export
    try:
        full_name = crypto.decrypt_pii(tourist.full_name_encrypted) if tourist.full_name_encrypted else None
        phone = crypto.decrypt_pii(tourist.phone_encrypted) if tourist.phone_encrypted else None
        emergency = crypto.decrypt_pii(tourist.emergency_contact_encrypted) if tourist.emergency_contact_encrypted else None
    except Exception:
        full_name = phone = emergency = "[decryption_error]"

    # Collect all records
    digital_ids = (await db.execute(
        select(DigitalID).where(DigitalID.tourist_id == tourist_id)
    )).scalars().all()

    sos_alerts = (await db.execute(
        select(SOSAlert).where(SOSAlert.tourist_id == tourist_id)
    )).scalars().all()

    pings = (await db.execute(
        select(LocationPing).where(LocationPing.tourist_id == tourist_id)
    )).scalars().all()

    export = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "tourist": {
            "id": str(tourist.id),
            "full_name": full_name,
            "phone": phone,
            "emergency_contact": emergency,
            "nationality": tourist.nationality,
            "language": tourist.language_preference,
            "consent_tracking": tourist.consent_tracking,
            "created_at": tourist.created_at.isoformat() if tourist.created_at else None,
        },
        "digital_ids": [
            {"kyc_type": d.kyc_type, "trip_start": d.trip_start.isoformat() if d.trip_start else None,
             "trip_end": d.trip_end.isoformat() if d.trip_end else None, "is_active": d.is_active}
            for d in digital_ids
        ],
        "sos_alerts": [
            {"type": a.sos_type, "lat": a.latitude, "lng": a.longitude,
             "status": a.status, "created_at": a.created_at.isoformat() if a.created_at else None}
            for a in sos_alerts
        ],
        "location_pings_count": len(pings),
    }

    logger.info("📦 Data exported for tourist %s", tourist_id)
    return APIResponse(success=True, message="Data exported successfully", data=export)


@router.delete("/delete/{tourist_id}", response_model=APIResponse, summary="Delete All Data")
async def delete_data(tourist_id: str, db: AsyncSession = Depends(get_db)):
    """Delete all data for a tourist — right to erasure (DPDP compliance).

    WARNING: This permanently deletes all tourist data. Blockchain
    records are NOT deleted (they are tamper-proof by design and
    contain only hashes, not PII).
    """
    # Verify tourist exists
    result = await db.execute(select(Tourist).where(Tourist.id == tourist_id))
    tourist = result.scalar_one_or_none()
    if not tourist:
        raise HTTPException(status_code=404, detail="Tourist not found")

    # Delete in order (foreign key dependencies)
    deleted = {}

    for model, name in [
        (LocationPing, "location_pings"),
        (AnomalyLog, "anomalies"),
        (EFIR, "efirs"),
        (SOSAlert, "sos_alerts"),
        (DigitalID, "digital_ids"),
    ]:
        r = await db.execute(delete(model).where(model.tourist_id == tourist_id))
        deleted[name] = r.rowcount

    # Delete tourist record
    await db.execute(delete(Tourist).where(Tourist.id == tourist_id))
    deleted["tourist"] = 1

    await db.commit()

    logger.warning("🗑️ All data deleted for tourist %s: %s", tourist_id, deleted)
    return APIResponse(
        success=True,
        message="All tourist data permanently deleted (DPDP compliance)",
        data={"deleted_records": deleted},
    )


@router.get("/consent/{tourist_id}", summary="Get Consent Status")
async def get_consent(tourist_id: str, db: AsyncSession = Depends(get_db)):
    """Get the current tracking consent status for a tourist."""
    result = await db.execute(select(Tourist).where(Tourist.id == tourist_id))
    tourist = result.scalar_one_or_none()
    if not tourist:
        raise HTTPException(status_code=404, detail="Tourist not found")

    return {
        "tourist_id": str(tourist.id),
        "consent_tracking": tourist.consent_tracking,
        "is_active": tourist.is_active,
        "data_rights": {
            "export": f"/api/v2/privacy/export/{tourist_id}",
            "delete": f"/api/v2/privacy/delete/{tourist_id}",
        },
    }
