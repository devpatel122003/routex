# RouteX v2.0.0 (2026-12-22)

## Added
- MIT license (`LICENSE`).
- `routex` package with separate layers: validated ingestion with a data-quality
  report, immutable graph snapshots with compact adjacency, a spatial grid for
  range-only legs, solvers, bounded traces, a bounded cache and offline SVG.
- Bidirectional Dijkstra (falls back to the reference solver under a stop cap),
  Yen's k loopless alternatives, and a capped (fare, legs) Pareto search that
  labels truncated results.
- A\* on fares with a proven fare-per-km floor (zero when any leg is free).
- Interactive offline map: searchable airports, range, stop cap, objective,
  algorithm, closures, reset, side-by-side comparison, replay with
  pause/step/speed/cancel, keyboard controls, reduced motion, share links and a
  no-JS fallback.
- Alternatives (Yen) and fare/legs trade-offs listed under the map. Hovering a
  table row or an option outlines it. World-scale graphs show Natural Earth land
  outlines (public domain) for orientation.
- Endpoints: `/v1/trace`, `/v1/alternatives`, `/v1/pareto`, `/v1/graphs`,
  `/svg`, `/healthz`.
- Reproducible benchmark (`bench.py`, `bench_report.py`) with a networkx oracle,
  isolated workers, raw data and generated tables and charts. Full run up to
  5,000 airports included.
- Optional real network: `scripts/fetch_openflights.py` downloads the
  OpenFlights airport and route databases (ODbL, routes as of June 2014),
  verifies their SHA-256, and converts direct routes to a dataset under
  `data/openflights/` (not committed). The app lists it as a graph, and
  `bench.py --profile openflights` benchmarks it; that run is included.
- ALT search (`algorithm: "alt"`): A\* with landmark lower bounds, on distance
  and fare, in the API, the page and the benchmark. Landmark tables are built
  once per graph and objective; closures, range and stop caps keep them valid.
- `scripts/loadtest.py`: closed-loop load test of `/v1/route` under gunicorn
  (1, 2 and 4 workers, cache-miss and cache-hit mixes); results in
  `benchmarks/load/`.
- `Dockerfile` (gunicorn, non-root, health check). CI builds it and checks a
  route through it, and the browser smoke test now runs on every push and pull
  request.
- `docs/demo.gif`, recorded from the running app by `scripts/record_demo_gif.mjs`.
- Exhaustive-oracle tests, a Playwright browser smoke test, and CI with lint,
  format, types, tests and a benchmark smoke run (the hosted `tests` job passed on the pull request).

## Fixed
- The page read `graph.simulated`, but the API sends `simulated_legs`, so
  range-only legs were drawn solid instead of dashed and the fare panel never
  said they have no fares. A browser check now covers it.
- The route cache is now thread-safe. Under Flask's threaded server, a race could
  have surfaced as a spurious 404 "unknown airport".
- A huge integer `range` (for example 10^400) made every POST endpoint return
  500. It now returns 400.
- `max_stops` is limited to 0–32. Capped searches prune dominated (airport, legs)
  states, so the slowest alternatives request measured went from 3.8 s to 0.4 s.

## Changed
- CI: a push no longer cancels a manually started full-benchmark run. The
  full profile was reproduced on a GitHub-hosted runner (57/57 checks).
- `routing.py` is now a compatibility facade. `test_routes.py` is unchanged and
  passes.
- `closed` must be a list. A string such as `"CE"` used to be split into
  characters and now returns 400.
- `/?closed=<unknown>` now returns a 400 page instead of a 500.
- Maps of whole-globe graphs keep the 180° seam in the Pacific instead of at the
  widest empty gap, which could fall anywhere.
- The page heading, land note, legend and fare panel say when a graph is imported
  data instead of always calling it synthetic.
- The range-only graph uses spatial lookup instead of storing every pair.
- Dependencies are pinned (`requirements.txt`, `requirements-lock.txt`), and
  networkx is test-only.

## Moved
- v1 `results.jsonl` → `benchmarks/v1/results.jsonl`, with a reproduction and an
  explanation. `PROJECT.md` → `docs/REQUIREMENTS.md`. `RELEASE.md` was removed:
  it described database and Compose checks that do not apply to this project.
