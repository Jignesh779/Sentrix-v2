"""Sentrix v2 — Tourist management & Digital ID router."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.db_models import Tourist, DigitalID
from app.models.schemas import (
    APIResponse,
    DigitalIDRequest,
    DigitalIDResponse,
    TouristProfile,
    VerifyIDResponse,
)
from app.routers.auth import get_current_tourist
from app.utils.encryption import get_encryption_service

logger = logging.getLogger("sentrix.tourists")

router = APIRouter(prefix="/api/v2/tourists", tags=["Tourists"])


@router.post("/digital-id", response_model=DigitalIDResponse, summary="Generate Digital ID")
async def generate_digital_id(
    req: DigitalIDRequest,
    tourist: Tourist = Depends(get_current_tourist),
    db: AsyncSession = Depends(get_db),
):
    """Generate a blockchain-verified Digital Tourist ID with QR code.

    - Hashes KYC document number (SHA-256)
    - Creates a W3C-style DID hash
    - Generates QR code payload
    - Logs issuance to blockchain (TODO)
    """
    crypto = get_encryption_service()

    # Hash the document number — raw value never stored
    doc_hash = crypto.hash_document_id(req.kyc_document_number)

    # Create a DID-style identifier hash
    did_raw = f"did:sentrix:{tourist.id}:{doc_hash[:16]}:{int(datetime.now(timezone.utc).timestamp())}"
    did_hash = crypto.hash_data(did_raw)

    # QR code payload (contains DID for verification, not raw PII)
    qr_payload = json.dumps({
        "did": did_hash[:32],
        "tourist_id": str(tourist.id),
        "kyc_type": req.kyc_type,
        "issued": datetime.now(timezone.utc).isoformat(),
        "valid_until": req.trip_end.isoformat(),
        "verify_url": f"/api/v2/tourists/verify/{did_hash[:32]}",
    })

    digital_id = DigitalID(
        id=uuid4(),
        tourist_id=tourist.id,
        did_hash=did_hash,
        qr_code_data=qr_payload,
        kyc_type=req.kyc_type,
        kyc_document_hash=doc_hash,
        trip_start=req.trip_start,
        trip_end=req.trip_end,
        is_active=True,
        issued_at=datetime.now(timezone.utc),
    )

    db.add(digital_id)
    await db.commit()
    await db.refresh(digital_id)

    logger.info("Digital ID issued for tourist %s", tourist.id)

    return DigitalIDResponse(
        id=str(digital_id.id),
        tourist_id=str(digital_id.tourist_id),
        did_hash=digital_id.did_hash,
        qr_code_data=digital_id.qr_code_data,
        kyc_type=digital_id.kyc_type,
        trip_start=digital_id.trip_start,
        trip_end=digital_id.trip_end,
        is_active=digital_id.is_active,
        issued_at=digital_id.issued_at,
    )


@router.get("/digital-id/{tourist_id}", response_model=DigitalIDResponse, summary="Get Digital ID")
async def get_digital_id(tourist_id: str, db: AsyncSession = Depends(get_db)):
    """Retrieve the active Digital ID for a tourist."""
    result = await db.execute(
        select(DigitalID)
        .where(DigitalID.tourist_id == tourist_id, DigitalID.is_active == True)
        .order_by(DigitalID.issued_at.desc())
    )
    did = result.scalar_one_or_none()
    if not did:
        raise HTTPException(status_code=404, detail="No active Digital ID found")

    return DigitalIDResponse(
        id=str(did.id),
        tourist_id=str(did.tourist_id),
        did_hash=did.did_hash,
        qr_code_data=did.qr_code_data,
        kyc_type=did.kyc_type,
        trip_start=did.trip_start,
        trip_end=did.trip_end,
        is_active=did.is_active,
        issued_at=did.issued_at,
    )


@router.get("/verify/{did_hash}", response_model=VerifyIDResponse, summary="Verify Digital ID")
async def verify_digital_id(did_hash: str, db: AsyncSession = Depends(get_db)):
    """Verify a Digital ID by its DID hash — used when scanning QR codes."""
    result = await db.execute(
        select(DigitalID).where(DigitalID.did_hash.startswith(did_hash))
    )
    did = result.scalar_one_or_none()

    if not did:
        return VerifyIDResponse(
            is_valid=False, tourist_id=None, did_hash=did_hash,
            kyc_type=None, issued_at=None, blockchain_verified=False,
        )

    # Check if trip is still valid
    now = datetime.now(timezone.utc)
    is_valid = did.is_active and (did.trip_end is None or did.trip_end > now)

    return VerifyIDResponse(
        is_valid=is_valid,
        tourist_id=str(did.tourist_id),
        did_hash=did.did_hash,
        kyc_type=did.kyc_type,
        issued_at=did.issued_at,
        blockchain_verified=did.blockchain_tx_hash is not None,
    )


@router.put("/consent/{tourist_id}", response_model=APIResponse, summary="Update Tracking Consent")
async def update_consent(
    tourist_id: str, consent: bool = True, db: AsyncSession = Depends(get_db),
):
    """Update tourist's tracking consent (opt-in / opt-out)."""
    result = await db.execute(select(Tourist).where(Tourist.id == tourist_id))
    tourist = result.scalar_one_or_none()
    if not tourist:
        raise HTTPException(status_code=404, detail="Tourist not found")

    tourist.consent_tracking = consent
    await db.commit()

    logger.info("Consent updated for %s: %s", tourist_id, consent)
    return APIResponse(success=True, message=f"Tracking consent set to {consent}")


@router.get("/profile/{tourist_id}", response_model=TouristProfile, summary="Get Tourist Profile")
async def get_profile(tourist_id: str, db: AsyncSession = Depends(get_db)):
    """Get a tourist's public profile."""
    result = await db.execute(select(Tourist).where(Tourist.id == tourist_id))
    tourist = result.scalar_one_or_none()
    if not tourist:
        raise HTTPException(status_code=404, detail="Tourist not found")

    return TouristProfile(
        id=str(tourist.id),
        email_hash=tourist.email_hash,
        role=tourist.role,
        nationality=tourist.nationality,
        language_preference=tourist.language_preference,
        consent_tracking=tourist.consent_tracking,
        is_active=tourist.is_active,
        created_at=tourist.created_at,
    )
