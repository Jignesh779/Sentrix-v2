"""Sentrix v2 — Pydantic v2 request / response schemas.

Every schema uses ``model_config = ConfigDict(from_attributes=True)`` so that
ORM instances can be serialised directly.  Field-level validators enforce
domain constraints (lat/lng bounds, battery 0-100, etc.).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


# ===================================================================
# Auth Schemas
# ===================================================================


class RegisterRequest(BaseModel):
    """Payload for tourist registration."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "full_name": "Aarav Sharma",
                    "email": "aarav@example.com",
                    "password": "Str0ng!Pass#2025",
                    "phone": "+919876543210",
                    "nationality": "IN",
                    "emergency_contact": "+919123456789",
                    "language_preference": "en",
                }
            ]
        }
    )

    full_name: str = Field(
        ..., min_length=2, max_length=128,
        description="Full legal name of the tourist",
    )
    email: str = Field(
        ..., min_length=5, max_length=256,
        description="Valid e-mail address (will be hashed for storage)",
    )
    password: str = Field(
        ..., min_length=8, max_length=128,
        description="Plain-text password (will be bcrypt-hashed)",
    )
    phone: Optional[str] = Field(
        None, max_length=20,
        description="Phone number in E.164 format",
    )
    nationality: Optional[str] = Field(
        None, max_length=64,
        description="ISO-3166 country code or nationality string",
    )
    emergency_contact: Optional[str] = Field(
        None, max_length=128,
        description="Emergency contact phone or name",
    )
    language_preference: str = Field(
        "en", max_length=8,
        description="ISO-639 language code",
    )


class LoginRequest(BaseModel):
    """Payload for e-mail + password login."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "email": "aarav@example.com",
                    "password": "Str0ng!Pass#2025",
                }
            ]
        }
    )

    email: str = Field(..., description="Registered e-mail address")
    password: str = Field(..., description="Plain-text password")


class TokenResponse(BaseModel):
    """JWT token returned after successful authentication."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "access_token": "eyJhbGciOiJIUzI1NiIs...",
                    "token_type": "bearer",
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "role": "tourist",
                }
            ]
        }
    )

    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field("bearer", description="Token type (always bearer)")
    tourist_id: uuid.UUID = Field(..., description="Authenticated tourist UUID")
    role: str = Field(..., description="User role: tourist | authority | admin")


class OTPVerifyRequest(BaseModel):
    """OTP verification payload."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "email": "aarav@example.com",
                    "otp_code": "482931",
                }
            ]
        }
    )

    email: str = Field(..., description="E-mail the OTP was sent to")
    otp_code: str = Field(
        ..., min_length=4, max_length=8,
        description="One-time password code",
    )


class TouristProfile(BaseModel):
    """Public-facing tourist profile (no PII)."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "email_hash": "e3b0c44298fc1c149afbf4c8996fb924...",
                    "role": "tourist",
                    "nationality": "IN",
                    "language_preference": "en",
                    "consent_tracking": True,
                    "is_active": True,
                    "created_at": "2025-07-01T10:30:00Z",
                }
            ]
        },
    )

    id: uuid.UUID
    email_hash: str
    role: str
    nationality: Optional[str] = None
    language_preference: str
    consent_tracking: bool
    is_active: bool
    created_at: datetime


# ===================================================================
# Digital ID Schemas
# ===================================================================


class DigitalIDRequest(BaseModel):
    """Request to issue a new Digital ID."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "kyc_type": "passport",
                    "kyc_document_number": "A12345678",
                    "trip_start": "2025-07-10T00:00:00Z",
                    "trip_end": "2025-07-20T00:00:00Z",
                }
            ]
        }
    )

    kyc_type: str = Field(
        ..., description="KYC document type: aadhaar | passport | driving_license",
    )
    kyc_document_number: str = Field(
        ..., min_length=4, max_length=64,
        description="Raw document number (hashed before storage)",
    )
    trip_start: datetime = Field(..., description="Trip start timestamp")
    trip_end: datetime = Field(..., description="Trip end timestamp")

    @field_validator("kyc_type")
    @classmethod
    def validate_kyc_type(cls, v: str) -> str:
        allowed = {"aadhaar", "passport", "driving_license"}
        if v not in allowed:
            raise ValueError(f"kyc_type must be one of {allowed}")
        return v


class DigitalIDResponse(BaseModel):
    """Returned after Digital ID issuance."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tourist_id: uuid.UUID
    did_hash: str
    qr_code_data: str
    kyc_type: str
    trip_start: datetime
    trip_end: datetime
    is_active: bool
    issued_at: datetime


class VerifyIDResponse(BaseModel):
    """Result of a Digital ID verification check."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "is_valid": True,
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "did_hash": "abc123...",
                    "kyc_type": "passport",
                    "issued_at": "2025-07-01T10:30:00Z",
                    "blockchain_verified": True,
                }
            ]
        }
    )

    is_valid: bool = Field(..., description="Whether the ID passed verification")
    tourist_id: uuid.UUID
    did_hash: str
    kyc_type: str
    issued_at: datetime
    blockchain_verified: bool = Field(
        ..., description="True if on-chain hash matches",
    )


# ===================================================================
# GPS / Tracking Schemas
# ===================================================================


class LocationPingRequest(BaseModel):
    """Incoming GPS ping from a tourist device."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "latitude": 30.3165,
                    "longitude": 78.0322,
                    "altitude_m": 2200.0,
                    "speed_kmh": 4.5,
                    "battery_level": 72,
                    "accuracy_m": 8.0,
                    "source": "gps",
                }
            ]
        }
    )

    tourist_id: uuid.UUID = Field(..., description="Tourist UUID")
    latitude: float = Field(
        ..., ge=-90.0, le=90.0,
        description="Latitude (-90 to 90)",
    )
    longitude: float = Field(
        ..., ge=-180.0, le=180.0,
        description="Longitude (-180 to 180)",
    )
    altitude_m: Optional[float] = Field(
        None, description="Altitude in metres",
    )
    speed_kmh: Optional[float] = Field(
        None, ge=0, description="Speed in km/h",
    )
    battery_level: int = Field(
        ..., ge=0, le=100,
        description="Battery percentage 0-100",
    )
    accuracy_m: Optional[float] = Field(
        None, ge=0, description="GPS accuracy in metres",
    )
    source: str = Field(
        "gps", description="Location source: gps | network | ble",
    )

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        allowed = {"gps", "network", "ble"}
        if v not in allowed:
            raise ValueError(f"source must be one of {allowed}")
        return v


class LocationPingResponse(BaseModel):
    """Response after processing a location ping (risk assessment)."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "risk_score": 42.5,
                    "risk_level": "medium",
                    "risk_factors": ["low_battery", "night_time"],
                    "in_danger_zone": False,
                    "nearby_zones": [],
                    "anomalies": [],
                }
            ]
        }
    )

    risk_score: float = Field(..., description="Computed risk score 0-100")
    risk_level: str = Field(..., description="low | medium | high | critical")
    risk_factors: List[str] = Field(
        default_factory=list, description="List of contributing risk factors",
    )
    in_danger_zone: bool = Field(
        ..., description="Whether the tourist is inside a geo-fence",
    )
    nearby_zones: List[str] = Field(
        default_factory=list,
        description="Names of nearby danger zones",
    )
    anomalies: List[str] = Field(
        default_factory=list,
        description="Detected anomalies (if any)",
    )


class GeoFenceResponse(BaseModel):
    """Serialised geofence zone."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    zone_type: str
    region: str
    state: str
    center_lat: float
    center_lng: float
    radius_km: float
    altitude_m: float
    risk_multiplier: float
    color: str


# ===================================================================
# SOS Schemas
# ===================================================================


class SOSTriggerRequest(BaseModel):
    """Payload to trigger an SOS alert."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "latitude": 30.3165,
                    "longitude": 78.0322,
                    "altitude_m": 2200.0,
                    "battery_level": 45,
                    "sos_type": "manual",
                    "trigger_source": "button",
                    "message": "I am lost near the river.",
                }
            ]
        }
    )

    tourist_id: uuid.UUID = Field(..., description="Tourist UUID")
    latitude: float = Field(
        ..., ge=-90.0, le=90.0, description="Latitude",
    )
    longitude: float = Field(
        ..., ge=-180.0, le=180.0, description="Longitude",
    )
    altitude_m: Optional[float] = Field(
        None, description="Altitude in metres",
    )
    battery_level: int = Field(
        ..., ge=0, le=100, description="Battery %",
    )
    sos_type: str = Field(
        ..., description="manual | shake | dead_man_switch | voice",
    )
    trigger_source: str = Field(
        ..., description="button | gesture | auto | voice_command",
    )
    message: Optional[str] = Field(
        None, max_length=512, description="Optional distress message",
    )

    @field_validator("sos_type")
    @classmethod
    def validate_sos_type(cls, v: str) -> str:
        allowed = {"manual", "shake", "dead_man_switch", "voice"}
        if v not in allowed:
            raise ValueError(f"sos_type must be one of {allowed}")
        return v

    @field_validator("trigger_source")
    @classmethod
    def validate_trigger_source(cls, v: str) -> str:
        allowed = {"button", "gesture", "auto", "voice_command"}
        if v not in allowed:
            raise ValueError(f"trigger_source must be one of {allowed}")
        return v


class SOSAlertResponse(BaseModel):
    """Returned after an SOS alert is created."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "latitude": 30.3165,
                    "longitude": 78.0322,
                    "battery_level": 45,
                    "sos_type": "manual",
                    "delivery_layer": 1,
                    "risk_score": 78.5,
                    "status": "active",
                    "nearest_unit": "UNIT-UK-003",
                    "created_at": "2025-07-01T14:05:00Z",
                }
            ]
        },
    )

    id: uuid.UUID
    tourist_id: uuid.UUID
    latitude: float
    longitude: float
    battery_level: int
    sos_type: str
    delivery_layer: int
    risk_score: float
    status: str
    nearest_unit: Optional[str] = Field(
        None, description="Nearest emergency unit ID",
    )
    created_at: datetime


class SOSSMSRequest(BaseModel):
    """Fallback SOS via SMS (offline mode)."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "phone_number": "+919876543210",
                    "latitude": 30.3165,
                    "longitude": 78.0322,
                    "battery_level": 12,
                    "message": "Need help urgently",
                }
            ]
        }
    )

    phone_number: str = Field(
        ..., min_length=10, max_length=20,
        description="Phone number in E.164 format",
    )
    latitude: float = Field(
        ..., ge=-90.0, le=90.0, description="Latitude",
    )
    longitude: float = Field(
        ..., ge=-180.0, le=180.0, description="Longitude",
    )
    battery_level: int = Field(
        ..., ge=0, le=100, description="Battery %",
    )
    message: Optional[str] = Field(
        None, max_length=160, description="SMS body (max 160 chars)",
    )


# ===================================================================
# Risk Schemas
# ===================================================================


class RiskScoreRequest(BaseModel):
    """Input for the composite risk-score engine."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "latitude": 30.3165,
                    "longitude": 78.0322,
                    "battery_level": 80,
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                }
            ]
        }
    )

    latitude: float = Field(
        ..., ge=-90.0, le=90.0, description="Latitude",
    )
    longitude: float = Field(
        ..., ge=-180.0, le=180.0, description="Longitude",
    )
    battery_level: int = Field(
        80, ge=0, le=100, description="Battery % (default 80)",
    )
    tourist_id: Optional[uuid.UUID] = Field(
        None, description="Tourist UUID (enables history-based scoring)",
    )


class RiskScoreResponse(BaseModel):
    """Composite risk-score result."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "risk_score": 62.3,
                    "risk_level": "high",
                    "risk_factors": [
                        "steep_terrain", "low_battery", "night_time",
                    ],
                    "weather": {
                        "temp_c": 2.0,
                        "condition": "snow",
                        "wind_kph": 35.0,
                    },
                    "altitude_m": 3800.0,
                    "danger_zones_nearby": [
                        {"name": "Kedarkantha Ridge", "distance_km": 1.2},
                    ],
                    "ml_prediction": {
                        "model": "xgboost_v2",
                        "probability": 0.74,
                    },
                    "timestamp": "2025-07-01T14:05:00Z",
                }
            ]
        }
    )

    risk_score: float = Field(
        ..., ge=0, le=100, description="Composite risk score 0-100",
    )
    risk_level: str = Field(
        ..., description="low | medium | high | critical",
    )
    risk_factors: List[Any] = Field(
        default_factory=list,
        description="Contributing risk factors (strings or detailed objects)",
    )
    weather: Dict[str, Any] = Field(
        default_factory=dict,
        description="Current weather conditions at the location",
    )
    altitude_m: Optional[float] = Field(
        None, description="Elevation at the point",
    )
    danger_zones_nearby: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Nearby geo-fenced danger zones",
    )
    ml_prediction: Optional[Dict[str, Any]] = Field(
        None, description="ML model prediction payload",
    )
    timestamp: datetime = Field(
        ..., description="Timestamp of the risk assessment",
    )


# ===================================================================
# Anomaly Schemas
# ===================================================================


class AnomalyResponse(BaseModel):
    """Serialised anomaly log entry."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "anomaly_type": "prolonged_stillness",
                    "severity": "high",
                    "anomaly_score": 85.2,
                    "latitude": 30.3165,
                    "longitude": 78.0322,
                    "details": '{"duration_min": 90, "last_movement": "2025-07-01T12:00:00Z"}',
                    "detected_at": "2025-07-01T13:30:00Z",
                }
            ]
        },
    )

    id: uuid.UUID
    tourist_id: uuid.UUID
    anomaly_type: str
    severity: str
    anomaly_score: float
    latitude: float
    longitude: float
    details: str
    detected_at: datetime


# ===================================================================
# Dispatch Schemas
# ===================================================================


class DispatchRequest(BaseModel):
    """Request to dispatch an emergency unit to an SOS alert."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "alert_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
                    "unit_id": "UNIT-UK-003",
                }
            ]
        }
    )

    alert_id: uuid.UUID = Field(
        ..., description="SOS alert UUID to dispatch for",
    )
    unit_id: Optional[str] = Field(
        None,
        description="Emergency unit ID (auto-selects nearest if omitted)",
    )


class DispatchResponse(BaseModel):
    """Returned after a unit is dispatched."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": "d4e5f6a7-b890-1234-def0-123456789abc",
                    "alert_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
                    "unit_id": "UNIT-UK-003",
                    "unit_name": "Uttarakhand SDRF Post 3",
                    "unit_type": "sdrf",
                    "status": "dispatched",
                    "dispatched_at": "2025-07-01T14:10:00Z",
                    "estimated_distance_km": 12.4,
                }
            ]
        },
    )

    id: uuid.UUID
    alert_id: uuid.UUID
    unit_id: str
    unit_name: str
    unit_type: str
    status: str
    dispatched_at: datetime
    estimated_distance_km: Optional[float] = Field(
        None, description="Haversine distance to alert in km",
    )


# ===================================================================
# E-FIR Schemas
# ===================================================================


class EFIRGenerateRequest(BaseModel):
    """Request to generate an E-FIR from an SOS alert."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "alert_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
                    "incident_type": "missing_person",
                    "incident_description": "Tourist lost contact near river crossing during heavy rain.",
                }
            ]
        }
    )

    alert_id: uuid.UUID = Field(
        ..., description="Source SOS alert UUID",
    )
    incident_type: str = Field(
        ..., min_length=3, max_length=64,
        description="Type of incident",
    )
    incident_description: str = Field(
        ..., min_length=10, max_length=2048,
        description="Detailed incident description",
    )


class EFIRResponse(BaseModel):
    """Returned after E-FIR generation."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": "e5f6a7b8-9012-3456-ef01-23456789abcd",
                    "fir_number": "EFIR-2025-0042",
                    "alert_id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "incident_type": "missing_person",
                    "status": "generated",
                    "pdf_url": None,
                    "generated_at": "2025-07-01T15:00:00Z",
                }
            ]
        },
    )

    id: uuid.UUID
    fir_number: str
    alert_id: uuid.UUID
    tourist_id: uuid.UUID
    incident_type: str
    status: str
    pdf_url: Optional[str] = None
    generated_at: datetime


# ===================================================================
# Blockchain Schemas
# ===================================================================


class BlockchainStatsResponse(BaseModel):
    """Summary statistics of the internal blockchain ledger."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "total_blocks": 128,
                    "chain_valid": True,
                    "last_block_hash": "a1b2c3d4e5f6...",
                    "last_block_time": "2025-07-01T15:30:00Z",
                    "event_type_counts": {
                        "digital_id_issued": 42,
                        "sos_alert": 18,
                        "incident_resolved": 12,
                    },
                }
            ]
        }
    )

    total_blocks: int = Field(..., description="Total mined blocks")
    chain_valid: bool = Field(
        ..., description="Whether the full chain passes integrity check",
    )
    last_block_hash: str = Field(..., description="Hash of the latest block")
    last_block_time: Optional[datetime] = Field(
        None, description="Timestamp of the latest block",
    )
    event_type_counts: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of blocks grouped by event_type",
    )


class AuditTrailResponse(BaseModel):
    """Blockchain audit trail for a specific tourist."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "tourist_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                    "events": [
                        {
                            "event_type": "digital_id_issued",
                            "timestamp": "2025-07-01T10:00:00Z",
                            "block_hash": "abc123...",
                            "data_hash": "def456...",
                        },
                        {
                            "event_type": "sos_alert",
                            "timestamp": "2025-07-01T14:05:00Z",
                            "block_hash": "ghi789...",
                            "data_hash": "jkl012...",
                        },
                    ],
                }
            ]
        }
    )

    tourist_id: uuid.UUID = Field(
        ..., description="Tourist whose trail is being queried",
    )
    events: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Ordered list of blockchain events",
    )


# ===================================================================
# Common / Generic Schemas
# ===================================================================


class APIResponse(BaseModel):
    """Standard envelope for every JSON response."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "success": True,
                    "message": "Operation completed successfully",
                    "data": {"id": "abc-123"},
                }
            ]
        }
    )

    success: bool = Field(..., description="Whether the request succeeded")
    message: str = Field(..., description="Human-readable status message")
    data: Optional[Any] = Field(
        None, description="Response payload (varies by endpoint)",
    )


class PaginatedResponse(BaseModel):
    """Paginated list wrapper."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "items": [],
                    "total": 57,
                    "page": 1,
                    "per_page": 20,
                    "pages": 3,
                }
            ]
        }
    )

    items: List[Any] = Field(
        default_factory=list, description="Page of results",
    )
    total: int = Field(..., description="Total number of records")
    page: int = Field(..., ge=1, description="Current page number")
    per_page: int = Field(..., ge=1, le=100, description="Items per page")
    pages: int = Field(..., ge=0, description="Total number of pages")


class HealthResponse(BaseModel):
    """Service health-check payload."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "healthy",
                    "version": "2.0.0",
                    "uptime": "3d 4h 12m",
                    "database": "connected",
                    "redis": "connected",
                }
            ]
        }
    )

    status: str = Field(..., description="Overall service status")
    version: str = Field(..., description="API version string")
    uptime: str = Field(..., description="Human-readable uptime")
    database: str = Field(
        ..., description="Database connection status",
    )
    redis: str = Field(
        ..., description="Redis connection status",
    )
