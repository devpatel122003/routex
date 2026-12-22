import random

import pytest

from routex.graph import Graph


def random_case(seed, n=7, p=0.35, zero_fare=0.15, missing_fare=0.1, dup=0.1):
    rng = random.Random(seed)
    ids = [chr(ord("A") + i) for i in range(n)]
    points = {a: (round(rng.uniform(-10, 10), 3), round(rng.uniform(-10, 10), 3)) for a in ids}
    edges = []
    for a in ids:
        for b in ids:
            if a != b and rng.random() < p:
                f = (
                    None
                    if rng.random() < missing_fare
                    else (0 if rng.random() < zero_fare else rng.randint(1, 20))
                )
                edges.append((a, b, f))
                if rng.random() < dup:
                    edges.append((a, b, None if f is None else f + rng.randint(0, 3)))
    return points, edges


@pytest.fixture
def case():
    return random_case


def make(points, edges, **kw):
    return Graph(points, edges, version=None, **kw)
