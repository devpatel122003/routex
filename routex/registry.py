"""Named graphs served by the app. Built lazily, kept for the process lifetime."""

from __future__ import annotations

import os
from pathlib import Path

from .graph import Graph
from .ingest import load_dataset
from .synth import synthetic_graph

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_DIR = ROOT / "data" / "fixture"
OPENFLIGHTS_DIR = ROOT / "data" / "openflights"  # made by scripts/fetch_openflights.py

_BUILDERS = {
    "fixture": lambda: load_dataset(FIXTURE_DIR)[0],
    "fixture-range": lambda: _range_only_fixture(),
    "synthetic-100": lambda: synthetic_graph(100, seed=7),
    "synthetic-1000": lambda: synthetic_graph(1000, seed=7),
}
_LABELS = {
    "fixture": "Teaching graph: 5 fictional airports, synthetic fares",
    "fixture-range": "Teaching airports, simulated range-only legs",
    "synthetic-100": "Seeded synthetic graph, 100 airports (seed 7)",
    "synthetic-1000": "Seeded synthetic graph, 1,000 airports (seed 7)",
}
_cache: dict[str, Graph] = {}


def _range_only_fixture() -> Graph:
    base = get("fixture")
    return Graph(
        dict(base.points),
        (),
        version="range-1",
        mode="range_only",
        names=dict(base.names),
        fare_currency=None,
    )


def _imported():
    if (OPENFLIGHTS_DIR / "manifest.json").exists():
        _BUILDERS.setdefault("openflights", lambda: load_dataset(OPENFLIGHTS_DIR)[0])
        _LABELS.setdefault(
            "openflights", "OpenFlights real network, routes as of June 2014 (ODbL), no fares"
        )
    folder = os.environ.get("ROUTEX_DATA_DIR")
    if folder:
        _BUILDERS.setdefault("imported", lambda: load_dataset(folder)[0])
        _LABELS.setdefault("imported", f"Local dataset from {Path(folder).name}")


def names() -> list[str]:
    _imported()
    return list(_BUILDERS)


def label(name: str) -> str:
    return _LABELS.get(name, name)


def get(name: str) -> Graph:
    _imported()
    if name not in _BUILDERS:
        raise LookupError(name)
    if name not in _cache:
        _cache[name] = _BUILDERS[name]()
    return _cache[name]
