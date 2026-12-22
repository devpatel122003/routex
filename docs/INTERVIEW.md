# Interview notes

What this is: a **local prototype** with **synthetic data**. It has never been
deployed or load-tested with concurrent users, and it has no real flight data.
Every number below comes from
`benchmarks/runs/2026-12-22-full-ebe6730/` (one shared VM, single process),
unless it is marked as an estimate.

## 30-second pitch

RouteX shows when a greedy route search fails and what exact search costs
instead. On a five-airport graph, greedy flies to the airport nearest the
destination and gets stuck. Dijkstra finds the real route. Closing an airport
forces a replan. The map replays every step each algorithm took. On seeded
graphs up to 5,000 airports, every exact solver matched an independent networkx
oracle on every query. A\* found identical route lengths while expanding a median
of 14–33% of Dijkstra's airports, depending on distance band and graph size.

## Two-minute architecture walk

1. **Data** (`routex/ingest.py`, `routex/synth.py`). CSV plus a manifest with
   source, license and date. Bad rows go into a report instead of being guessed
   at. Legs are never invented from coordinates. Benchmark graphs are seeded
   random geometric graphs.
2. **Snapshot** (`routex/graph.py`). Immutable, with adjacency packed into flat
   arrays (offsets, targets, km, fare) in both directions. The version is a
   content hash. Range-only mode stores no legs and asks a lat/lon grid for
   neighbours (`routex/spatial.py`). The grid is tested against brute force near
   the poles and across 180°.
3. **Search** (`routex/search.py`). One label-setting loop serves BFS, Dijkstra
   and A\*. With a stop cap the state becomes (airport, legs used). Also:
   bidirectional Dijkstra, Yen's k alternatives, and a capped Pareto search over
   (fare, legs).
4. **Cache** (`routex/cache.py`). A bounded LRU keyed on the graph version plus
   every constraint, closures included. Closing an airport changes the key, so
   there is no invalidation logic to get wrong.
5. **API and map** (`app.py`, `static/app.js`). Flask returns results and
   bounded trace batches. The browser replays the saved trace, so animation speed
   never touches the measured search time. A server-rendered SVG covers the
   no-JavaScript case.

## Bottleneck analysis (measured)

- Search effort dominates. At 5,000 airports, cold Dijkstra on distance has a p50
  of 6,852.7 µs and expands 2,480 airports on average. A\* has a p50 of
  1,482.0 µs and expands 491.6; ALT has a p50 of 935.4 µs and expands 239.1. A
  warm cache hit has a p50 of 73.7 µs, which is
  mostly Python overhead to validate and copy the result.
- A\*'s tail is the weak spot. Its cold p99 at 5,000 airports is 11,359.4 µs
  against a 1,482.0 µs median (ALT: 9,163.5 µs against 935.4 µs). Unreachable pairs make it explore the whole
  component while paying a haversine call per relaxation.
- Tracing costs 1.45–1.55× at 5,000 airports. That is why traced runs are
  separate and never cached.
- Graph build is 293.00 ms for 5,000 airports, and ALT's landmark tables take another
  87.7–91.7 ms and 625 KiB per objective, once. Peak traced memory during build
  is about 15.5 MB, and the process RSS during the memory runs was about 58 MB.

## Serving under load (measured) and what 10× would take

`scripts/loadtest.py` ran gunicorn sync workers on the 1,000-airport graph, cold
Dijkstra queries over random pairs (nearly every request a cache miss) and a hot
mix of 20 repeated pairs (nearly every request a cache hit). Four closed-loop
clients, 15 s per setting, same 4-CPU VM for clients and server
([table](../BENCHMARKS.md#serving-under-load-gunicorn)):

- Cold: 476 req/s with 1 worker, 967 with 2, 1,783 with 4 (p99 12.69, 6.76 and
  4.20 ms). Throughput scales with workers because search is CPU-bound Python and
  each worker is a separate process. The 4-worker number is held back by the
  four client processes sharing those CPUs.
- Hot: 1,459, 3,144 and 5,005 req/s. A cache hit is about 3× cheaper than a
  search here, so the cache matters more than any single algorithm choice, but
  only for repeated queries.
- No non-200 responses in any setting.

At 10× today's measured single-worker load (about 4,800 cold req/s):

- More workers or machines. Each worker holds its own graph snapshot (about
  15 MB at 5,000 airports) and its own cache, so memory grows per worker and hot
  pairs must warm every worker's cache separately.
- A shared cache (Redis) would make every worker hot at once, but only pays off if
  real traffic repeats queries. There are no real query logs to show that.
- Algorithmic savings already measured: ALT cut cold p50 at 5,000 airports from
  6,852.7 µs (Dijkstra) to 935.4 µs on distance and from 6,866.6 to 1,112.4 µs on
  fare. Using ALT by default would be the cheapest next step.
- Traces stay capped (50,000 events) and should be rate-limited: a traced run
  costs 1.45–1.55× an untraced one at 5,000 airports.

## Five hard questions

**1. Is A\* always faster?** No. It never expanded more airports than Dijkstra on
a reachable query, and expanded fewer on 2,957 of 2,966; the other 9 were ties at
2 airports. But each relaxation costs a haversine call, and its cold p99 is far
above its median. On the 6 unreachable pairs at 5,000 airports it expanded exactly
as many airports as Dijkstra, because both explore the whole component, so there
it only adds the haversine cost.

**2. Why is the fare heuristic admissible?** `rho` is the minimum fare-per-km
over every leg. Any path's fare is at least `rho` times its length, which is at
least `rho` times the great-circle distance left to go. So the estimate never
exceeds the true remaining fare. If any leg is free, `rho` is 0 and A\* becomes
Dijkstra. The test `test_fare_heuristic_is_a_proven_floor` checks the bound on
every leg.

**3. How do you know the solvers are correct?** Two independent oracles. In
tests, exhaustive enumeration of simple paths on 40 seeded 7-airport graphs
covers random closures, ranges and stop caps, plus Yen and Pareto. In the
benchmark, networkx Dijkstra checks every query. The tests also cover zero-fare
cycles, ties, the exact range boundary, asymmetric legs and disconnected
airports.

**4. Why not invalidate cached routes that pass through a closed airport?** For
the route alone that would be sound. But every result also reports expansions,
rejected legs and an optional trace, and those change when a neighbour closes.
Greedy and stop caps would each need their own proof. At a few ms per miss, it
is not worth it ([design note](DESIGN.md)).

**5. What changed with real airline data?** Tested on the OpenFlights network
(3,214 airports, 36,906 directed legs, routes as of June 2014). The prediction
was that hubs would shrink A\*'s advantage. The measurement went the other way:
A\* expanded a median 0.07–0.10× of Dijkstra's airports by distance band (0.14–
0.33× on the seeded graphs), with identical distance on all 979 connected pairs.
Cold p50 was 1,214.8 µs for A\* and 10,413.1 µs for Dijkstra. The slow tail did
not change: on unreachable pairs both explored the same component (up to 3,166
airports), so A\*'s p99 matched Dijkstra's. Why A\* saved more on this network
was not separately tested, so don't claim a cause. Still missing from the model:
fares (OpenFlights has none) and schedules (connections need time windows).

**6. Why does ALT help so much more on fares than plain A\*?** A\*'s fare bound
is `rho × great-circle km`, where `rho` is the cheapest fare per km on any leg, so
one cheap leg makes it weak everywhere: at 5,000 airports A\* still expanded a
median 0.31× of Dijkstra's airports on fares. ALT's landmark bounds come from
real fare distances to and from 8 airports, so they don't depend on the cheapest
leg: 0.05×. The cost is 87.7–91.7 ms and 625 KiB per objective, once per graph.
Closures don't invalidate the tables, because removing legs only makes real
distances longer, so the lower bounds stay valid.

## Two resume bullets (only what the repo supports)

These are drafts for Dev to check. Each claim maps to a file in this repo.

- Built RouteX, a Flask and Python route-search app that replays each algorithm's
  steps on a map. When an airport closes, a cache keyed on graph version plus
  every constraint returns a fresh answer instead of a stale one. All seven exact
  solver configurations (BFS, Dijkstra, A\*, bidirectional Dijkstra, across
  distance, fare and leg objectives) matched a networkx oracle on all 3,020
  benchmark queries.
- Measured where A\* helps, on seeded graphs of up to 5,000 airports and on the
  real OpenFlights network (3,214 airports): identical route lengths while
  expanding a median 14–33% of Dijkstra's airports on the seeded graphs and
  7–10% on the real one. Also measured where it hurts: unreachable pairs, where
  it explores everything and adds per-step cost.
- Optional third bullet, for algorithm-heavy roles: Added landmark-based A\*
  (ALT), whose lower bounds come from precomputed distances to 8 landmark
  airports; on fares it expanded a median 5% of Dijkstra's airports where plain
  A\* needed 31%, with every route checked against a networkx oracle.

RouteX is a separate project from the 2023 **FlightRoute** project (the basis of
the IJIMS paper), confirmed by Dev on 2026-12-22. List them as two projects and
don't cite the IJIMS paper as RouteX's background.
