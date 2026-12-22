"""Seeded synthetic graphs for benchmarks and the larger demo graph.

Construction (documented in BENCHMARKS.md):

1. ``n`` airports uniformly distributed on the sphere (so some sit near the
   poles and across the antimeridian).
2. A neighbourhood radius chosen so a cap holds ``candidates`` airports on
   average: 1 - cos(theta) = 2 * candidates / n.
3. Each airport gets up to ``out_degree`` directed legs to airports drawn at
   random from its neighbourhood. Legs are not mirrored, so the graph is
   asymmetric and some pairs are unreachable.
4. Synthetic fares: 40 + 0.09 * km * U(0.7, 1.4), rounded to cents, in the
   synthetic unit SYN. They are not prices.
"""

from __future__ import annotations

import math
import random

from .geo import EARTH_RADIUS_KM
from .graph import Graph
from .spatial import GridIndex


def synthetic_graph(
    n: int,
    seed: int = 7,
    out_degree: int = 4,
    candidates: int = 12,
    cache_size: int = 512,
    mode: str = "synthetic_fare",
) -> Graph:
    if n < 2:
        raise ValueError("n must be at least 2")
    rng = random.Random(seed)
    width = len(str(n - 1))
    ids = [f"S{i:0{width}d}" for i in range(n)]
    coords = []
    for _ in ids:
        lat = math.degrees(math.asin(2 * rng.random() - 1))
        lon = rng.random() * 360 - 180
        coords.append((round(lat, 6), round(lon, 6)))
    points = dict(zip(ids, coords))
    radius_km = EARTH_RADIUS_KM * math.acos(max(-1.0, 1 - 2 * candidates / n))
    meta = {
        "name": f"synthetic-{n}",
        "seed": seed,
        "out_degree": out_degree,
        "candidates": candidates,
        "radius_km": round(radius_km, 3),
        "source": "routex.synth (seeded random geometric graph)",
        "license": "generated, no third-party data",
    }
    if mode == "range_only":
        return Graph(
            points,
            (),
            version=None,
            mode=mode,
            fare_currency=None,
            meta=meta,
            cache_size=cache_size,
        )
    grid = GridIndex(
        coords, cell_deg=max(1.0, min(30.0, math.degrees(radius_km / EARTH_RADIUS_KM)))
    )
    edges = []
    for i, (lat, lon) in enumerate(coords):
        near = [j for j, _ in grid.query(lat, lon, radius_km) if j != i]
        for j in rng.sample(near, min(out_degree, len(near))):
            km = _km(coords[i], coords[j])
            fare = round(40 + 0.09 * km * rng.uniform(0.7, 1.4), 2)
            edges.append((ids[i], ids[j], fare))
    return Graph(points, edges, version=None, mode=mode, meta=meta, cache_size=cache_size)


def _km(a, b):
    from .geo import distance

    return distance(a, b)
