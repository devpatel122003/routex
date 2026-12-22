# Using RouteX

## Demo walkthrough

1. **See greedy fail.** Open the app, pick `greedy` and press *Find route*. The
   replay stops at E, and the page explains why.
2. **Get the exact route.** Switch to `dijkstra`: A → B → D, 898.1 km.
3. **Close an airport.** Tick *B* under Closed airports. The route replans
   through C. Closures are part of each query, so a cached answer is never reused
   for the wrong network ([design note](DESIGN.md)).
4. **See alternatives.** Under the map, RouteX lists the next-best loopless
   routes (Yen's algorithm) and every fare-versus-stops trade-off. Hover any
   option, or any row of the comparison table, to outline it on the map.
5. **Compare on a large graph.** Choose the 1,000-airport graph, from `S022` to
   `S971`. Dijkstra expands 986 airports, A\* 650 and ALT 252, and all three
   find the same 22,977.3 km route.

The page also supports keyboard controls, replay pause/step/speed, shareable
links, reduced motion, a phone layout, and a server-rendered fallback that works
without JavaScript.

![Dijkstra and A* replayed on the same query, 1,000-airport graph](screenshots/3-compare-1000.png)

## Running it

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
