"""Sentrix v2 — SQLAlchemy 2.0 ORM models.

All models use the modern ``Mapped`` / ``mapped_column`` syntax with
``DeclarativeBase``.  PII fields are stored encrypted (Fernet) or hashed
(SHA-256) at the application layer; the columns store the cipher-/hash-text.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    """Shared declarative base for every Sentrix model."""

    pass


# ---------------------------------------------------------------------------
# 1. Tourist
# ---------------------------------------------------------------------------

class Tourist(Base):
    """Core user table — tourists, authorities, and admins."""

    __tablename__ = "tourists"
    __table_args__ = (
        {"comment": "Core user accounts with encrypted PII"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    full_name_encrypted: Mapped[str] = mapped_column(
        String(512), nullable=False, comment="Fernet-encrypted full name",
    )
    email_hash: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False,
        comment="SHA-256 hash of e-mail address",
    )
    phone_encrypted: Mapped[Optional[str]] = mapped_column(
        String(512), nullable=True, comment="Fernet-encrypted phone number",
    )
    password_hash: Mapped[str] = mapped_column(
        String(128), nullable=False, comment="bcrypt password hash",
    )
    role: Mapped[str] = mapped_column(
        String(16), nullable=False, default="tourist",
        comment="tourist | authority | admin",
    )
    nationality: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True,
    )
    emergency_contact_encrypted: Mapped[Optional[str]] = mapped_column(
        String(512), nullable=True, comment="Fernet-encrypted emergency contact",
    )
    language_preference: Mapped[str] = mapped_column(
        String(8), nullable=False, default="en",
    )
    consent_tracking: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, onupdate=func.now(),
    )

    # -- relationships -------------------------------------------------------
    digital_ids: Mapped[List["DigitalID"]] = relationship(
        back_populates="tourist", cascade="all, delete-orphan",
    )
    sos_alerts: Mapped[List["SOSAlert"]] = relationship(
        back_populates="tourist", cascade="all, delete-orphan",
    )
    anomaly_logs: Mapped[List["AnomalyLog"]] = relationship(
        back_populates="tourist", cascade="all, delete-orphan",
    )
    location_pings: Mapped[List["LocationPing"]] = relationship(
        back_populates="tourist", cascade="all, delete-orphan",
    )
    efirs: Mapped[List["EFIR"]] = relationship(
        back_populates="tourist", cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Tourist id={self.id!s} role={self.role!r} "
            f"active={self.is_active}>"
        )


# ---------------------------------------------------------------------------
# 2. DigitalID
# ---------------------------------------------------------------------------

class DigitalID(Base):
    """W3C DID-based digital identity issued to a tourist for a trip."""

    __tablename__ = "digital_ids"
    __table_args__ = (
        {"comment": "W3C DID digital identities per trip"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    tourist_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("tourists.id"), nullable=False,
    )
    did_hash: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False,
        comment="SHA-256 hash of W3C DID identifier",
    )
    qr_code_data: Mapped[str] = mapped_column(
        Text, nullable=False, comment="QR-code payload (JWT / JSON)",
    )
    kyc_type: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment="aadhaar | passport | driving_license",
    )
    kyc_document_hash: Mapped[str] = mapped_column(
        String(64), nullable=False,
        comment="SHA-256 hash of KYC document number",
    )
    trip_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    trip_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )
    blockchain_tx_hash: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True,
        comment="Hyperledger Fabric transaction hash",
    )

    # -- relationships -------------------------------------------------------
    tourist: Mapped["Tourist"] = relationship(back_populates="digital_ids")

    def __repr__(self) -> str:
        return (
            f"<DigitalID id={self.id!s} kyc={self.kyc_type!r} "
            f"active={self.is_active}>"
        )


# ---------------------------------------------------------------------------
# 3. SOSAlert
# ---------------------------------------------------------------------------

class SOSAlert(Base):
    """Emergency SOS alert raised by a tourist."""

    __tablename__ = "sos_alerts"
    __table_args__ = (
        {"comment": "SOS emergency alerts from tourists"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    tourist_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("tourists.id"), nullable=False,
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    altitude_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    battery_level: Mapped[int] = mapped_column(Integer, nullable=False)
    sos_type: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment="manual | shake | dead_man_switch | voice",
    )
    trigger_source: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment="button | gesture | auto | voice_command",
    )
    delivery_layer: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="Delivery layer 1-4",
    )
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="active",
        comment="active | dispatched | resolved | false_alarm",
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    resolved_by: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )

    # -- relationships -------------------------------------------------------
    tourist: Mapped["Tourist"] = relationship(back_populates="sos_alerts")
    dispatches: Mapped[List["Dispatch"]] = relationship(
        back_populates="alert", cascade="all, delete-orphan",
    )
    efirs: Mapped[List["EFIR"]] = relationship(
        back_populates="alert", cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<SOSAlert id={self.id!s} type={self.sos_type!r} "
            f"status={self.status!r}>"
        )


# ---------------------------------------------------------------------------
# 4. GeoFence
# ---------------------------------------------------------------------------

class GeoFence(Base):
    """Pre-defined geographic danger zones / geo-fences."""

    __tablename__ = "geofences"
    __table_args__ = (
        {"comment": "Predefined geographic danger zones"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(
        String(128), nullable=False, index=True,
    )
    zone_type: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment=(
            "avalanche | steep_terrain | border_area | monsoon_landslide | "
            "cave_system | river_crossing | remote_wilderness | water_hazard | "
            "extreme_altitude | wildlife_zone | flood_zone | waterfall_hazard | "
            "extreme_heat | fog_landslide | glacier"
        ),
    )
    region: Mapped[str] = mapped_column(String(128), nullable=False)
    state: Mapped[str] = mapped_column(String(64), nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lng: Mapped[float] = mapped_column(Float, nullable=False)
    radius_km: Mapped[float] = mapped_column(Float, nullable=False)
    altitude_m: Mapped[float] = mapped_column(Float, nullable=False)
    risk_multiplier: Mapped[float] = mapped_column(Float, nullable=False)
    color: Mapped[str] = mapped_column(
        String(9), nullable=False,
        comment="Hex colour code for map rendering (e.g. #FF5733)",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )

    def __repr__(self) -> str:
        return (
            f"<GeoFence id={self.id!s} name={self.name!r} "
            f"zone={self.zone_type!r}>"
        )


# ---------------------------------------------------------------------------
# 5. EmergencyUnit
# ---------------------------------------------------------------------------

class EmergencyUnit(Base):
    """Static emergency response unit (police, SDRF, NDRF, …)."""

    __tablename__ = "emergency_units"
    __table_args__ = (
        {"comment": "Emergency response units"},
    )

    id: Mapped[str] = mapped_column(
        String(32), primary_key=True,
        comment="Human-readable ID like UNIT-AP-001",
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    unit_type: Mapped[str] = mapped_column(
        String(16), nullable=False,
        comment="police | sdrf | ndrf | forest | medical",
    )
    state: Mapped[str] = mapped_column(String(64), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    contact: Mapped[str] = mapped_column(String(64), nullable=False)
    is_available: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )

    # -- relationships -------------------------------------------------------
    dispatches: Mapped[List["Dispatch"]] = relationship(
        back_populates="unit", cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<EmergencyUnit id={self.id!r} type={self.unit_type!r} "
            f"available={self.is_available}>"
        )


# ---------------------------------------------------------------------------
# 6. Dispatch
# ---------------------------------------------------------------------------

class Dispatch(Base):
    """Record linking an SOS alert to a dispatched emergency unit."""

    __tablename__ = "dispatches"
    __table_args__ = (
        {"comment": "SOS → emergency-unit dispatch records"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    alert_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("sos_alerts.id"), nullable=False,
    )
    unit_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("emergency_units.id"), nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="dispatched",
        comment="dispatched | en_route | on_scene | resolved | cancelled",
    )
    dispatched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )
    arrived_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # -- relationships -------------------------------------------------------
    alert: Mapped["SOSAlert"] = relationship(back_populates="dispatches")
    unit: Mapped["EmergencyUnit"] = relationship(back_populates="dispatches")

    def __repr__(self) -> str:
        return (
            f"<Dispatch id={self.id!s} alert={self.alert_id!s} "
            f"unit={self.unit_id!r} status={self.status!r}>"
        )


# ---------------------------------------------------------------------------
# 7. BlockchainBlock
# ---------------------------------------------------------------------------

class BlockchainBlock(Base):
    """Internal blockchain ledger block for audit / immutability."""

    __tablename__ = "blockchain_blocks"
    __table_args__ = (
        {"comment": "Internal blockchain audit ledger"},
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True,
    )
    block_index: Mapped[int] = mapped_column(
        Integer, unique=True, nullable=False,
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )
    event_type: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment=(
            "digital_id_issued | document_linked | sos_alert | "
            "unit_dispatched | incident_resolved | consent_change"
        ),
    )
    data_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, comment="SHA-256 of event payload",
    )
    previous_hash: Mapped[str] = mapped_column(
        String(64), nullable=False,
    )
    nonce: Mapped[int] = mapped_column(Integer, nullable=False)
    block_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False,
    )
    tourist_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<BlockchainBlock idx={self.block_index} "
            f"event={self.event_type!r} hash={self.block_hash[:12]}…>"
        )


# ---------------------------------------------------------------------------
# 8. AnomalyLog
# ---------------------------------------------------------------------------

class AnomalyLog(Base):
    """ML-detected behavioural anomaly for a tourist."""

    __tablename__ = "anomaly_logs"
    __table_args__ = (
        {"comment": "ML-detected tourist anomalies"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    tourist_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("tourists.id"), nullable=False,
    )
    anomaly_type: Mapped[str] = mapped_column(
        String(32), nullable=False,
        comment=(
            "location_dropout | erratic_movement | prolonged_stillness | "
            "route_deviation | night_remote | rapid_battery_drain"
        ),
    )
    severity: Mapped[str] = mapped_column(
        String(8), nullable=False,
        comment="low | medium | high | critical",
    )
    anomaly_score: Mapped[float] = mapped_column(
        Float, nullable=False, comment="Score 0-100",
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    details: Mapped[str] = mapped_column(
        Text, nullable=False, comment="JSON blob with extra context",
    )
    is_acknowledged: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )

    # -- relationships -------------------------------------------------------
    tourist: Mapped["Tourist"] = relationship(back_populates="anomaly_logs")

    def __repr__(self) -> str:
        return (
            f"<AnomalyLog id={self.id!s} type={self.anomaly_type!r} "
            f"severity={self.severity!r}>"
        )


# ---------------------------------------------------------------------------
# 9. LocationPing
# ---------------------------------------------------------------------------

class LocationPing(Base):
    """Real-time GPS / network location ping from a tourist device."""

    __tablename__ = "location_pings"
    __table_args__ = (
        {"comment": "Real-time GPS pings from tourist devices"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    tourist_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tourists.id"),
        nullable=False,
        index=True,
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    altitude_m: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True,
    )
    speed_kmh: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True,
    )
    battery_level: Mapped[int] = mapped_column(Integer, nullable=False)
    accuracy_m: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True,
    )
    source: Mapped[str] = mapped_column(
        String(8), nullable=False, default="gps",
        comment="gps | network | ble",
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        index=True,
    )

    # -- relationships -------------------------------------------------------
    tourist: Mapped["Tourist"] = relationship(back_populates="location_pings")

    def __repr__(self) -> str:
        return (
            f"<LocationPing id={self.id!s} tourist={self.tourist_id!s} "
            f"src={self.source!r}>"
        )


# ---------------------------------------------------------------------------
# 10. EFIR
# ---------------------------------------------------------------------------

class EFIR(Base):
    """Electronic First Information Report generated from an SOS alert."""

    __tablename__ = "efirs"
    __table_args__ = (
        {"comment": "E-FIR reports linked to SOS alerts"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
    )
    alert_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("sos_alerts.id"), nullable=False,
    )
    tourist_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("tourists.id"), nullable=False,
    )
    fir_number: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False,
        comment="Auto-generated like EFIR-2025-XXXX",
    )
    incident_type: Mapped[str] = mapped_column(
        String(64), nullable=False,
    )
    incident_description: Mapped[str] = mapped_column(
        Text, nullable=False,
    )
    location_details: Mapped[str] = mapped_column(
        Text, nullable=False,
    )
    evidence_hash: Mapped[str] = mapped_column(
        String(64), nullable=False,
        comment="Blockchain evidence reference hash",
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="generated",
        comment="generated | submitted | under_investigation | closed",
    )
    pdf_url: Mapped[Optional[str]] = mapped_column(
        String(512), nullable=True,
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    # -- relationships -------------------------------------------------------
    alert: Mapped["SOSAlert"] = relationship(back_populates="efirs")
    tourist: Mapped["Tourist"] = relationship(back_populates="efirs")

    def __repr__(self) -> str:
        return (
            f"<EFIR fir={self.fir_number!r} type={self.incident_type!r} "
            f"status={self.status!r}>"
        )
