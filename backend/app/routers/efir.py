"""Sentrix v2 — E-FIR (Electronic First Information Report) router."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.db_models import EFIR, SOSAlert
from app.models.schemas import APIResponse, EFIRGenerateRequest, EFIRResponse
from app.utils.encryption import get_encryption_service

logger = logging.getLogger("sentrix.efir")

router = APIRouter(prefix="/api/v2/efir", tags=["E-FIR"])


def _generate_fir_number() -> str:
    """Generate a unique FIR number like EFIR-2025-XXXX."""
    import random
    year = datetime.now().year
    num = random.randint(1000, 9999)
    return f"EFIR-{year}-{num}"


@router.post("/generate", response_model=EFIRResponse, summary="Generate E-FIR")
async def generate_efir(req: EFIRGenerateRequest, db: AsyncSession = Depends(get_db)):
    """Generate an Electronic FIR from an SOS alert.

    Pre-fills with incident data, GPS coordinates, and creates a
    blockchain evidence hash for tamper-proof record keeping.
    """
    # Get the alert
    result = await db.execute(select(SOSAlert).where(SOSAlert.id == str(req.alert_id)))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    # Create evidence hash for blockchain
    crypto = get_encryption_service()
    evidence_data = f"{alert.id}:{alert.latitude}:{alert.longitude}:{alert.created_at}"
    evidence_hash = crypto.hash_data(evidence_data)

    # Location details
    location_details = (
        f"Latitude: {alert.latitude}, Longitude: {alert.longitude}, "
        f"Altitude: {alert.altitude_m or 'N/A'}m, "
        f"Battery: {alert.battery_level}%, "
        f"SOS Type: {alert.sos_type}, "
        f"Time: {alert.created_at.isoformat()}"
    )

    efir = EFIR(
        id=uuid4(),
        alert_id=alert.id,
        tourist_id=alert.tourist_id,
        fir_number=_generate_fir_number(),
        incident_type=req.incident_type,
        incident_description=req.incident_description,
        location_details=location_details,
        evidence_hash=evidence_hash,
        status="generated",
        generated_at=datetime.now(timezone.utc),
    )

    db.add(efir)
    await db.commit()
    await db.refresh(efir)

    logger.info("📝 E-FIR generated: %s for alert %s", efir.fir_number, alert.id)

    return EFIRResponse(
        id=str(efir.id),
        fir_number=efir.fir_number,
        alert_id=str(efir.alert_id),
        tourist_id=str(efir.tourist_id),
        incident_type=efir.incident_type,
        status=efir.status,
        pdf_url=None,  # TODO: Generate PDF with WeasyPrint
        generated_at=efir.generated_at,
    )


@router.get("/{efir_id}", response_model=EFIRResponse, summary="Get E-FIR")
async def get_efir(efir_id: str, db: AsyncSession = Depends(get_db)):
    """Retrieve an E-FIR by its ID."""
    result = await db.execute(select(EFIR).where(EFIR.id == efir_id))
    efir = result.scalar_one_or_none()
    if not efir:
        raise HTTPException(status_code=404, detail="E-FIR not found")

    return EFIRResponse(
        id=str(efir.id),
        fir_number=efir.fir_number,
        alert_id=str(efir.alert_id),
        tourist_id=str(efir.tourist_id),
        incident_type=efir.incident_type,
        status=efir.status,
        pdf_url=efir.pdf_url,
        generated_at=efir.generated_at,
    )


@router.get("/by-tourist/{tourist_id}", response_model=list[EFIRResponse], summary="Tourist E-FIRs")
async def get_tourist_efirs(tourist_id: str, db: AsyncSession = Depends(get_db)):
    """Get all E-FIRs filed for a specific tourist."""
    result = await db.execute(
        select(EFIR)
        .where(EFIR.tourist_id == tourist_id)
        .order_by(desc(EFIR.generated_at))
    )
    efirs = result.scalars().all()

    return [
        EFIRResponse(
            id=str(e.id),
            fir_number=e.fir_number,
            alert_id=str(e.alert_id),
            tourist_id=str(e.tourist_id),
            incident_type=e.incident_type,
            status=e.status,
            pdf_url=e.pdf_url,
            generated_at=e.generated_at,
        )
        for e in efirs
    ]
