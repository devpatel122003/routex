import json
import random
import statistics
import time
import tracemalloc

from routing import Graph, edges, points

rng = random.Random(7)
tracemalloc.start()
t = time.perf_counter()
g = Graph(points, edges)
print(json.dumps({"build_ms": 1000 * (time.perf_counter() - t)}))
pairs = [rng.sample(list(points), 2) for _ in range(100)]
for a in ["greedy", "dijkstra", "astar"]:
    cold = []
    warm = []
    extra = []
    expanded = []
    for i, j in pairs:
        opt = g.route(i, j)
        g.solve.cache_clear()
        v = g.route(i, j, a)
        cold.append(v["elapsed_ms"])
        warm.append(g.route(i, j, a)["elapsed_ms"])
        expanded.append(v["expanded"])
        if v["itinerary"]:
            extra.append(v["distance"] - opt["distance"])
    print(
        json.dumps(
            {
                "algorithm": a,
                "valid": len(extra) / 100,
                "extra_km": statistics.mean(extra),
                "expanded": statistics.mean(expanded),
                "cold_ms": statistics.mean(cold),
                "warm_ms": statistics.mean(warm),
                "peak_bytes": tracemalloc.get_traced_memory()[1],
            }
        )
    )
