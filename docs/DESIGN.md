# Design note

## The most consequential choice: closures are query constraints, not graph edits

A graph snapshot (`routex/graph.py`) never changes after it is built. Closing an
airport does not delete anything. The closed set travels with the query, and the
route cache key is

```
(kind, graph version, graph mode, origin, destination, algorithm, objective,
 frozenset(closed), range_km, max_stops)
```

So a closure can never be served a stale path. It produces a different key. The
answer for "no closures" stays cached and correct, and the next request without
closures is still a hit (`tests/test_cache.py`). The cache is a bounded LRU (512
entries per graph). The closed list is capped at 256 ids so keys stay bounded.

What this buys:

- **Correctness by construction.** There is no invalidation code to get wrong. A
  cached answer is always for exactly the network and constraints in its key.
- **Replays and comparisons are honest.** Two algorithms "on the same frozen query"
  really see the same snapshot. Nothing can mutate between the two calls.
- **The graph can be shared without locks.** It is read-only after construction,
  so the Flask app can serve concurrent requests from one snapshot.

What it costs: a closure change misses the cache even when the old route never
touched the closed airport. In the measured runs a cold search stays in the
microsecond-to-low-millisecond range even at 5,000 airports (latency table in
BENCHMARKS.md), so those misses are cheap for this demo.

### The strongest rejected alternative: mutate the graph and invalidate selectively

Remove the closed airport's legs and evict only the cache entries whose itinerary
passes through it. For exact shortest paths that is sound: deleting a node that is
not on the optimal path cannot make that path worse or create a better one. It was
rejected because:

1. It is only sound for the *route*. Each result also reports airports expanded,
   legs examined, rejected legs and (when traced) every search step. All of these
   change when a neighbour closes, even if the path does not.
2. Greedy, stop caps and Pareto fronts need their own argument for why selective
   eviction is safe. Each would be a separate proof plus tests, for a cache that
   saves a few milliseconds at most on the graphs measured.
3. A mutable shared graph needs a version bump plus locking around every edit. The
   immutable snapshot already has a content-derived version for free.

If profiling ever shows closure-change misses dominating, the next step would be
selective reuse for the unconstrained exact solvers only, with statistics
recomputed. Today the data does not justify it.

## Other decisions

| Decision | Why | Rejected alternative |
|---|---|---|
| Compact CSR adjacency (`array` offsets, targets, km, fare) in both directions | Small, cache-friendly, and the reverse arrays make bidirectional Dijkstra cheap | Dict-of-sets (v1): larger, and no reverse view |
| Range-only mode looks up neighbours through a lat/lon grid with an exact haversine check | No O(n²) leg list. Tested against brute force near the poles and across 180° | Materialising every pair (v1 built all 20 for 5 airports, which does not scale) |
| A\* on fares uses `rho * great_circle_km`, with `rho = min(fare / leg_km)` | Proven to never overestimate: every fare ≥ rho · leg km ≥ rho · remaining great-circle km. It drops to the zero heuristic when any leg is free | A guessed fare-per-km constant, which can overestimate and return wrong answers |
| Stop caps search over (airport, legs used) states, pruning any state that reaches an airport with at least as many legs as one already settled there | A cheaper but longer partial path cannot hide a feasible shorter one. The pruning is safe because states settle in cost order, and it cut Yen's worst case (k = 10, cap 32, 1,000 airports) from 3.8 s to 0.4 s on this machine. `max_stops` is capped at 32 so the API cannot be asked for an unbounded state space | Pruning by best cost per airport alone, which is wrong under a cap |
| ALT: A\* whose bound is the largest of the great-circle (or fare-floor) bound and the landmark bounds d(L,t) − d(L,v) and d(v,L) − d(t,L), over up to 8 landmarks picked by farthest-point selection | Each bound comes from the triangle inequality on the full graph. Closures, range and stop caps only remove legs, which can only lengthen paths, so the bounds stay admissible without recomputing anything per query. An infinite bound proves an airport cannot reach the target, so it is skipped. Landmark tables are built once per graph and objective on first use (under a lock) and are part of the snapshot's derived state | Recomputing landmarks per closure set (correct but slow), or contraction hierarchies, which need a preprocessing step that closures invalidate |
| Serve with gunicorn sync workers; Docker image runs it as a non-root user | Search is CPU-bound Python, so processes, not threads, add throughput. Each worker has its own graph snapshot and cache, which the load test shows: the hot mix only stays hot once every worker has seen the pairs | Flask's development server in production; a shared cache (Redis), which only helps if repeated queries are common, and there are no real query logs to show that |
| Bidirectional Dijkstra falls back to the reference solver when a stop cap is set | The meet-in-the-middle bound needs one label per airport per side | Approximating the cap |
| Traced runs bypass the cache | A replay always shows a real search, and cached timings stay separate | Caching traces too, which would hold large event lists in memory |
| Tie-break: lowest airport id among equal costs | Deterministic across edge input order (`test_equal_costs_tie_break_is_deterministic`). Bidirectional Dijkstra is deterministic too, but when two routes cost exactly the same it may return a different one than unidirectional Dijkstra. Tests compare costs, not paths, for that reason | Insertion order |
| Vanilla JS map with its own projection, no tile server | Works offline, nothing to pay for, and fits 1,000 airports in SVG | A MapLibre layer (optional in the brief, not implemented: it needs a style/tiles source we cannot verify offline) |
| Land outlines from Natural Earth 1:110m (public domain), drawn as strokes, only on world-scale graphs | Gives orientation without implying the fictional airports are real. Stroking instead of filling means a ring that crosses the projection seam is just broken, never mis-filled | Filled polygons, which need seam clipping; or no outlines at all |
| The route cache takes a lock | Flask serves requests on threads. Without the lock, an entry evicted between lookup and reorder would raise a `KeyError` that the API would report as "unknown airport" | Lock-free dict, safe under the GIL only for single operations |
