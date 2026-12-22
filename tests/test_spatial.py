import math
import random

import pytest

from routex.geo import distance
from routex.spatial import GridIndex, brute_force


def _points(rng, n):
    pts = []
    for _ in range(n):
        kind = rng.random()
        if kind < 0.2:  # near a pole
            lat = rng.choice([1, -1]) * rng.uniform(85, 90)
            lon = rng.uniform(-180, 180)
        elif kind < 0.4:  # near the antimeridian
            lat = rng.uniform(-70, 70)
            lon = rng.choice([1, -1]) * rng.uniform(175, 180)
        else:
            lat = math.degrees(math.asin(rng.uniform(-1, 1)))
            lon = rng.uniform(-180, 180)
        pts.append((lat, lon))
    return pts


@pytest.mark.parametrize("cell", [1.0, 5.0, 17.0, 45.0])
@pytest.mark.parametrize("seed", range(6))
def test_grid_matches_brute_force(seed, cell):
    rng = random.Random(seed)
    pts = _points(rng, 400)
    grid = GridIndex(pts, cell)
    for _ in range(60):
        q = rng.choice(pts) if rng.random() < 0.5 else _points(rng, 1)[0]
        radius = rng.choice([10, 150, 700, 2500, 9000, 20100])
        assert grid.query(*q, radius) == brute_force(pts, *q, radius)


def test_exact_boundary_candidates_are_kept():
    pts = [(0.0, 179.9), (0.0, -179.9), (89.9, 0.0), (89.9, 180.0), (-90.0, 0.0)]
    grid = GridIndex(pts, 5.0)
    for p in pts:
        for j, q in enumerate(pts):
            d = distance(p, q)
            hits = {k for k, _ in grid.query(*p, d)}
            assert j in hits, (p, q, d)


def test_antimeridian_neighbours_found():
    pts = [(10.0, 179.5), (10.0, -179.5), (10.0, 0.0)]
    hits = GridIndex(pts, 2.0).query(10.0, 179.5, 200)
    assert [i for i, _ in hits] == [0, 1]
