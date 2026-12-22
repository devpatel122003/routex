"""ALT lower bounds: A* with landmarks and the triangle inequality.

Pick a few landmark airports L and precompute, once per graph and objective,
d(L, v) and d(v, L) for every airport v over all stored legs. For any v and
target t the triangle inequality gives two lower bounds on d(v, t):

    d(L, t) - d(L, v)        (going L -> v -> t is no shorter than L -> t)
    d(v, L) - d(t, L)        (going v -> t -> L is no shorter than v -> L)

The heuristic is the largest of these over all landmarks, and of the plain
great-circle bound. Each term is consistent, so the maximum is too.

Why closures, range and stop caps keep it valid: they only remove legs. Removing
legs can only lengthen shortest paths, and each bound above already holds for
the full graph, so it still never overestimates on the reduced one.

A bound of +inf is exact information: if v cannot reach a landmark that t
reaches, v cannot reach t at all, and the search skips v.
"""

from __future__ import annotations

import heapq
import math
from array import array

from .geo import distance

INF = math.inf
SAFETY = 1 - 1e-9  # absorbs float summation-order differences between paths


def _sssp(off, nbr, weight, n, source):
    """Plain Dijkstra over one CSR direction; NaN weights mean 'no leg'."""
    dist = array("d", [INF]) * n
    dist[source] = 0.0
    heap = [(0.0, source)]
    while heap:
        d, i = heapq.heappop(heap)
        if d > dist[i]:
            continue
        for k in range(off[i], off[i + 1]):
            w = weight[k]
            if w != w:  # NaN: no fare on this leg
                continue
            nd = d + w
            j = nbr[k]
            if nd < dist[j]:
                dist[j] = nd
                heapq.heappush(heap, (nd, j))
    return dist


def pick(coords, degree, k):
    """Farthest-point selection by great-circle distance, deterministic.

    Start from the airport farthest from the first connected airport, then keep
    adding the airport farthest from every landmark chosen so far. Landmarks on
    the edge of the network give the most useful bounds.
    """
    candidates = [i for i, d in enumerate(degree) if d > 0]
    if not candidates:
        return []
    first = max(candidates, key=lambda i: (distance(coords[i], coords[candidates[0]]), -i))
    chosen = [first]
    near = {i: distance(coords[i], coords[first]) for i in candidates}
    while len(chosen) < min(k, len(candidates)):
        nxt = max(candidates, key=lambda i: (near[i], -i))
        if near[nxt] == 0.0:
            break
        chosen.append(nxt)
        for i in candidates:
            near[i] = min(near[i], distance(coords[i], coords[nxt]))
    return chosen


class Landmarks:
    """Precomputed landmark distances for one graph and one objective."""

    def __init__(self, graph, objective: str, k: int = 8):
        if objective not in ("distance", "fare"):
            raise ValueError("landmarks support the distance and fare objectives")
        n = len(graph.ids)
        f_off, f_tgt, f_km, f_fare = graph._fwd
        r_off, r_src, r_km, r_fare = graph._rev
        fw, rw = (f_km, r_km) if objective == "distance" else (f_fare, r_fare)
        degree = [(f_off[i + 1] - f_off[i]) * (r_off[i + 1] - r_off[i]) for i in range(n)]
        self.objective = objective
        self.airports = pick(graph.coords, degree, k)
        self.from_l = [_sssp(f_off, f_tgt, fw, n, L) for L in self.airports]  # d(L, v)
        self.to_l = [_sssp(r_off, r_src, rw, n, L) for L in self.airports]  # d(v, L)

    def nbytes(self) -> int:
        return sum(a.itemsize * len(a) for a in self.from_l + self.to_l)

    def bound(self, t: int, base=None):
        """Return h(v) for target t: max of the landmark bounds and ``base``."""
        terms = []
        for fl, tl in zip(self.from_l, self.to_l):
            d_lt, d_tl = fl[t], tl[t]
            terms.append((fl if d_lt < INF else None, d_lt, tl if d_tl < INF else None, d_tl))

        def h(v: int) -> float:
            best = base(v) if base else 0.0
            for fl, d_lt, tl, d_tl in terms:
                if fl is not None:
                    x = d_lt - fl[v]  # -inf when L cannot reach v: no information
                    if x > best:
                        best = x
                if tl is not None:
                    y = tl[v] - d_tl  # +inf when v cannot reach L but t can
                    if y > best:
                        best = y
            return best * SAFETY if best < INF else INF

        return h
