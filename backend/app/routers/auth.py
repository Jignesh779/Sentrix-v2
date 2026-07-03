"""Sentrix v2 — Authentication router.

Handles tourist registration, login, OTP verification, and JWT-based
authentication. All PII is encrypted before storage; emails are SHA-256
hashed for lookup.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.database import get_db
from app.models.db_models import Tourist
from app.models.schemas import (
    APIResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    TouristProfile,
    OTPVerifyRequest,
)
from app.utils.encryption import get_encryption_service

logger = logging.getLogger("sentrix.auth")

router = APIRouter(prefix="/api/v2/auth", tags=["Authentication"])

# ── Password hashing ───────────────────────────────────────────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── JWT bearer scheme ──────────────────────────────────────────────────
security = HTTPBearer(auto_error=False)


# ── JWT helpers ────────────────────────────────────────────────────────
def create_access_token(tourist_id: str, role: str) -> str:
    """Create a signed JWT token."""
    settings = get_settings()
    payload = {
        "sub": tourist_id,
        "role": role,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    settings = get_settings()
    try:
        return jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        )


# ── Dependency: get current tourist from JWT ───────────────────────────
async def get_current_tourist(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Tourist:
    """Extract and validate tourist from JWT Authorization header."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
        )

    payload = decode_token(credentials.credentials)
    tourist_id = payload.get("sub")
    if not tourist_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload"
        )

    result = await db.execute(select(Tourist).where(Tourist.id == tourist_id))
    tourist = result.scalar_one_or_none()
    if not tourist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Tourist not found"
        )
    return tourist


# ── Endpoints ──────────────────────────────────────────────────────────


@router.post("/register", response_model=TokenResponse, summary="Register Tourist")
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new tourist.

    - Encrypts full name and phone (PII) with Fernet AES
    - Hashes email with SHA-256 for lookup
    - Hashes password with bcrypt
    - Returns JWT access token
    """
    crypto = get_encryption_service()

    # Check if email already exists (by hash)
    email_hash = crypto.hash_email(req.email)
    existing = await db.execute(
        select(Tourist).where(Tourist.email_hash == email_hash)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A tourist with this email already exists",
        )

    # Create tourist with encrypted PII
    tourist = Tourist(
        id=uuid4(),
        full_name_encrypted=crypto.encrypt_pii(req.full_name),
        email_hash=email_hash,
        phone_encrypted=crypto.encrypt_pii(req.phone) if req.phone else None,
        password_hash=pwd_context.hash(req.password),
        role="tourist",
        nationality=req.nationality,
        emergency_contact_encrypted=(
            crypto.encrypt_pii(req.emergency_contact) if req.emergency_contact else None
        ),
        language_preference=req.language_preference,
    )

    db.add(tourist)
    await db.commit()
    await db.refresh(tourist)

    # Generate JWT
    token = create_access_token(str(tourist.id), tourist.role)
    logger.info("Tourist registered: %s", tourist.id)

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        tourist_id=str(tourist.id),
        role=tourist.role,
    )


@router.post("/login", response_model=TokenResponse, summary="Login")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate tourist with email + password, return JWT."""
    crypto = get_encryption_service()
    email_hash = crypto.hash_email(req.email)

    result = await db.execute(
        select(Tourist).where(Tourist.email_hash == email_hash)
    )
    tourist = result.scalar_one_or_none()

    if not tourist or not pwd_context.verify(req.password, tourist.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not tourist.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    token = create_access_token(str(tourist.id), tourist.role)
    logger.info("Tourist logged in: %s", tourist.id)

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        tourist_id=str(tourist.id),
        role=tourist.role,
    )


@router.post("/verify-otp", response_model=APIResponse, summary="Verify OTP")
async def verify_otp(req: OTPVerifyRequest):
    """Verify OTP sent to tourist's email/phone.

    TODO: Integrate with Twilio or email OTP service.
    """
    # Placeholder — OTP verification logic
    logger.info("OTP verification requested for: %s", req.email)
    return APIResponse(
        success=True,
        message="OTP verification endpoint ready — integration pending",
    )


@router.get("/me", response_model=TouristProfile, summary="Current User")
async def get_me(tourist: Tourist = Depends(get_current_tourist)):
    """Get the profile of the currently authenticated tourist."""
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
