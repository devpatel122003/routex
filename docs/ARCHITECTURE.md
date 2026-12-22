# Architecture

## The algorithms

| Algorithm | What it does | Exact? |
|---|---|---|
| `greedy` | Always moves to the reachable airport closest to the destination; never backtracks | No, can dead-end or take a longer route |
| `bfs` | Fewest flights (legs), ignoring distance | Yes, for number of legs |
| `dijkstra` | Expands airports in order of cost so far; the reference exact search | Yes |
| `astar` | Dijkstra plus an estimate of the remaining cost (great-circle distance, or distance × a proven minimum fare per km) | Yes |
| `alt` | A\* whose estimate comes from precomputed distances to and from 8 landmark airports, using the triangle inequality | Yes |
| `bidijkstra` | Searches forward from the origin and backward from the destination until they meet | Yes |
| Yen (`/v1/alternatives`) | The next-best k loopless routes | Yes |
| Pareto (`/v1/pareto`) | Every route where you cannot lower the fare without adding stops | Yes, capped and labelled if cut short |

Why ALT stays correct when airports close: removing flights can only make
routes longer, so a distance precomputed on the full network is still a valid
lower bound.

## How it fits together

```mermaid
flowchart LR
    CSV["data/fixture/*.csv<br/>or ROUTEX_DATA_DIR"] --> ING["routex.ingest<br/>validate + report"]
    SYN["routex.synth<br/>seeded graphs"] --> G
    ING --> G["routex.graph<br/>immutable snapshot<br/>CSR adjacency, version"]
    G --> SP["routex.spatial<br/>grid for range-only legs"]
    APP["app.py (Flask)<br/>/v1/* and /"] --> S["routex.search<br/>greedy · BFS · Dijkstra · A* · ALT<br/>bidirectional · Yen · Pareto"]
    S --> C["routex.cache<br/>bounded LRU<br/>key = version + all constraints"]
    S --> G
    S --> L["routex.landmarks<br/>ALT bounds, built once<br/>per graph and objective"]
    S --> T["routex.trace<br/>bounded events"]
    T --> UI["static/app.js<br/>map replay, compare"]
    APP --> V["routex.viz<br/>offline SVG"]
```

Key design choices (details in the [design note](DESIGN.md)):

- **Immutable graph snapshots with a version.** Each graph is built once into
  compact arrays (CSR adjacency: one flat list of neighbours plus offsets), so a
  search never sees a half-updated network.
- **Cache key = graph version + every constraint.** Closed airports, range, stop
  cap, objective and algorithm are all in the key, so a cached answer cannot be
  reused for a different network. The cache is bounded and thread-safe.
- **Three leg modes kept apart.** Synthetic fares, observed (imported) legs, and
  range-only legs, which are simulated great-circle hops found through a spatial
  grid and drawn dashed on the map.
- **Bounded traces.** Search events are recorded in batches with a hard cap, so
  replaying a large search cannot exhaust memory.

`routing.py` still exposes the v1 names (`graph`, `Graph`, `distance`, `points`,
`edges`) on top of the package, and `test_routes.py` is the unchanged v1 test.

## Project layout

```
app.py                  Flask app and /v1 API
routex/                 graph, search, landmarks, cache, trace, ingest, synth, viz
static/, templates/     map page and replay UI
bench.py, bench_report.py   benchmark harness and report generator
benchmarks/             committed benchmark and load-test runs
scripts/                OpenFlights download, load test, demo GIF recorder
tests/                  pytest suite, networkx oracle, browser smoke test
data/                   synthetic fixture and Natural Earth land outlines
docs/                   design note, requirements, release notes, screenshots
```
