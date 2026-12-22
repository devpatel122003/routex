# RouteX design requirements

What RouteX must do, and where each requirement is checked. Converted from the
original v1 project brief.

## Purpose

Show, on a graph small enough to check by hand, how a greedy "fly to whatever
looks closest" rule dead-ends where exact search does not. Then show how closures,
range and stop caps change the answer, and how much work each algorithm does to
find it. All airports, legs and fares are synthetic. Nothing implies real
schedules, prices or availability.

## Data

| Requirement | Where checked |
|---|---|
| Airport ids are short strings (`[A-Za-z0-9_-]{1,16}`). Coordinates are finite (lat, lon) in degrees within range | `tests/test_graph_ingest.py` |
| Legs are directed. Distance is haversine km (Earth radius 6371 km). Fares are optional, finite and non-negative, in one declared currency (`SYN` for synthetic) | `tests/test_graph_ingest.py`, `tests/test_algorithms.py::test_invalid_fares_rejected` |
| Three modes stay separate: `synthetic_fare`, `observed` (imported, only listed legs exist) and `range_only` (simulated legs, labelled and dashed on the map) | `tests/test_algorithms.py::test_range_only_mode_uses_spatial_lookup_not_stored_pairs` |
| Imports record source, license, collection date and version, and report rejected airports, duplicates, missing locations and rejected legs. Legs are never inferred from coordinates | `tests/test_graph_ingest.py::test_bad_rows_are_reported_not_invented` |
| Snapshots are immutable and carry a version. Range-only mode never materialises all pairs | `tests/test_graph_ingest.py`, `routex/spatial.py` |

## Search

| Requirement | Where checked |
|---|---|
| BFS for fewest legs. Dijkstra for distance or fare. A\* for distance (great-circle heuristic) and fare (proven fare-per-km floor, else zero) | `tests/test_algorithms.py` exhaustive oracle, 40 seeded graphs |
| Greedy baseline: closest unvisited neighbour to the destination, deterministic ties, explicit dead end | `test_greedy_only_returns_feasible_paths`, `test_routes.py` |
| Stop caps use (airport, legs) states; `max_stops` is 0–32 or null | `test_longer_cheap_path_and_stop_cap`, `test_invalid_constraints` |
| Bidirectional Dijkstra for unconstrained requests, falling back to the reference solver under a stop cap | `test_bidirectional_falls_back_with_stop_cap`, oracle tests |
| Yen's k loopless alternatives (k ≤ 10, deduplicated) and a capped (fare, legs) Pareto search that labels truncation | `test_yen_matches_k_smallest_simple_paths`, `test_pareto_*` |
| Unknown airports (404) are distinguished from infeasible routes (empty itinerary plus an explanation) | `tests/test_api_viz.py` |
| Cache keys include the graph version and every constraint. Closures never return stale paths | `tests/test_cache.py` |

## Hand-checkable acceptance example

Fixture airports A to E. Legs A→B 2, B→D 9, A→C 5, C→D 2, A→E 1 (fares in SYN).

- Cheapest A→D is 7 via C. Closing C raises it to 11 via B.
- Greedy from A flies to E, the airport nearest D. E has no onward leg, so greedy dead-ends. Closing E sends greedy through B.

Checked in `test_routes.py` (unchanged from v1), `tests/test_api_viz.py` and the browser smoke test.

## Interface

- `POST /v1/route`, `/v1/trace`, `/v1/alternatives`, `/v1/pareto`; `GET /v1/graphs[/name]`, `/v1/trace/<id>`, `/svg`, `/`.
- The map shows k alternatives and the fare/legs front for the current query, and hovering a table row or option outlines it on the map.
- The map works offline with no paid tiles, uses text labels alongside colour, honours reduced motion, is keyboard-operable, and has an SVG fallback without JavaScript.
- The benchmark is reproducible from one command, writes raw data, and generates its tables and charts from it.
