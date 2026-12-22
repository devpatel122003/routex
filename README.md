# RouteX

[![tests](https://github.com/devpatel122003/routex/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/devpatel122003/routex/actions/workflows/test.yml?query=branch%3Amain)

**A flight-route search engine and visual lab that shows how different search
algorithms find (or fail to find) a route, and measures what each one costs.**

You pick two airports, close airports, cap the number of stops or limit aircraft
range, and RouteX finds the route with six different algorithms. Every search can
be replayed step by step on a map, so you can watch where each one looks. A
benchmark harness then measures the same algorithms on graphs of up to 5,000
airports and on a real airline network, checking every answer against an
independent library.

![Recorded demo: greedy dead-ends at E, closing E makes it replan through B, then Dijkstra and A* replay side by side on 1,000 airports](docs/demo.gif)

*Recorded from the running app by `scripts/record_demo_gif.mjs`, in real time.
From A, airport E looks closest to D, so greedy flies there; E has no onward
flight and greedy never backtracks. Dijkstra finds A → B → D. In the last scene
both searches find the same route; A\* expands 62 airports and Dijkstra 284
(0.22×), close to the benchmark median for that graph, so it is a typical query,
not a hand-picked one.*

## Contents

- [Why this project exists](#why-this-project-exists)
- [Results at a glance](#results-at-a-glance)
- [What you can do with it](#what-you-can-do-with-it)
- [The algorithms](#the-algorithms)
- [Quick start](#quick-start)
- [API](#api)
- [Measured results in detail](#measured-results-in-detail)
- [How it works](#how-it-works)
- [Real data (OpenFlights)](#real-data-openflights)
- [Testing and CI](#testing-and-ci)
- [Project layout](#project-layout)
- [Limitations](#limitations)
- [License](#license)

## Why this project exists

Route search looks solved: run Dijkstra and you are done. In practice, three
questions decide whether a route planner is correct and fast, and they are
usually answered by assumption instead of measurement:

1. **When does a shortcut rule fail?** A greedy rule ("always fly to the airport
   that looks closest to the destination") is fast and easy to write, but it can
   walk into a dead end and never recover. RouteX shows exactly where that
   happens and counts how often it happens on larger graphs.
2. **Does a smarter search actually save work, and how much?** A\* and ALT are
   supposed to explore fewer airports than Dijkstra without changing the answer.
   The saving depends on the graph, the distance and what you optimise (distance
   or fare). RouteX measures it on every query instead of quoting a textbook.
3. **Do the answers stay correct when the network changes?** Closing an airport
   or changing range must never return a cached route that is no longer valid.
   In RouteX every constraint is part of the cache key, and every exact answer in
   the benchmark is checked against [networkx](https://networkx.org/).

The goal is a project where every claim in this README comes from a committed,
reproducible benchmark run.

## Results at a glance

All numbers below are from the committed runs in [`benchmarks/`](benchmarks/).
Graphs are seeded synthetic graphs unless marked OpenFlights.

| Question | Measured answer |
|---|---|
| How often does greedy fail? | 5,000-airport graph: it reached only **906 of 994** connected pairs, and where it did arrive its median route was **29.1% longer** than the shortest. On OpenFlights: 698 of 979, 13.3% longer |
| How much work does A\* save? | Median **0.14× to 0.20×** of the airports Dijkstra explores (5,000 airports), and **0.07× to 0.10×** on the real OpenFlights network, with identical route lengths on every query |
| How much more does ALT save? | **0.06× to 0.09×** of Dijkstra's airports on distance. On fares, where the plain A\* estimate is weak, ALT explored **0.05×** against A\*'s 0.31× |
| Is it faster in wall-clock time? | 5,000 airports, cold cache, median per query: Dijkstra **6,852.7 µs**, A\* **1,482.0 µs**, ALT **935.4 µs** (distance) |
| What does ALT cost? | About **92 ms** and **625 KiB** of precomputation per graph and objective, done once |
| Are the answers correct? | **57/57** validation checks passed over **27,180** solver-query pairs against networkx; 11/11 on OpenFlights |
| How does it serve under load? | Under gunicorn, cache-miss requests reached **476 / 967 / 1,783 req/s** with 1 / 2 / 4 workers, p99 12.69 / 6.76 / 4.20 ms, no errors |

![Median A*/Dijkstra expansion ratio by distance band and graph size](benchmarks/runs/2026-12-22-full-ebe6730/astar_ratio.svg)

**What this shows:** a better lower bound (the estimate of the remaining
distance) is what makes a search cheaper. A\*'s straight-line estimate already
cuts the work 5 to 7 times. ALT's landmark estimate cuts it again, and helps most
on fares, where a straight-line distance says little about price. One finding
went against expectation: A\* saved more on the real hub-and-spoke airline
network than on the synthetic graphs.

## What you can do with it

1. **See greedy fail.** Open the app, pick `greedy` and press *Find route*. The
   replay stops at E, and the page explains why.
2. **Get the exact route.** Switch to `dijkstra`: A → B → D, 898.1 km.
3. **Close an airport.** Tick *B* under Closed airports. The route replans
   through C. Closures are part of each query, so a cached answer is never reused
   for the wrong network ([design note](docs/DESIGN.md)).
4. **See alternatives.** Under the map, RouteX lists the next-best loopless
   routes (Yen's algorithm) and every fare-versus-stops trade-off. Hover any
   option, or any row of the comparison table, to outline it on the map.
5. **Compare on a large graph.** Choose the 1,000-airport graph, from `S022` to
   `S971`. Dijkstra expands 986 airports, A\* 650 and ALT 252, and all three
   find the same 22,977.3 km route.

The page also supports keyboard controls, replay pause/step/speed, shareable
links, reduced motion, a phone layout, and a server-rendered fallback that works
without JavaScript.

![Dijkstra and A* replayed on the same query, 1,000-airport graph](docs/screenshots/3-compare-1000.png)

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

## Quick start

Requires Python 3.12 or newer and Git.

```bash
git clone https://github.com/devpatel122003/routex.git
cd routex
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-lock.txt
python app.py
```

Open http://127.0.0.1:5000. Stop the server with Ctrl+C.

`python app.py` is Flask's development server. To serve it the way the load test
measured it, use gunicorn or Docker:

```bash
gunicorn --workers 2 --bind 127.0.0.1:8000 app:app
```

```bash
docker build -t routex . && docker run --rm -p 8000:8000 routex
```

The image runs gunicorn as a non-root user, has a health check, and contains
only the bundled synthetic data.

## API

```bash
curl -s localhost:5000/v1/route -H 'content-type: application/json' \
  -d '{"origin":"A","destination":"D","objective":"fare","algorithm":"dijkstra"}'
```

That returns `"cost": 7` via C. Add `"closed":["C"]` and you get 11 via B.

| Endpoint | Purpose |
|---|---|
| `POST /v1/route` | `origin`, `destination`, `algorithm` (greedy, dijkstra, astar, alt, bfs, bidijkstra; alt needs stored legs), `objective` (distance, fare, legs), `closed`, `range` (km, default 6000), `max_stops` (0–32 intermediate airports, or null), optional `graph`; `range_only: true` keeps the v1 meaning |
| `POST /v1/trace` | Same body as `/v1/route`; returns the result plus the first batch of search events |
| `GET /v1/trace/<id>?offset=&limit=` | Further trace batches |
| `POST /v1/alternatives` | Yen's k loopless shortest paths (`k` ≤ 10) |
| `POST /v1/pareto` | Every non-dominated (fare, legs) itinerary, capped and labelled if incomplete |
| `GET /v1/graphs`, `/v1/graphs/<name>` | Graph list; airports, legs and metadata |
| `GET /svg?…` | Offline SVG of a query, which also works without JavaScript |
| `GET /healthz` | Health check |

Unknown airports return 404. An infeasible route returns an empty itinerary with
an `explanation`. Invalid constraints return 400.

## Measured results in detail

The blocks below are generated by `bench_report.py` from the raw run data and
are not edited by hand. Full tables, method and confounders are in
[BENCHMARKS.md](BENCHMARKS.md).

### Synthetic graphs (5 to 5,000 airports)

<!-- bench:start -->
<!-- generated by bench_report.py; do not edit by hand -->
- On the 5-airport teaching graph, all 20 ordered pairs: 6 are connected; greedy reaches 5 of them.
- 5,000-airport seeded graph, 1,000 queries: greedy reaches 906 of 994 connected pairs; where it does arrive, its median route is 29.1% longer than the shortest.
- Same graph: A* expands a median 0.20× of Dijkstra's airports on the longest third of queries and 0.14× on the shortest third, with identical route distance in 661 of 661 of those queries.
- ALT (A* plus landmark bounds) on the same queries: 0.06× (shortest third) and 0.09× (longest third) of Dijkstra's airports; on fares 0.05× against A*'s 0.31×. Landmark preprocessing: 92 ms per objective, once per graph.
- Exact solvers were checked against an independent networkx oracle: 57/57 validation checks passed over 27,180 solver-query pairs.

Run `2026-12-22-full-ebe6730`, revision `ebe67309b7e2`, Intel(R) Xeon(R) Processor @ 2.10GHz. [Full tables](BENCHMARKS.md) · [raw data](benchmarks/runs/2026-12-22-full-ebe6730).

<!-- bench:end -->

These are seeded random geometric graphs, not airline networks; see the
[benchmark method and limits](BENCHMARKS.md).

### Real airline network (OpenFlights)

Synthetic graphs connect each airport to its neighbours, which looked like the
best case for A\*'s straight-line estimate, so the benchmark was rerun on the
OpenFlights route map, a real hub-and-spoke network. The data is historical
(last updated June 2014) and has no fares, so only distance and fewest-legs
searches run. The expectation was wrong: A\* saved more here, not less.

<!-- bench-openflights:start -->
<!-- generated by bench_report.py; do not edit by hand -->
- OpenFlights network (3,214 airports, 36,906 directed legs, route data frozen in June 2014), 1,000 random airport pairs: 979 are connected.
- Greedy reaches 698 of 979; where it arrives, its median route is 13.3% longer than the shortest.
- A* expanded fewer airports than Dijkstra on 978 of 979 connected pairs (median ratio 0.07–0.10× by distance band), with identical distance on 979. Cold p50: Dijkstra 10,331.6 µs, A* 1,291.6 µs.
- ALT (A* plus landmark bounds): median 0.03–0.04× of Dijkstra's airports, identical distance on 979; cold p50 1,090.7 µs.
- 11/11 validation checks passed over 5,000 solver-query pairs (no fares in this data, so fare solvers were not run).

Run `2026-12-22-openflights-ebe6730`, revision `ebe67309b7e2`. Data: [OpenFlights](https://openflights.org/data.php), ODbL. [Full tables](BENCHMARKS.md#real-network-openflights) · [raw data](benchmarks/runs/2026-12-22-openflights-ebe6730).

<!-- bench-openflights:end -->

### Serving under load

Under gunicorn on the same 4-CPU VM, cold Dijkstra requests on the 1,000-airport
graph (nearly all cache misses) reached 476 req/s with 1 worker, 967 with 2 and
1,783 with 4, with p99 at 12.69, 6.76 and 4.20 ms and no errors. Repeated
queries (cache hits) reached 1,459 to 5,005 req/s. The load generator shared the
server's CPUs; method and limits are in
[BENCHMARKS.md](BENCHMARKS.md#serving-under-load-gunicorn).

### Reproduce

```bash
python bench.py --profile full --out runs/full     # about 10 minutes on 1 core
python bench_report.py runs/full                   # tables and charts from that run
python scripts/loadtest.py                         # gunicorn load test
```

## How it works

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

Key design choices (details in the [design note](docs/DESIGN.md)):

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

## Real data (OpenFlights)

```bash
python scripts/fetch_openflights.py      # downloads ~3 MB, writes data/openflights/
python app.py                            # the graph list now includes "openflights"
```

The script downloads `airports.dat` and `routes.dat` from the OpenFlights
repository, refuses files whose SHA-256 differs from the benchmarked snapshot
(pass `--allow-changed` to accept them), keeps direct routes only, and stores one
leg per directed airport pair: 3,214 airports and 36,906 legs. Nothing is
inferred, and the output is ignored by git.

- **License:** Open Database License (ODbL) v1.0. Credit OpenFlights, and
  license any database you publish from it under the ODbL. OpenFlights asks for
  a license for derived images, so this repository publishes no maps or charts
  drawn from it.
- **Age:** the route data stopped updating in June 2014. It shows which airport
  pairs some airline flew then, not today's network.
- **No fares:** fare searches return no route; distance and fewest-legs work.

## Testing and CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q                      # unit, oracle, API and docs-link tests
ruff check . && mypy routex app.py       # lint and type checks
python bench.py                          # benchmark smoke profile, ~3 s
node tests/browser/smoke.mjs             # 17 browser checks (Node 22 + Playwright)
```

GitHub Actions runs four jobs: the test suite with lint, types and a benchmark
smoke run; the browser checks; a Docker build that serves a real route; and the
full benchmark on manual dispatch.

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

## Limitations

- Bundled graphs are synthetic. Real data is the optional OpenFlights download
  (historical, no fares) or any licensed dataset you import with
  `python -m routex.ingest <dir>`.
- Fares are synthetic units (`SYN`), not prices. No schedules, layover times or
  seat availability are modelled.
- Range-only legs are simulated great-circle hops, drawn dashed. They are not
  real services.
- The map is a schematic equirectangular projection; world-scale graphs show
  Natural Earth land outlines (public domain) for orientation only.
- Benchmarks ran on one shared VM, on synthetic graphs up to 5,000 airports and
  the 3,214-airport OpenFlights network, and the full synthetic run was
  reproduced on a GitHub-hosted runner with the same 57/57 checks and identical
  work counts ([details](BENCHMARKS.md#hosted-reproduction-github-actions)).
  Nothing is claimed beyond that.

## License

Code: [MIT](LICENSE). Natural Earth land outlines in `data/geo/` are public
domain. OpenFlights data is not included in this repository; the download script
fetches it under its own license (ODbL v1.0, see [Real data](#real-data-openflights)).

## More

[Benchmarks](BENCHMARKS.md) · [Design note](docs/DESIGN.md) ·
[Requirements](docs/REQUIREMENTS.md) · [Release notes](docs/RELEASE_NOTES.md)

Author: Dev Patel.
