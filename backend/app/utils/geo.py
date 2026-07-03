"""Sentrix v2 — Geospatial utilities.

Provides Haversine-based distance calculations, 20+ real Indian danger
zones (heavily focused on Northeast India / MoDoNER), emergency-unit
look-ups, altitude estimation, and GeoJSON export.
"""

from __future__ import annotations

import math
import logging
from typing import Optional

logger = logging.getLogger("sentrix.geo")

EARTH_RADIUS_KM: float = 6371.0

# ═══════════════════════════════════════════════════════════════════════════
# DANGER ZONES — 20 real locations across India
# ═══════════════════════════════════════════════════════════════════════════

DANGER_ZONES: list[dict] = [
    # ── Northeast India (MoDoNER focus) ──────────────────────────────────
    {
        "name": "Sela Pass",
        "type": "high_altitude",
        "region": "Arunachal Pradesh",
        "state": "Arunachal Pradesh",
        "center": [27.5025, 92.1122],
        "altitude_m": 4170,
        "radius_km": 5,
        "risk_multiplier": 1.6,
        "color": "#dc2626",
    },
    {
        "name": "Tawang Monastery Trail",
        "type": "steep_terrain",
        "region": "Arunachal Pradesh",
        "state": "Arunachal Pradesh",
        "center": [27.5860, 91.8596],
        "altitude_m": 3048,
        "radius_km": 3,
        "risk_multiplier": 1.3,
        "color": "#ea580c",
    },
    {
        "name": "Bum La Pass",
        "type": "border_area",
        "region": "Arunachal Pradesh",
        "state": "Arunachal Pradesh",
        "center": [27.7200, 91.9500],
        "altitude_m": 4633,
        "radius_km": 6,
        "risk_multiplier": 1.8,
        "color": "#dc2626",
    },
    {
        "name": "Cherrapunji Living Root Bridges",
        "type": "monsoon_landslide",
        "region": "Meghalaya",
        "state": "Meghalaya",
        "center": [25.2725, 91.7320],
        "altitude_m": 1300,
        "radius_km": 4,
        "risk_multiplier": 1.4,
        "color": "#ea580c",
    },
    {
        "name": "Mawsynram Caves",
        "type": "cave_system",
        "region": "Meghalaya",
        "state": "Meghalaya",
        "center": [25.2975, 91.5826],
        "altitude_m": 1400,
        "radius_km": 3,
        "risk_multiplier": 1.5,
        "color": "#dc2626",
    },
    {
        "name": "Dawki River Border",
        "type": "river_crossing",
        "region": "Meghalaya",
        "state": "Meghalaya",
        "center": [25.1870, 92.0191],
        "altitude_m": 50,
        "radius_km": 2,
        "risk_multiplier": 1.3,
        "color": "#f59e0b",
    },
    {
        "name": "Dzukou Valley",
        "type": "remote_wilderness",
        "region": "Nagaland",
        "state": "Nagaland",
        "center": [25.5586, 93.9925],
        "altitude_m": 2452,
        "radius_km": 5,
        "risk_multiplier": 1.5,
        "color": "#dc2626",
    },
    {
        "name": "Japfu Peak",
        "type": "high_altitude",
        "region": "Nagaland",
        "state": "Nagaland",
        "center": [25.5517, 94.0244],
        "altitude_m": 3048,
        "radius_km": 3,
        "risk_multiplier": 1.4,
        "color": "#ea580c",
    },
    {
        "name": "Loktak Lake",
        "type": "water_hazard",
        "region": "Manipur",
        "state": "Manipur",
        "center": [24.5500, 93.8000],
        "altitude_m": 768,
        "radius_km": 6,
        "risk_multiplier": 1.3,
        "color": "#f59e0b",
    },
    {
        "name": "Nathu La Pass",
        "type": "extreme_altitude",
        "region": "Sikkim",
        "state": "Sikkim",
        "center": [27.3867, 88.8333],
        "altitude_m": 4310,
        "radius_km": 4,
        "risk_multiplier": 1.7,
        "color": "#dc2626",
    },
    {
        "name": "Gurudongmar Lake",
        "type": "extreme_altitude",
        "region": "Sikkim",
        "state": "Sikkim",
        "center": [27.9833, 88.7167],
        "altitude_m": 5183,
        "radius_km": 5,
        "risk_multiplier": 1.9,
        "color": "#dc2626",
    },
    {
        "name": "Tsomgo Lake",
        "type": "high_altitude",
        "region": "Sikkim",
        "state": "Sikkim",
        "center": [27.3750, 88.7650],
        "altitude_m": 3753,
        "radius_km": 3,
        "risk_multiplier": 1.4,
        "color": "#ea580c",
    },
    {
        "name": "Kaziranga National Park",
        "type": "wildlife_zone",
        "region": "Assam",
        "state": "Assam",
        "center": [26.5775, 93.1711],
        "altitude_m": 60,
        "radius_km": 10,
        "risk_multiplier": 1.3,
        "color": "#f59e0b",
    },
    {
        "name": "Majuli Island Flood Zone",
        "type": "flood_zone",
        "region": "Assam",
        "state": "Assam",
        "center": [26.9500, 94.1667],
        "altitude_m": 85,
        "radius_km": 8,
        "risk_multiplier": 1.4,
        "color": "#ea580c",
    },
    # ── Other Indian States ──────────────────────────────────────────────
    {
        "name": "Rohtang Pass",
        "type": "avalanche",
        "region": "Himachal Pradesh",
        "state": "Himachal Pradesh",
        "center": [32.3722, 77.2478],
        "altitude_m": 3978,
        "radius_km": 5,
        "risk_multiplier": 1.5,
        "color": "#dc2626",
    },
    {
        "name": "Solang Valley",
        "type": "steep_terrain",
        "region": "Himachal Pradesh",
        "state": "Himachal Pradesh",
        "center": [32.3167, 77.1500],
        "altitude_m": 2560,
        "radius_km": 3,
        "risk_multiplier": 1.3,
        "color": "#ea580c",
    },
    {
        "name": "Dudhsagar Falls",
        "type": "waterfall_hazard",
        "region": "Goa",
        "state": "Goa",
        "center": [15.3144, 74.3143],
        "altitude_m": 310,
        "radius_km": 2,
        "risk_multiplier": 1.3,
        "color": "#f59e0b",
    },
    {
        "name": "Thar Desert",
        "type": "extreme_heat",
        "region": "Rajasthan",
        "state": "Rajasthan",
        "center": [26.7900, 70.9300],
        "altitude_m": 200,
        "radius_km": 15,
        "risk_multiplier": 1.4,
        "color": "#ea580c",
    },
    {
        "name": "Munnar Tea Estates",
        "type": "fog_landslide",
        "region": "Kerala",
        "state": "Kerala",
        "center": [10.0889, 77.0595],
        "altitude_m": 1600,
        "radius_km": 5,
        "risk_multiplier": 1.3,
        "color": "#f59e0b",
    },
    {
        "name": "Alleppey Backwaters",
        "type": "flood_zone",
        "region": "Kerala",
        "state": "Kerala",
        "center": [9.4981, 76.3388],
        "altitude_m": 3,
        "radius_km": 6,
        "risk_multiplier": 1.2,
        "color": "#f59e0b",
    },
]

# ═══════════════════════════════════════════════════════════════════════════
# EMERGENCY UNITS — 18 real units across India
# ═══════════════════════════════════════════════════════════════════════════

EMERGENCY_UNITS: list[dict] = [
    {
        "id": "UNIT-AP-001",
        "name": "Tawang Police Station",
        "type": "police",
        "state": "Arunachal Pradesh",
        "latitude": 27.5863,
        "longitude": 91.8596,
        "contact": "112",
    },
    {
        "id": "UNIT-AP-002",
        "name": "Bomdila SDRF",
        "type": "sdrf",
        "state": "Arunachal Pradesh",
        "latitude": 27.2645,
        "longitude": 92.4159,
        "contact": "112",
    },
    {
        "id": "UNIT-ML-001",
        "name": "Cherrapunji Police",
        "type": "police",
        "state": "Meghalaya",
        "latitude": 25.2726,
        "longitude": 91.7320,
        "contact": "112",
    },
    {
        "id": "UNIT-ML-002",
        "name": "Shillong SDRF",
        "type": "sdrf",
        "state": "Meghalaya",
        "latitude": 25.5788,
        "longitude": 91.8933,
        "contact": "112",
    },
    {
        "id": "UNIT-NL-001",
        "name": "Kohima Police",
        "type": "police",
        "state": "Nagaland",
        "latitude": 25.6701,
        "longitude": 94.1077,
        "contact": "112",
    },
    {
        "id": "UNIT-MN-001",
        "name": "Imphal Police",
        "type": "police",
        "state": "Manipur",
        "latitude": 24.8170,
        "longitude": 93.9368,
        "contact": "112",
    },
    {
        "id": "UNIT-SK-001",
        "name": "Gangtok Police",
        "type": "police",
        "state": "Sikkim",
        "latitude": 27.3389,
        "longitude": 88.6065,
        "contact": "112",
    },
    {
        "id": "UNIT-SK-002",
        "name": "Sikkim SDRF",
        "type": "sdrf",
        "state": "Sikkim",
        "latitude": 27.3500,
        "longitude": 88.6120,
        "contact": "112",
    },
    {
        "id": "UNIT-AS-001",
        "name": "Kaziranga Range Office",
        "type": "forest",
        "state": "Assam",
        "latitude": 26.5775,
        "longitude": 93.1711,
        "contact": "112",
    },
    {
        "id": "UNIT-AS-002",
        "name": "Jorhat SDRF",
        "type": "sdrf",
        "state": "Assam",
        "latitude": 26.7509,
        "longitude": 94.2037,
        "contact": "112",
    },
    {
        "id": "UNIT-HP-001",
        "name": "Manali Police Station",
        "type": "police",
        "state": "Himachal Pradesh",
        "latitude": 32.2396,
        "longitude": 77.1887,
        "contact": "112",
    },
    {
        "id": "UNIT-HP-002",
        "name": "Himachal SDRF Manali",
        "type": "sdrf",
        "state": "Himachal Pradesh",
        "latitude": 32.2432,
        "longitude": 77.1892,
        "contact": "112",
    },
    {
        "id": "UNIT-GA-001",
        "name": "Goa Police Ponda",
        "type": "police",
        "state": "Goa",
        "latitude": 15.4000,
        "longitude": 74.0100,
        "contact": "112",
    },
    {
        "id": "UNIT-RJ-001",
        "name": "Jaisalmer Police",
        "type": "police",
        "state": "Rajasthan",
        "latitude": 26.9157,
        "longitude": 70.9083,
        "contact": "112",
    },
    {
        "id": "UNIT-KL-001",
        "name": "Munnar Police",
        "type": "police",
        "state": "Kerala",
        "latitude": 10.0889,
        "longitude": 77.0595,
        "contact": "112",
    },
    {
        "id": "UNIT-KL-002",
        "name": "Kerala SDRF Idukki",
        "type": "sdrf",
        "state": "Kerala",
        "latitude": 9.8494,
        "longitude": 76.9710,
        "contact": "112",
    },
    {
        "id": "UNIT-NDRF-001",
        "name": "NDRF 1st Battalion",
        "type": "ndrf",
        "state": "Assam",
        "latitude": 26.1445,
        "longitude": 91.7362,
        "contact": "112",
    },
    {
        "id": "UNIT-NDRF-002",
        "name": "NDRF 12th Battalion",
        "type": "ndrf",
        "state": "Arunachal Pradesh",
        "latitude": 27.0844,
        "longitude": 93.6053,
        "contact": "112",
    },
]


# ═══════════════════════════════════════════════════════════════════════════
# CORE FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════


def haversine_km(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    """Calculate the great-circle distance between two points on Earth.

    Uses the `Haversine formula <https://en.wikipedia.org/wiki/Haversine_formula>`_.

    Parameters
    ----------
    lat1, lon1:
        Latitude / longitude of the first point in **decimal degrees**.
    lat2, lon2:
        Latitude / longitude of the second point in **decimal degrees**.

    Returns
    -------
    float
        Distance in **kilometres**.
    """
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_KM * c


def find_nearest_danger_zone(
    lat: float,
    lon: float,
) -> Optional[dict]:
    """Return the closest danger zone to the given coordinates.

    The returned dict is a **copy** of the zone record augmented with a
    ``distance_km`` key.  Returns ``None`` if no danger zones are
    configured.
    """
    if not DANGER_ZONES:
        logger.warning("DANGER_ZONES registry is empty")
        return None

    nearest: Optional[dict] = None
    min_dist = float("inf")

    for zone in DANGER_ZONES:
        z_lat, z_lon = zone["center"]
        dist = haversine_km(lat, lon, z_lat, z_lon)
        if dist < min_dist:
            min_dist = dist
            nearest = {**zone, "distance_km": round(dist, 2)}

    logger.debug(
        "Nearest danger zone to (%.4f, %.4f): %s (%.2f km)",
        lat,
        lon,
        nearest["name"] if nearest else "N/A",
        min_dist,
    )
    return nearest


def is_in_danger_zone(
    lat: float,
    lon: float,
    buffer_km: float = 2.0,
) -> tuple[bool, list[dict]]:
    """Check whether a point falls within any danger zone.

    A point is considered "inside" a zone when its distance from the
    zone centre is less than ``zone.radius_km + buffer_km``.

    Parameters
    ----------
    lat, lon:
        Point to check (decimal degrees).
    buffer_km:
        Extra buffer added to every zone radius (default **2 km**).

    Returns
    -------
    tuple[bool, list[dict]]
        A two-element tuple: the first element is ``True`` if the point
        is inside **at least one** zone; the second element is the list
        of matched zones (each augmented with ``distance_km``).
    """
    matched: list[dict] = []

    for zone in DANGER_ZONES:
        z_lat, z_lon = zone["center"]
        dist = haversine_km(lat, lon, z_lat, z_lon)
        effective_radius = zone["radius_km"] + buffer_km
        if dist <= effective_radius:
            matched.append({**zone, "distance_km": round(dist, 2)})

    in_zone = len(matched) > 0
    if in_zone:
        logger.info(
            "Point (%.4f, %.4f) is inside %d danger zone(s): %s",
            lat,
            lon,
            len(matched),
            ", ".join(z["name"] for z in matched),
        )
    return in_zone, matched


def find_nearest_emergency_unit(
    lat: float,
    lon: float,
) -> dict:
    """Return the single closest emergency unit to the given point.

    The returned dict is augmented with ``distance_km``.

    Raises
    ------
    ValueError
        If ``EMERGENCY_UNITS`` is empty.
    """
    if not EMERGENCY_UNITS:
        raise ValueError("EMERGENCY_UNITS registry is empty")

    nearest: dict = {}
    min_dist = float("inf")

    for unit in EMERGENCY_UNITS:
        dist = haversine_km(lat, lon, unit["latitude"], unit["longitude"])
        if dist < min_dist:
            min_dist = dist
            nearest = {**unit, "distance_km": round(dist, 2)}

    logger.debug(
        "Nearest emergency unit to (%.4f, %.4f): %s (%.2f km)",
        lat,
        lon,
        nearest.get("name", "N/A"),
        min_dist,
    )
    return nearest


def find_emergency_units_in_range(
    lat: float,
    lon: float,
    range_km: float = 50.0,
) -> list[dict]:
    """Return all emergency units within *range_km* of the given point.

    Results are sorted by distance (ascending).
    """
    units_in_range: list[dict] = []

    for unit in EMERGENCY_UNITS:
        dist = haversine_km(lat, lon, unit["latitude"], unit["longitude"])
        if dist <= range_km:
            units_in_range.append({**unit, "distance_km": round(dist, 2)})

    units_in_range.sort(key=lambda u: u["distance_km"])
    logger.debug(
        "Found %d emergency unit(s) within %.1f km of (%.4f, %.4f)",
        len(units_in_range),
        range_km,
        lat,
        lon,
    )
    return units_in_range


def estimate_altitude(lat: float, lon: float) -> float:
    """Estimate altitude at a point from the nearest danger-zone record.

    This is a **rough** heuristic — it returns the ``altitude_m`` of the
    closest danger zone.  For production use, prefer a proper DEM or an
    elevation API.

    Returns
    -------
    float
        Estimated altitude in **metres**.  Returns ``0.0`` when no zones
        are available.
    """
    nearest = find_nearest_danger_zone(lat, lon)
    if nearest is None:
        logger.warning(
            "Cannot estimate altitude — no danger zones configured"
        )
        return 0.0

    altitude = float(nearest["altitude_m"])
    logger.debug(
        "Estimated altitude at (%.4f, %.4f): %.0f m (from %s, %.2f km away)",
        lat,
        lon,
        altitude,
        nearest["name"],
        nearest["distance_km"],
    )
    return altitude


# ═══════════════════════════════════════════════════════════════════════════
# GeoJSON & QUERY HELPERS
# ═══════════════════════════════════════════════════════════════════════════


def get_danger_zones_geojson() -> dict:
    """Return all danger zones as a GeoJSON ``FeatureCollection``.

    Each zone is represented as a *Point* feature with all metadata
    stored in ``properties``.
    """
    features: list[dict] = []

    for zone in DANGER_ZONES:
        lat, lon = zone["center"]
        feature: dict = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [lon, lat],  # GeoJSON is [lng, lat]
            },
            "properties": {
                "name": zone["name"],
                "zone_type": zone["type"],
                "region": zone["region"],
                "state": zone["state"],
                "altitude_m": zone["altitude_m"],
                "radius_km": zone["radius_km"],
                "risk_multiplier": zone["risk_multiplier"],
                "color": zone["color"],
            },
        }
        features.append(feature)

    geojson: dict = {
        "type": "FeatureCollection",
        "features": features,
    }
    logger.debug(
        "Generated GeoJSON FeatureCollection with %d features",
        len(features),
    )
    return geojson


def get_zones_by_state(state: str) -> list[dict]:
    """Return all danger zones belonging to the given *state*.

    The comparison is **case-insensitive**.
    """
    state_lower = state.lower().strip()
    matched = [
        zone
        for zone in DANGER_ZONES
        if zone["state"].lower() == state_lower
    ]
    logger.debug(
        "Found %d danger zone(s) in state '%s'",
        len(matched),
        state,
    )
    return matched
