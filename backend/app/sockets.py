"""Sentrix v2 — Socket.IO Real-Time Server.

Provides real-time WebSocket communication between the backend
and the Authority Dashboard. When an SOS alert is triggered via REST,
it is broadcast to all connected dashboard clients instantly.
"""

from __future__ import annotations

import logging

import socketio

from app.config import get_settings

logger = logging.getLogger("sentrix.sockets")

settings = get_settings()

# ── Create Async Socket.IO Server ───────────────────────────────────────
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=settings.allowed_origins_list or ["*"],
    logger=False,
    engineio_logger=False,
)

# ── Wrap in ASGI app for mounting on FastAPI ────────────────────────────
sio_app = socketio.ASGIApp(sio, socketio_path="socket.io")


# ── Connection Events ───────────────────────────────────────────────────
@sio.event
async def connect(sid, environ):
    """Fired when a dashboard client connects."""
    logger.info("🔌 Dashboard client connected: %s", sid)
    await sio.emit("server_message", {"message": "Connected to Sentrix v2 Command Center"}, to=sid)


@sio.event
async def disconnect(sid):
    """Fired when a dashboard client disconnects."""
    logger.info("🔌 Dashboard client disconnected: %s", sid)


# ── Broadcast Helpers ───────────────────────────────────────────────────
async def broadcast_sos(data: dict) -> None:
    """Broadcast a new SOS alert to ALL connected dashboard clients.

    Args:
        data: Dict containing alert details (id, tourist_id, lat, lng, etc.)
    """
    logger.info("📡 Broadcasting SOS alert to all dashboard clients: tourist=%s", data.get("tourist_id"))
    await sio.emit("new_sos_alert", data)


async def broadcast_location_update(data: dict) -> None:
    """Broadcast a tourist location update to all connected dashboards.

    Args:
        data: Dict containing location details (tourist_id, lat, lng, risk_score)
    """
    await sio.emit("location_update", data)


async def broadcast_anomaly(data: dict) -> None:
    """Broadcast an anomaly detection event to all connected dashboards.

    Args:
        data: Dict containing anomaly details (tourist_id, type, description)
    """
    logger.warning("📡 Broadcasting anomaly to dashboards: tourist=%s", data.get("tourist_id"))
    await sio.emit("anomaly_detected", data)
