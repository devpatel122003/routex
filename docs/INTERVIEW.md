# Interview notes

What this is: a **local prototype** with **synthetic data**. It has never been
deployed or load-tested with concurrent users, and it has no real flight data.
Every number below comes from
`benchmarks/runs/2026-12-22-full-63e82fd/` (one shared VM, single process),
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
  of 6,901.4 µs and expands 2,480 airports on average. A\* has a p50 of
  1,516.1 µs and expands 491.6. A warm cache hit has a p50 of 75.2 µs, which is
  mostly Python overhead to validate and copy the result.
- A\*'s tail is the weak spot. Its cold p99 at 5,000 airports is 12,428.1 µs
  against a 1,516.1 µs median. Unreachable pairs make it explore the whole
  component while paying a haversine call per relaxation.
- Tracing costs 1.37–1.59× at 5,000 airports. That is why traced runs are
  separate and never cached.
- Graph build is 290.83 ms for 5,000 airports. Peak traced memory during build
  is about 15.5 MB, and the process RSS during the memory runs was about 58 MB.

## Costs at 10× load (estimates, not measured)

The current shape is one Flask process doing CPU-bound Python search, with a
per-process cache. At the 5,000-airport cold Dijkstra p50, one core can do on the
order of 145 cold queries per second (1 / 6.9 ms). That figure is arithmetic from
the measured median, not a load test. At 10× the request rate:

- Run several worker processes (for example gunicorn, one per core). Each worker
  holds its own snapshot, about 15 MB at 5,000 airports, and its own cache, so
  memory grows linearly with workers and hit rates fall.
- A shared cache (Redis) only pays off if repeated queries are common. The
  benchmark cannot say whether they are, because real query logs don't exist.
- The bigger lever is algorithmic: A\* or bidirectional search for distance cuts
  expansions about 1.7× (bidirectional) to 5× (A\*) at 5,000 airports in these runs. Contraction hierarchies or a C++ core would come
  next, and only after measuring a real bottleneck.
- Traces should be capped per request (they already are, at 50,000 events) and
  rate-limited, because a traced run costs up to 1.6× an untraced one.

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

**5. What would change with real airline data?** Hubs. Real networks are
scale-free, and in a hub-heavy graph Dijkstra's frontier explodes through the
hubs, so the relative gains measured here would probably change. The importer
already rejects bad rows and records the license. The open problems are fares
(time-dependent, not per leg) and schedules (connections need time windows),
which this model does not have.

## Two resume bullets (only what the repo supports)

These are drafts for Dev to check. Each claim maps to a file in this repo.

- Built RouteX, a Flask and Python route-search app that replays each algorithm's
  steps on a map. When an airport closes, a cache keyed on graph version plus
  every constraint returns a fresh answer instead of a stale one. All seven exact
  solver configurations (BFS, Dijkstra, A\*, bidirectional Dijkstra, across
  distance, fare and leg objectives) matched a networkx oracle on all 3,020
  benchmark queries.
- Measured where A\* helps on seeded graphs of up to 5,000 airports. It found
  identical route lengths while expanding a median 14–33% of Dijkstra's
  airports. Also measured where it hurts: unreachable pairs, where the heuristic
  adds per-step cost with nothing to prune.

Open question for Dev before using these: the CV lists a 2023 **FlightRoute**
project (the basis of the IJIMS paper). This repository's history starts with
the RouteX commits. Confirm whether RouteX is a new project or a continuation of
FlightRoute before presenting the two together.
