"""Route search over a Graph snapshot.

Exact solvers
    bfs         fewest legs (FIFO, unit weights)
    dijkstra    distance or fare, non-negative weights (the reference solver)
    astar       distance with the great-circle heuristic; fare with the proven
                fare-per-km floor (zero when any leg is free)
    alt         A* whose bound is also the best landmark triangle-inequality
                bound (routex.landmarks); needs stored legs
    bidijkstra  directed bidirectional Dijkstra for unconstrained requests;
                a stop cap falls back to the reference solver
Baseline
    greedy      always fly to the unvisited neighbour closest to the
                destination; never backtracks, so it can dead-end

With ``max_stops`` the search state is (airport, legs used), so a cheaper but
longer path cannot hide a feasible shorter one.
"""

from __future__ import annotations

import heapq
import math
import time
from builtins import range as _irange
from collections import deque

from .geo import distance, is_number
from .trace import Trace

ALGORITHMS = ("greedy", "dijkstra", "astar", "alt", "bfs", "bidijkstra")
OBJECTIVES = ("distance", "fare", "legs")
MAX_CLOSED = 256
MAX_K = 10
MAX_STOPS = 32  # bounds the (airport, legs) state space that Yen multiplies by k
REJECT_KEEP = 500
INF = math.inf


# ---------------------------------------------------------------- validation
def _check(graph, origin, destination, algorithm, objective, closed, rng, max_stops):
    if algorithm not in ALGORITHMS or objective not in OBJECTIVES:
        raise ValueError("unknown algorithm or objective")
    if (algorithm == "bfs") != (objective == "legs"):
        raise ValueError("objective legs requires algorithm bfs and vice versa")
    if algorithm == "greedy" and objective != "distance":
        raise ValueError("greedy supports objective distance only")
    if algorithm == "alt" and graph.simulated:
        raise ValueError("alt needs stored legs; range-only graphs have none")
    if not is_number(rng) or rng < 0:
        raise ValueError("range must be a finite non-negative number of km")
    if max_stops is not None:
        if type(max_stops) is not int or not 0 <= max_stops <= MAX_STOPS:
            raise ValueError(f"max_stops must be an integer from 0 to {MAX_STOPS}, or null")
        max_stops = min(max_stops, len(graph.ids))
    if not isinstance(origin, str) or not isinstance(destination, str):
        raise ValueError("origin and destination must be airport id strings")
    closed = _closed(closed)
    unknown = sorted({origin, destination, *closed} - graph.index.keys(), key=str)
    if unknown:
        raise KeyError(f"unknown airport: {', '.join(map(str, unknown))}")
    return graph.index[origin], graph.index[destination], closed, float(rng), max_stops


def _closed(closed):
    if isinstance(closed, (str, bytes)) or not isinstance(closed, (list, tuple, set, frozenset)):
        raise ValueError("closed must be a list of airport ids")
    if len(closed) > MAX_CLOSED:
        raise ValueError(f"at most {MAX_CLOSED} closed airports")
    if not all(isinstance(c, str) for c in closed):
        raise ValueError("closed airport ids must be strings")
    return frozenset(closed)


def cache_key(graph, kind, *parts):
    return (kind, graph.version, graph.mode, *parts)


# ---------------------------------------------------------------- helpers
class _Rejects:
    def __init__(self, ids, trace):
        self.ids, self.trace = ids, trace
        self.kept: list[tuple[str, str]] = []
        self.reasons: dict[str, int] = {}

    def add(self, i, j, reason, side="f"):
        self.reasons[reason] = self.reasons.get(reason, 0) + 1
        if len(self.kept) < REJECT_KEEP:
            self.kept.append((self.ids[i], self.ids[j]))
        if self.trace is not None:
            self.trace.reject(i, j, reason, side)


def _filter(j, w, f, closed, r, need_fare):
    if j in closed:
        return "closed"
    if w > r:
        return "range"
    if need_fare and f != f:
        return "no_fare"
    return None


def _explain(alg, rejects, cap):
    if alg == "greedy":
        return (
            "Greedy flew to the closest-looking airport and ran out of unvisited "
            "onward legs. It never backtracks, so it stops here even when another "
            "route exists."
        )
    parts = {
        "closed": "into a closed airport",
        "range": "longer than the range",
        "no_fare": "without a fare",
        "stop_cap": "beyond the stop cap",
    }
    blocked = [
        f"{n} leg{'s' if n != 1 else ''} {parts[k]}"
        for k, n in sorted(rejects.reasons.items())
        if k in parts
    ]
    msg = "No sequence of allowed legs connects these airports."
    if blocked:
        msg += " Filtered out: " + "; ".join(blocked) + "."
    if cap is not None:
        msg += f" Stop cap: {cap} intermediate airport(s)."
    return msg


def _success(graph, nodes, km, fare, expanded, examined, rejects, **extra):
    return {
        "itinerary": tuple(graph.ids[i] for i in nodes),
        "distance": km,
        "cost": None if fare != fare else fare,
        "stops": max(0, len(nodes) - 2),
        "legs": len(nodes) - 1,
        "expanded": expanded,
        "edges_examined": examined,
        "rejected": tuple(rejects.kept),
        "rejected_reasons": dict(rejects.reasons),
        **extra,
    }


def _failure(alg, expanded, examined, rejects, cap, **extra):
    return {
        "itinerary": (),
        "error": "dead end" if alg == "greedy" else "no feasible route",
        "explanation": _explain(alg, rejects, cap),
        "expanded": expanded,
        "edges_examined": examined,
        "rejected": tuple(rejects.kept),
        "rejected_reasons": dict(rejects.reasons),
        **extra,
    }


def _heuristic(graph, t, alg, obj):
    if alg not in ("astar", "alt"):
        return None
    target = graph.coords[t]
    coords = graph.coords
    base = None
    if obj == "distance":
        base = lambda i: distance(coords[i], target)  # noqa: E731
    elif graph.fare_per_km_floor > 0:
        rho = graph.fare_per_km_floor
        base = lambda i: rho * distance(coords[i], target)  # noqa: E731
    if alg == "alt":
        return graph.landmarks(obj).bound(t, base)
    return base  # None on fares with a free leg: A* behaves like Dijkstra


# ---------------------------------------------------------------- solvers
def _greedy(graph, s, t, closed, r, cap, trace):
    rejects = _Rejects(graph.ids, trace)
    coords, target = graph.coords, graph.coords[t]
    expanded = examined = 0
    if s in closed:
        return _failure("greedy", 0, 0, rejects, cap)
    path, km, fare, visited = [s], 0.0, 0.0, {s}
    max_legs = None if cap is None else cap + 1
    while True:
        cur = path[-1]
        expanded += 1
        if trace is not None:
            trace.expand(cur, len(path) - 1, km)
        if cur == t:
            return _success(graph, path, km, fare, expanded, examined, rejects)
        if max_legs is not None and len(path) - 1 >= max_legs:
            for j, _, _ in graph.out_edges(cur, r):
                rejects.add(cur, j, "stop_cap")
            return _failure("greedy", expanded, examined, rejects, cap)
        best = None
        for j, w, f in graph.out_edges(cur, r):
            examined += 1
            why = _filter(j, w, f, closed, r, False)
            if why:
                rejects.add(cur, j, why)
                continue
            if j in visited:
                continue
            key = (distance(coords[j], target), w, j)
            if best is None or key < best[0]:
                best = (key, j, w, f)
        if best is None:
            return _failure("greedy", expanded, examined, rejects, cap)
        _, j, w, f = best
        if trace is not None:
            trace.relax(cur, j, km + w)
        path.append(j)
        visited.add(j)
        km += w
        fare += f  # nan propagates, which reports "cost unknown"


def _reference(graph, s, t, alg, obj, closed, r, cap, trace):
    """Label-setting search shared by BFS, Dijkstra and A*."""
    rejects = _Rejects(graph.ids, trace)
    expanded = examined = 0
    if s in closed:
        return _failure(alg, 0, 0, rejects, cap)
    h = _heuristic(graph, t, alg, obj)
    staged = cap is not None
    max_legs = None if cap is None else cap + 1
    need_fare = obj == "fare"
    start = (s, 0)
    best = {start: 0.0}
    prev: dict = {start: None}
    acc = {start: (0.0, 0.0)}  # (km, fare) along the stored predecessor chain
    settled = set()
    # Dominance under a stop cap: states pop in non-decreasing cost (or legs, for
    # BFS), so a later state at the same airport using at least as many legs can
    # never lead anywhere an earlier one could not. Skip it.
    fewest_legs: dict[int, int] = {}
    fifo = alg == "bfs"
    frontier: deque | list = deque([(0.0, 0.0, s, 0)]) if fifo else [(0.0, 0.0, s, 0)]
    pop = frontier.popleft if fifo else lambda: heapq.heappop(frontier)  # type: ignore[union-attr,arg-type]
    while frontier:
        _, g, i, legs = pop()
        state = (i, legs if staged else 0)
        if state in settled or g > best[state]:
            continue
        if staged:
            if fewest_legs.get(i, INF) <= legs:
                continue
            fewest_legs[i] = legs
        settled.add(state)
        expanded += 1
        if trace is not None:
            trace.expand(i, legs, g)
        if i == t:
            nodes = []
            k = state
            while k is not None:
                nodes.append(k[0])
                k = prev[k]
            km, fare = acc[state]
            return _success(graph, nodes[::-1], km, fare, expanded, examined, rejects)
        for j, w, f in graph.out_edges(i, r):
            examined += 1
            why = _filter(j, w, f, closed, r, need_fare)
            if why is None and max_legs is not None and legs >= max_legs:
                why = "stop_cap"
            if why:
                rejects.add(i, j, why)
                continue
            nxt = (j, legs + 1 if staged else 0)
            if nxt in settled:
                continue
            ng = g + (w if obj == "distance" else f if need_fare else 1.0)
            if ng < best.get(nxt, INF):
                hj = h(j) if h else 0.0
                if hj == INF:  # ALT proved j cannot reach t at all
                    continue
                best[nxt] = ng
                prev[nxt] = state
                km, fare = acc[state]
                acc[nxt] = (km + w, fare + f)
                if trace is not None:
                    trace.relax(i, j, ng)
                item = (ng + hj, ng, j, legs + 1)
                if fifo:
                    frontier.append(item)  # type: ignore[union-attr]
                else:
                    heapq.heappush(frontier, item)  # type: ignore[arg-type]
    return _failure(alg, expanded, examined, rejects, cap)


def _bidirectional(graph, s, t, obj, closed, r, trace):
    """Directed bidirectional Dijkstra.

    Stops when top(forward) + top(backward) >= best meeting cost mu. With
    non-negative weights any s-t path cheaper than mu would need a forward
    label and a backward label whose sum is below that bound, which cannot
    exist once both queues' minima already add up to at least mu.
    """
    rejects = _Rejects(graph.ids, trace)
    need_fare = obj == "fare"
    if s in closed or t in closed:
        return _failure("bidijkstra", 0, 0, rejects, None)
    if s == t:
        return _success(graph, [s], 0.0, 0.0, 1, 0, rejects)
    dist = ({s: 0.0}, {t: 0.0})
    prev: tuple[dict, dict] = ({s: None}, {t: None})
    heaps: tuple[list, list] = ([(0.0, s)], [(0.0, t)])
    done: tuple[set, set] = (set(), set())
    mu, meet = INF, None
    expanded = examined = 0
    nbrs = (graph.out_edges, graph.in_edges)
    while heaps[0] and heaps[1]:
        if heaps[0][0][0] + heaps[1][0][0] >= mu:
            break
        side = 0 if heaps[0][0][0] <= heaps[1][0][0] else 1
        d, u = heapq.heappop(heaps[side])
        if u in done[side] or d > dist[side][u]:
            continue
        done[side].add(u)
        expanded += 1
        tag = "fb"[side]
        if trace is not None:
            trace.expand(u, 0, d, tag)
        other = dist[1 - side]
        for v, w, f in nbrs[side](u, r):
            examined += 1
            why = _filter(v, w, f, closed, r, need_fare)
            if why:
                a, b = (u, v) if side == 0 else (v, u)
                rejects.add(a, b, why, tag)
                continue
            nd = d + (w if obj == "distance" else f)
            if nd < dist[side].get(v, INF):
                dist[side][v] = nd
                prev[side][v] = (u, w, f)
                heapq.heappush(heaps[side], (nd, v))
                if trace is not None:
                    trace.relax(u, v, nd, tag)
            if v in other:
                cand = dist[side][v] + other[v]
                if cand < mu:
                    mu, meet = cand, v
    if meet is None:
        return _failure("bidijkstra", expanded, examined, rejects, None)
    left, right = [], []
    km = fare = 0.0
    v = meet
    while prev[0][v] is not None:
        u, w, f = prev[0][v]
        left.append(u)
        km, fare, v = km + w, fare + f, u
    v = meet
    while prev[1][v] is not None:
        u, w, f = prev[1][v]
        right.append(u)
        km, fare, v = km + w, fare + f, u
    nodes = left[::-1] + [meet] + right
    return _success(graph, nodes, km, fare, expanded, examined, rejects)


# ---------------------------------------------------------------- public API
def route(
    graph,
    origin,
    destination,
    algorithm="dijkstra",
    objective="distance",
    closed=(),
    range=6000,
    max_stops=None,
    trace=None,
):  # noqa: A002
    """Solve one query. ``trace`` may be a Trace, True (new Trace) or None.

    Traced runs bypass the cache in both directions so a replay always shows
    a real search, and timing for cached answers stays separate.
    """
    start = time.perf_counter()
    s, t, closed_ids, r, cap = _check(
        graph, origin, destination, algorithm, objective, closed, range, max_stops
    )
    if trace is True:
        trace = Trace(graph.ids)
    key = cache_key(graph, "route", s, t, algorithm, objective, closed_ids, r, cap)
    result = None if trace else graph.solve.get(key)
    cached = result is not None
    if result is None:
        closed_idx = frozenset(graph.index[c] for c in closed_ids)
        extra = {"solver": algorithm}
        if algorithm == "greedy":
            result = _greedy(graph, s, t, closed_idx, r, cap, trace)
        elif algorithm == "bidijkstra" and cap is None:
            result = _bidirectional(graph, s, t, objective, closed_idx, r, trace)
        else:
            alg = algorithm
            if algorithm == "bidijkstra":
                alg = "dijkstra"
                extra = {
                    "solver": "dijkstra",
                    "fallback_reason": "max_stops needs the (airport, legs) state; "
                    "used the reference Dijkstra",
                }
            result = _reference(graph, s, t, alg, objective, closed_idx, r, cap, trace)
        result.update(extra)
        if not trace:
            graph.solve.put(key, result)
    out = dict(
        result,
        elapsed_ms=(time.perf_counter() - start) * 1000,
        version=graph.version,
        mode=graph.mode,
        simulated=graph.simulated,
        algorithm=algorithm,
        objective=objective,
        cached=cached,
        constraints={"closed": sorted(closed_ids), "range": r, "max_stops": cap},
    )
    if out.get("itinerary") and not graph.simulated:
        out["fare_currency"] = graph.fare_currency
    return out


def _weight(obj):
    if obj == "distance":
        return lambda w, f: w
    if obj == "fare":
        return lambda w, f: None if f != f else f
    return lambda w, f: 1.0


def _shortest(graph, s, t, weight, blocked, banned, r, max_legs):
    """Dijkstra used by Yen: blocked nodes, banned (u, v) legs, optional leg budget."""
    if s in blocked or t in blocked:
        return None
    staged = max_legs is not None
    start = (s, 0)
    best = {start: 0.0}
    prev: dict = {start: None}
    heap = [(0.0, s, 0)]
    settled = set()
    fewest_legs: dict[int, int] = {}
    while heap:
        g, i, legs = heapq.heappop(heap)
        st = (i, legs if staged else 0)
        if st in settled:
            continue
        if staged:  # same dominance rule as _reference
            if fewest_legs.get(i, INF) <= legs:
                continue
            fewest_legs[i] = legs
        settled.add(st)
        if i == t:
            nodes, k = [], st
            while k is not None:
                nodes.append(k[0])
                k = prev[k]
            return g, nodes[::-1]
        if staged and legs >= max_legs:
            continue
        for j, w, f in graph.out_edges(i, r):
            c = weight(w, f)
            if c is None or j in blocked or w > r or (i, j) in banned:
                continue
            nxt = (j, legs + 1 if staged else 0)
            ng = g + c
            if nxt not in settled and ng < best.get(nxt, INF):
                best[nxt] = ng
                prev[nxt] = st
                heapq.heappush(heap, (ng, j, legs + 1))
    return None


def _leg(graph, u, v, weight, r):
    """Cheapest allowed parallel leg u->v under the objective: (cost, km, fare)."""
    best = None
    for j, w, f in graph.out_edges(u, r):
        c = weight(w, f)
        if j == v and c is not None and w <= r and (best is None or (c, w) < best[:2]):
            best = (c, w, f)
    return best


def alternatives(
    graph, origin, destination, k=3, objective="distance", closed=(), range=6000, max_stops=None
):  # noqa: A002
    """Yen's k loopless shortest paths, deduplicated by airport sequence."""
    start = time.perf_counter()
    alg = "bfs" if objective == "legs" else "dijkstra"
    s, t, closed_ids, r, cap = _check(
        graph, origin, destination, alg, objective, closed, range, max_stops
    )
    if type(k) is not int or not 1 <= k <= MAX_K:
        raise ValueError(f"k must be an integer from 1 to {MAX_K}")
    key = cache_key(graph, "yen", s, t, objective, closed_ids, r, cap, k)
    paths = graph.solve.get(key)
    cached = paths is not None
    if paths is None:
        weight = _weight(objective)
        blocked = frozenset(graph.index[c] for c in closed_ids)
        max_legs = None if cap is None else cap + 1
        first = _shortest(graph, s, t, weight, blocked, frozenset(), r, max_legs)
        found = [first] if first else []
        candidates: list = []
        seen = {tuple(first[1])} if first else set()
        while found and len(found) < k:
            cost_last, last = found[-1]
            prefix_cost = 0.0
            for i in _irange(len(last) - 1):
                root = last[: i + 1]
                banned = {(p[i], p[i + 1]) for _, p in found if p[: i + 1] == root}
                budget = None if max_legs is None else max_legs - i
                spur = _shortest(
                    graph,
                    last[i],
                    t,
                    weight,
                    blocked | set(root[:-1]),
                    frozenset(banned),
                    r,
                    budget,
                )
                if spur:
                    path = tuple(root[:-1] + spur[1])
                    if path not in seen:
                        seen.add(path)
                        heapq.heappush(candidates, (prefix_cost + spur[0], path))
                prefix_cost += _leg(graph, last[i], last[i + 1], weight, r)[0]
            if not candidates:
                break
            c, p = heapq.heappop(candidates)
            found.append((c, list(p)))
        paths = []
        for c, p in found:
            legs = [_leg(graph, u, v, weight, r) for u, v in zip(p, p[1:])]
            fare = sum(x[2] for x in legs) if legs else 0.0
            paths.append(
                {
                    "itinerary": tuple(graph.ids[i] for i in p),
                    "objective_cost": c,
                    "distance": sum(x[1] for x in legs),
                    "cost": None if fare != fare else fare,
                    "stops": max(0, len(p) - 2),
                }
            )
        paths = tuple(paths)
        graph.solve.put(key, paths)
    return {
        "paths": [dict(p) for p in paths],
        "k": k,
        "complete": len(paths) == k,
        "note": None if len(paths) == k else f"only {len(paths)} loopless path(s) exist",
        "objective": objective,
        "version": graph.version,
        "cached": cached,
        "elapsed_ms": (time.perf_counter() - start) * 1000,
    }


def pareto(
    graph,
    origin,
    destination,
    closed=(),
    range=6000,
    max_stops=None,  # noqa: A002
    max_labels=20000,
):
    """Every non-dominated (fare, legs) itinerary, with a hard label cap.

    Labels are settled in (fare, legs) order, so a popped label that no settled
    label dominates is Pareto-optimal at its airport. When the cap is hit the
    answer is labelled incomplete rather than silently partial.
    """
    start = time.perf_counter()
    s, t, closed_ids, r, cap = _check(
        graph, origin, destination, "dijkstra", "fare", closed, range, max_stops
    )
    if type(max_labels) is not int or not 1 <= max_labels <= 200_000:
        raise ValueError("max_labels must be an integer from 1 to 200000")
    blocked = frozenset(graph.index[c] for c in closed_ids)
    max_legs = None if cap is None else cap + 1
    store: list[tuple[float, int, int, int | None, float]] = []  # fare, legs, node, parent, km
    settled: dict[int, list[tuple[float, int]]] = {}
    front: list[int] = []
    heap: list = []
    complete = True

    def dominated(node, fare, legs):
        for f, lg in settled.get(node, ()):
            if f <= fare and lg <= legs:
                return True
        return any(store[x][0] <= fare and store[x][1] <= legs for x in front)

    if s not in blocked:
        store.append((0.0, 0, s, None, 0.0))
        heap.append((0.0, 0, s, 0))
    while heap:
        fare, legs, node, lid = heapq.heappop(heap)
        if dominated(node, fare, legs):
            continue
        settled.setdefault(node, []).append((fare, legs))
        if node == t:
            front.append(lid)
            continue
        if max_legs is not None and legs >= max_legs:
            continue
        for j, w, f in graph.out_edges(node, r):
            if f != f or j in blocked or w > r:
                continue
            nf, nl = fare + f, legs + 1
            if dominated(j, nf, nl):
                continue
            if len(store) >= max_labels:
                complete = False
                heap.clear()
                break
            store.append((nf, nl, j, lid, store[lid][4] + w))
            heapq.heappush(heap, (nf, nl, j, len(store) - 1))
    options: list[dict] = []
    for lid in front:
        fare, legs, _, _, km = store[lid]
        nodes: list[str] = []
        x: int | None = lid
        while x is not None:
            nodes.append(graph.ids[store[x][2]])
            x = store[x][3]
        options.append(
            {
                "itinerary": tuple(nodes[::-1]),
                "cost": fare,
                "legs": legs,
                "stops": max(0, legs - 1),
                "distance": km,
            }
        )
    return {
        "options": options,
        "complete": complete,
        "labels": len(store),
        "max_labels": max_labels,
        "note": None
        if complete
        else "label cap reached: options shown may be dominated by routes that were not explored",
        "version": graph.version,
        "elapsed_ms": (time.perf_counter() - start) * 1000,
    }
