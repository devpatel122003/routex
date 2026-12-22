# RouteX v2: status against the brief

Branch `claude/keen-bell-smuq0p`, baseline `04962d494f03d1e03a528babb94adaacc34ded94`
(main). Merged to `main` through PR #1 and PR #2 at Dev's request. Nothing was released or deployed.

| Stage | Status | Evidence |
|---|---|---|
| 0 Baseline | Done | v1: 2/2 tests pass. `bench.py` reproduced 29/33/33 exactly (`benchmarks/v1/`). Defects found: `/?closed=Z` returned 500, and `closed:"CE"` was split into characters. Both are fixed and tested. `test_routes.py` is kept byte-for-byte as the characterization test. Design note: `docs/DESIGN.md` |
| 1 Data and graph semantics | Done | `routex/ingest.py` (manifest provenance and rejection report), `graph.py` (immutable CSR snapshots, three modes), `spatial.py` (grid vs brute force, poles and antimeridian). Bundled offline fixture is in `data/fixture/`. Licensed import works via `ROUTEX_DATA_DIR`. Optional real network: `scripts/fetch_openflights.py` (ODbL, routes as of June 2014, SHA-256 checked) writes `data/openflights/`, which is not committed |
| 2 Algorithms and constraints | Done | BFS, Dijkstra, A\* (distance and proven fare floor), ALT (A\* with landmark bounds, `routex/landmarks.py`), greedy, bidirectional Dijkstra with fallback, Yen (k ≤ 10), capped Pareto. `tests/test_algorithms.py` checks them against an exhaustive oracle and covers the named edge cases. `tests/test_cache.py` checks cache keys and closures |
| 3 Interactive map | Done, one item deferred | `templates/index.html`, `static/app.js`: offline projection with 180° wrap, every requested control, legend with text, replay with pause/step/speed/cancel, keyboard, reduced motion, compare, share URL, SVG fallback. Natural Earth 110m land outlines (public domain, `data/geo/land-110m.json`, made by `scripts/simplify_land.py`) are drawn on world-scale graphs. Hovering or focusing a table row or an alternative highlights that path on the map. **Deferred:** the optional MapLibre layer |
| 4 Scale and correctness | Done | `bench.py --profile full`: all ordered pairs on the fixture, plus 1,000 queries each at 100/1,000/5,000 airports. 57/57 validation checks pass (run `2026-12-22-full-ebe6730`). OpenFlights profile: 11/11 (run `2026-12-22-openflights-ebe6730`). Load test under gunicorn: `benchmarks/load/2026-12-22-ebe6730`. Browser tests: `tests/browser/smoke.mjs`, 17/17. No C++/PostGIS (no measured bottleneck) |
| 5 Showcase | Done (no narrated video) | `docs/demo.gif` recorded from the app by `scripts/record_demo_gif.mjs`, README five-step demo, `docs/demo.md` timed script, real screenshots, `astar_ratio.svg` and `expanded_by_query.svg` generated from raw data, `docs/ARTICLE.md` draft |
| 6 Reproducible evidence | Done | Run directory with meta, raw gz JSONL, validation, generated tables. `.github/workflows/test.yml`: tests, browser smoke and a Docker build-and-run check on every push and pull request; full benchmark on manual dispatch; timeouts, least privilege, locked deps. `Dockerfile` verified locally (build, health check, non-root user, an ALT route). The hosted `tests` job passed on PR #1 and on `main` after the merge (`492a8a9`); the README badge shows its live status |
| Review fixes | Done | An independent review found two defects, both fixed with regression tests: a huge `range` (`10**400`) returned 500 instead of 400, and an unbounded `max_stops` let Yen run for about 12 s. `max_stops` is now 0–32, and capped searches prune dominated (airport, legs) states. The route cache is now thread-safe |
| 7 Presentation and release gate | Done locally | README, `docs/INTERVIEW.md`, `docs/RELEASE_NOTES.md`, `docs/launch/`. Fresh clone verified with lint, format, mypy, 220 tests, bench smoke, the OpenFlights download and import, and 17/17 browser checks |

## Known gaps and next exact actions

1. The `full-benchmark` job runs only on manual dispatch; start it from the Actions tab
   if you want hosted evidence for the full run too.
2. Optional MapLibre layer: add only with a self-hosted style. No paid tiles.
3. Optional: record the narrated 75-second video following `docs/demo.md`.
4. Other portfolio repos (AgentForge, RelayQ, FlashKV, RecallDB, VisionEdge) and the
   portfolio site were not started. This session had access to `routex` only.
