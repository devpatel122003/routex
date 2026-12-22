"""Fixed-size latitude/longitude grid for "every airport within r km" lookups.

The grid narrows candidates with a conservative bounding box, then every
candidate is checked with the exact haversine distance, so results match a
brute-force scan exactly (tested near the poles and the antimeridian).
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Sequence

from .geo import EARTH_RADIUS_KM, distance

_PAD_DEG = 1e-7  # guards the bounding box against float rounding; exact check decides


class GridIndex:
    def __init__(self, coords: Sequence[tuple[float, float]], cell_deg: float = 5.0):
        if not (0 < cell_deg <= 180):
            raise ValueError("cell_deg must be in (0, 180]")
        self.coords = coords
        self.cell = cell_deg
        # Snap cell sizes so rows tile 180 degrees and columns tile 360 exactly;
        # otherwise column wrap-around at the antimeridian would be misaligned.
        self.nrows = math.ceil(180 / cell_deg)
        self.ncols = math.ceil(360 / cell_deg)
        self.row_h = 180 / self.nrows
        self.col_w = 360 / self.ncols
        cells: dict[tuple[int, int], list[int]] = defaultdict(list)
        for i, (lat, lon) in enumerate(coords):
            cells[(self._row(lat), self._col(lon))].append(i)
        self.cells = {k: tuple(v) for k, v in cells.items()}

    def _row(self, lat: float) -> int:
        return min(self.nrows - 1, max(0, int((lat + 90) // self.row_h)))

    def _col(self, lon: float) -> int:
        return int((lon + 180) // self.col_w) % self.ncols

    def candidate_cells(self, lat: float, lon: float, radius_km: float):
        ang = radius_km / EARTH_RADIUS_KM
        if ang >= math.pi:
            rows, full = range(self.nrows), True
        else:
            dlat = math.degrees(ang) + _PAD_DEG
            lo, hi = lat - dlat, lat + dlat
            rows = range(self._row(max(-90.0, lo)), self._row(min(90.0, hi)) + 1)
            full = lo <= -90 or hi >= 90  # the cap contains a pole
            if not full:
                s = math.sin(ang) / math.cos(math.radians(lat))
                full = s >= 1
        if full:
            cols: Sequence[int] = range(self.ncols)
        else:
            dlon = math.degrees(math.asin(s)) + _PAD_DEG
            c0 = math.floor((lon - dlon + 180) / self.col_w)
            c1 = math.floor((lon + dlon + 180) / self.col_w)
            cols = (
                range(self.ncols)
                if c1 - c0 + 1 >= self.ncols
                else sorted({c % self.ncols for c in range(c0, c1 + 1)})
            )
        for r in rows:
            for c in cols:
                yield r, c

    def query(self, lat: float, lon: float, radius_km: float) -> list[tuple[int, float]]:
        """All (index, km) with km <= radius_km, sorted by index."""
        out = []
        p = (lat, lon)
        for key in self.candidate_cells(lat, lon, radius_km):
            for i in self.cells.get(key, ()):
                d = distance(p, self.coords[i])
                if d <= radius_km:
                    out.append((i, d))
        out.sort()
        return out


def brute_force(
    coords: Sequence[tuple[float, float]], lat: float, lon: float, radius_km: float
) -> list[tuple[int, float]]:
    p = (lat, lon)
    return [(i, d) for i, c in enumerate(coords) if (d := distance(p, c)) <= radius_km]
