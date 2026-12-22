"""Immutable graph snapshots.

A snapshot never changes after construction. Closures, range and stop caps are
query constraints, not graph edits, so a cached answer can never describe a
different network than the one it is keyed to (see docs/DESIGN.md).

Modes
-----
``synthetic_fare``  directed legs supplied by the caller with synthetic fares
                    (the bundled teaching graph and the seeded benchmark graphs)
``observed``        directed legs imported from a local, licensed dataset;
                    only legs present in the file exist
``range_only``      no stored legs: any two airports within the range are
                    joined by a *simulated* geographic leg, found through a
                    spatial grid, never materialised as all pairs
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import threading
from array import array
from collections.abc import Iterable, Mapping
from types import MappingProxyType

from . import search
from .cache import RouteCache
from .geo import distance, is_number, validate_point
from .landmarks import Landmarks
from .spatial import GridIndex

MODES = ("observed", "synthetic_fare", "range_only")
_ID = re.compile(r"^[A-Za-z0-9_-]{1,16}$")
NO_FARE = math.nan


def validate_id(value: object) -> str:
    if not isinstance(value, str) or not _ID.match(value):
        raise ValueError(f"airport id must match {_ID.pattern}, got {value!r}")
    return value


def validate_fare(value: object) -> float | None:
    if value is None:
        return None
    if not is_number(value) or value < 0:  # type: ignore[operator]
        raise ValueError(f"fare must be a finite non-negative number, got {value!r}")
    return value  # type: ignore[return-value]


class Graph:
    """Directed airport graph with compact CSR adjacency in both directions."""

    def __init__(
        self,
        points: Mapping[str, tuple[float, float]],
        edges: Iterable[tuple[str, str, float | None]] = (),
        version: str | None = "fixture-1",
        *,
        mode: str = "synthetic_fare",
        names: Mapping[str, str] | None = None,
        fare_currency: str | None = "SYN",
        meta: Mapping[str, object] | None = None,
        cache_size: int = 512,
        cell_deg: float = 5.0,
    ):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.mode = mode
        self.simulated = mode == "range_only"
        ids = sorted(validate_id(k) for k in points)
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate airport id")
        self.ids: tuple[str, ...] = tuple(ids)
        self.index = MappingProxyType({a: i for i, a in enumerate(ids)})
        self.coords = tuple(validate_point(*points[a]) for a in ids)
        self.points = MappingProxyType(dict(zip(ids, self.coords)))
        self.names = MappingProxyType(dict(names or {}))
        self.fare_currency = fare_currency
        self.meta = MappingProxyType(dict(meta or {}))

        self.self_loops_dropped = 0
        rows: list[tuple[int, int, float, float]] = []
        seen = set()
        for edge in edges:
            if mode == "range_only":
                raise ValueError("range_only graphs take no edge list")
            a, b, f = edge
            if a not in self.index or b not in self.index:
                raise ValueError(f"edge {a}->{b} references an unknown airport")
            fare = validate_fare(f)
            if a == b:  # v1 accepted these; they can never shorten a route
                self.self_loops_dropped += 1
                continue
            i, j = self.index[a], self.index[b]
            key = (i, j, fare)
            if key in seen:  # exact duplicates collapse, as in v1
                continue
            seen.add(key)
            w = distance(self.coords[i], self.coords[j])
            rows.append((i, j, w, NO_FARE if fare is None else float(fare)))
        self.edge_count = len(rows)
        self._fwd = _csr(len(ids), rows, lambda r: (r[0], r[1]))
        self._rev = _csr(len(ids), rows, lambda r: (r[1], r[0]))
        # Proven fare lower bound for A*: every fare >= rho * leg km, so
        # rho * great-circle(remaining) never overestimates a fare total.
        ratios = [r[3] / r[2] for r in rows if r[3] == r[3] and r[2] > 0]
        self.fare_per_km_floor = min(ratios) * (1 - 1e-9) if ratios else 0.0
        self.grid = GridIndex(self.coords, cell_deg) if mode == "range_only" else None
        self.version = version or self.content_hash()
        self.solve = RouteCache(cache_size)  # name kept: v1 callers use solve.cache_clear()
        self._landmarks: dict[str, Landmarks] = {}
        self._landmark_lock = threading.Lock()

    def landmarks(self, objective: str) -> Landmarks:
        """ALT landmark distances for this snapshot, computed once on first use."""
        if self.simulated:
            raise ValueError("alt needs stored legs; range-only graphs have none")
        with self._landmark_lock:
            if objective not in self._landmarks:
                self._landmarks[objective] = Landmarks(self, objective)
            return self._landmarks[objective]

    # -- adjacency -------------------------------------------------------
    def out_edges(self, i: int, radius: float = math.inf):
        """(j, km, fare-or-nan) for legs leaving i. Range-only uses the grid."""
        if self.grid is not None:
            lat, lon = self.coords[i]
            return [(j, d, NO_FARE) for j, d in self.grid.query(lat, lon, radius) if j != i]
        off, tgt, km, fare = self._fwd
        return [(tgt[k], km[k], fare[k]) for k in range(off[i], off[i + 1])]

    def in_edges(self, j: int, radius: float = math.inf):
        """(i, km, fare-or-nan) for legs entering j (range-only legs are symmetric)."""
        if self.grid is not None:
            return self.out_edges(j, radius)
        off, src, km, fare = self._rev
        return [(src[k], km[k], fare[k]) for k in range(off[j], off[j + 1])]

    def edges(self):
        """Stored directed legs as (origin, destination, km, fare|None)."""
        off, tgt, km, fare = self._fwd
        for i in range(len(self.ids)):
            for k in range(off[i], off[i + 1]):
                f = fare[k]
                yield self.ids[i], self.ids[tgt[k]], km[k], (None if f != f else f)

    def content_hash(self) -> str:
        payload = json.dumps(
            [self.mode, self.ids, self.coords, sorted(self.edges())],
            separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode()).hexdigest()[:12]

    def describe(self) -> dict:
        return {
            "version": self.version,
            "mode": self.mode,
            "simulated_legs": self.simulated,
            "airport_count": len(self.ids),
            "leg_count": None if self.simulated else self.edge_count,
            "fare_currency": None if self.simulated else self.fare_currency,
            **dict(self.meta),
        }

    # -- queries (implemented in routex.search) --------------------------
    def route(
        self,
        origin,
        destination,
        algorithm="dijkstra",
        objective="distance",
        closed=(),
        range=6000,
        max_stops=None,
        trace=None,
    ):  # noqa: A002
        return search.route(
            self, origin, destination, algorithm, objective, closed, range, max_stops, trace
        )

    def alternatives(
        self, origin, destination, k=3, objective="distance", closed=(), range=6000, max_stops=None
    ):  # noqa: A002
        return search.alternatives(
            self, origin, destination, k, objective, closed, range, max_stops
        )

    def pareto(self, origin, destination, closed=(), range=6000, max_stops=None, max_labels=20000):  # noqa: A002
        return search.pareto(self, origin, destination, closed, range, max_stops, max_labels)


def _csr(n, rows, key):
    """Sort rows by (from, to) and pack into offset/target/km/fare arrays."""
    ordered = sorted(rows, key=lambda r: (*key(r), r[3] if r[3] == r[3] else math.inf))
    off = array("l", [0] * (n + 1))
    tgt, km, fare = array("l"), array("d"), array("d")
    for r in ordered:
        a, b = key(r)
        off[a + 1] += 1
        tgt.append(b)
        km.append(r[2])
        fare.append(r[3])
    for i in range(n):
        off[i + 1] += off[i]
    return off, tgt, km, fare
