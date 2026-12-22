"""Great-circle geometry. Coordinates are (latitude, longitude) in degrees, distances in km."""

from __future__ import annotations

import math

EARTH_RADIUS_KM = 6371.0
EARTH_DIAMETER_KM = 2 * EARTH_RADIUS_KM  # 12742, the constant used since v1


def distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Haversine distance in km. Unchanged from v1 so range-boundary checks stay exact."""
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    return EARTH_DIAMETER_KM * math.asin(
        min(
            1,
            math.sqrt(
                math.sin((x - u) / 2) ** 2 + math.cos(x) * math.cos(u) * math.sin((y - v) / 2) ** 2
            ),
        )
    )


def is_number(value: object) -> bool:
    """True for finite int/float values; bool is rejected even though it subclasses int."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # an int too large to become a float
        return False


def validate_point(lat: object, lon: object) -> tuple[float, float]:
    if not (is_number(lat) and is_number(lon)):
        raise ValueError(f"coordinates must be finite numbers, got {lat!r}, {lon!r}")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):  # type: ignore[operator]
        raise ValueError(f"coordinates out of range: {lat!r}, {lon!r}")
    return float(lat), float(lon)  # type: ignore[arg-type]


def wrap_lon(lon: float) -> float:
    """Map any longitude into [-180, 180)."""
    return ((lon + 180.0) % 360.0) - 180.0
