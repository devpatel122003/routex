import heapq
import math
import time
from collections import deque
from functools import lru_cache
from types import MappingProxyType

Airport = str


def distance(a, b):
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    return 12742 * math.asin(
        min(
            1,
            math.sqrt(
                math.sin((x - u) / 2) ** 2
                + math.cos(x) * math.cos(u) * math.sin((y - v) / 2) ** 2
            ),
        )
    )


class Graph:
    def __init__(
        self, points: dict[Airport, tuple[float, float]], edges, version="fixture-1"
    ):
        self.version = version
        self.points = MappingProxyType({k: tuple(v) for k, v in points.items()})
        for x, y in points.values():
            if not (-90 <= x <= 90 and -180 <= y <= 180):
                raise ValueError("coordinates")
        adj = {i: set() for i in points}
        for a, b, f in edges:
            if f is not None and (not math.isfinite(f) or f < 0):
                raise ValueError("fare")
            adj[a].add((b, distance(points[a], points[b]), f))
        self.adj = MappingProxyType(
            {a: tuple(sorted(v, key=str)) for a, v in adj.items()}
        )
        self.solve = lru_cache(512)(self._solve)

    def route(
        self,
        origin,
        destination,
        algorithm="dijkstra",
        objective="distance",
        closed=(),
        range=6000,
        max_stops=None,
    ):
        start = time.perf_counter()
        if max_stops is not None and type(max_stops) == int:
            max_stops = min(max_stops, len(self.points))
        if (
            algorithm not in ("greedy", "dijkstra", "astar", "bfs")
            or objective not in ("distance", "fare", "legs")
            or (algorithm == "bfs") != (objective == "legs")
            or algorithm == "greedy"
            and objective != "distance"
        ):
            raise ValueError("objective")
        if (
            range < 0
            or not math.isfinite(range)
            or max_stops is not None
            and (type(max_stops) != int or max_stops < 0)
        ):
            raise ValueError("bounds")
        if not {origin, destination, *closed} <= self.points.keys():
            raise KeyError("unknown airport")
        result = self.solve(
            self.version,
            origin,
            destination,
            algorithm,
            objective,
            frozenset(closed),
            range,
            max_stops,
        )
        return dict(
            result,
            elapsed_ms=(time.perf_counter() - start) * 1000,
            version=self.version,
        )

    def _solve(self, version, a, b, alg, obj, closed, r, cap):
        def h(i):
            return distance(self.points[i], self.points[b])

        queue = [] if a in closed else [(0, 0, a, 0, 0, 0)]
        if alg == "bfs":
            queue = deque(queue)
        prev = {(a, 0): None}
        seen = set()
        best = {(a, 0): 0}
        reject = []
        n = 0
        visited = set()
        while queue:
            _, g, i, l, d, f = queue.popleft() if alg == "bfs" else heapq.heappop(queue)
            key = (i, l)
            if key in seen:
                continue
            seen.add(key)
            visited.add((i, 0))
            n += 1
            if i == b:
                path = []
                while key:
                    path.append(key[0])
                    key = prev[key]
                return {
                    "itinerary": tuple(path[::-1]),
                    "distance": d,
                    "cost": f,
                    "stops": max(0, len(path) - 2),
                    "expanded": n,
                    "rejected": tuple(reject),
                }
            opts = []
            for j, w, c in self.adj[i]:
                t = (j, l + 1 if cap is not None else 0)
                if (
                    j in closed
                    or w > r
                    or cap is not None
                    and l > cap
                    or obj == "fare"
                    and c is None
                ):
                    reject.append((i, j))
                    continue
                score = g + {"distance": w, "legs": 1, "fare": c}[obj]
                if (
                    t in seen
                    or score >= best.get(t, math.inf)
                    or alg == "greedy"
                    and (j, 0) in visited
                ):
                    continue
                est = (
                    h(j)
                    if alg == "greedy"
                    else score + (h(j) if alg == "astar" and obj == "distance" else 0)
                )
                opts.append(
                    (est, score, j, t[1], d + w, None if None in (c, f) else c + f)
                )
            for item in sorted(
                opts, key=lambda x: (x[:5], math.inf if x[5] is None else x[5])
            )[: 1 if alg == "greedy" else None]:
                _, score, j, k, *_ = item
                t = (j, k)
                if score < best.get(t, math.inf):
                    prev[t] = (i, l)
                    best[t] = score
                    if alg == "bfs":
                        queue.append(item)
                    else:
                        heapq.heappush(queue, item)
        return {
            "itinerary": (),
            "error": "dead end" if alg == "greedy" else "no feasible route",
            "expanded": n,
            "rejected": tuple(reject),
        }


points = {"A": (0, 0), "B": (2, 3), "C": (-3, 3), "D": (0, 7), "E": (0, 6)}
edges = [("A", "B", 2), ("B", "D", 9), ("A", "C", 5), ("C", "D", 2), ("A", "E", 1)]
graph = Graph(points, edges)
geographic = Graph(
    points, [(a, b, None) for a in points for b in points if a != b], "range-1"
)
