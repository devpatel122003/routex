# RouteX

[![tests](https://github.com/devpatel122003/routex/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/devpatel122003/routex/actions/workflows/test.yml?query=branch%3Amain)

**A flight-route search lab: watch greedy, Dijkstra, A\* and ALT search an
airport map step by step, and see measured proof of what each one costs.**

Pick two airports, close airports, cap stops or limit range, and RouteX finds
the route with six algorithms and replays every step on a map. A benchmark
harness measures the same algorithms on graphs of up to 5,000 airports and on a
real airline network, checking every answer against networkx.

![Recorded demo: greedy dead-ends at E, closing E makes it replan through B, then Dijkstra and A* replay side by side on 1,000 airports](docs/demo.gif)

*Recorded from the running app in real time. Greedy flies to E because it looks
closest to D, hits a dead end and never backtracks; Dijkstra finds A → B → D.
The last scene is a typical query, not a hand-picked one.*

## Compare two searches fairly

Pick one connected airport pair in [the usage guide](docs/USAGE.md). Keep the graph and cost settings fixed, run Dijkstra, then switch to A* or ALT. Compare total cost before counting expanded nodes. Equal-cost routes can use different airports. Consult [the design notes](docs/DESIGN.md) for heuristic choices and [the benchmark record](BENCHMARKS.md) for broader comparisons.

## Why this project exists

Route search looks solved, but three questions decide whether a planner is
correct and fast, and they are usually answered by assumption:

1. **When does a shortcut rule fail?** Greedy search is fast but can walk into a
   dead end. RouteX shows where, and counts how often.
2. **How much work does a smarter search really save?** A\* and ALT should
   explore fewer airports than Dijkstra with the same answer. RouteX measures it
   on every query.
3. **Do answers stay correct when the network changes?** Every constraint
   (closed airports, range, stop cap) is part of the cache key, so a stale route
   is never served, and every exact answer is checked against networkx.

## Results

From the committed benchmark runs ([full tables and method](BENCHMARKS.md)).

| Question | Measured answer |
|---|---|
| How often does greedy fail? | On 5,000 airports it reached only **906 of 994** connected pairs, and its routes were a median **29.1% longer** |
| How much work does A\* save? | It explored a median **14–20%** of Dijkstra's airports (5,000 airports) and **7–10%** on the real OpenFlights network, with identical route lengths |
| How much more does ALT save? | **6–9%** of Dijkstra's airports on distance; **5%** on fares, where plain A\* needed 31% |
| Is it faster in practice? | Median cold query at 5,000 airports: Dijkstra **6,852.7 µs**, A\* **1,482.0 µs**, ALT **935.4 µs** |
| Are the answers correct? | **57/57** checks passed over **27,180** solver-query pairs against networkx, reproduced on a GitHub-hosted runner |
| How does it serve? | Under gunicorn: **476 / 967 / 1,783 req/s** with 1 / 2 / 4 workers, no errors |

![Median A*/Dijkstra expansion ratio by distance band and graph size](benchmarks/runs/2026-12-22-full-ebe6730/astar_ratio.svg)

A better estimate of the remaining distance is what makes a search cheaper.
ALT's landmark estimate helps most on fares, where straight-line distance says
little about price. One result went against expectation: A\* saved more on the
real hub-and-spoke network than on synthetic graphs.

## Quick start

Requires Python 3.12+.

```bash
git clone https://github.com/devpatel122003/routex.git
cd routex
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-lock.txt
python app.py
```

Open http://127.0.0.1:5000, pick `greedy` and press *Find route*, then switch to
`dijkstra`. Or run it in Docker:

```bash
docker build -t routex . && docker run --rm -p 8000:8000 routex
```

## Read a route trace

A route query combines a graph, two airports and an objective. Changes to the constraints can change which edges are usable before the search strategy even enters the comparison.

| Question | Relevant code |
| --- | --- |
| Why is an airport or connection missing? | [Ingestion](routex/ingest.py) and [graph construction](routex/graph.py) |
| Why was an edge rejected? | [Search filters and rejection reasons](routex/search.py) |
| How is the ALT bound obtained? | [Landmark selection and distance tables](routex/landmarks.py) |
| Which events reach the visualization? | [Trace recording](routex/trace.py) and [visualization](routex/viz.py) |

Start with a reachable pair and no closures. Close one intermediate airport and rerun the same algorithm. If the result disappears, remove the stop limit before concluding the graph is disconnected. A lower fare and a shorter distance answer different questions, so keep the objective fixed.

For a focused local check after setup, run `python -m pytest -q tests/test_algorithms.py tests/test_graph_ingest.py tests/test_docs.py`. The [test oracle](tests/oracle.py) provides a separate reference for checking results.

## Documentation

| Doc | What is in it |
|---|---|
| [Usage](docs/USAGE.md) | Demo walkthrough, gunicorn and Docker, the API, real OpenFlights data, tests and CI |
| [Architecture](docs/ARCHITECTURE.md) | The algorithms, how the pieces fit, project layout |
| [Design note](docs/DESIGN.md) | Key decisions and the alternatives rejected |
| [Benchmarks](BENCHMARKS.md) | Method, full tables, real-network and load results, how to reproduce |
| [Requirements](docs/REQUIREMENTS.md) | What RouteX must do and which test checks it |
| [Release notes](docs/RELEASE_NOTES.md) | Changes in v2.0.0 |

## Limitations

- Bundled graphs and fares are synthetic. Real data is the optional OpenFlights
  download, which is from June 2014 and has no fares.
- No schedules, layovers or seat availability are modelled.
- Benchmarks cover graphs up to 5,000 airports on one VM, plus a hosted rerun.
  Nothing is claimed beyond that.

## License

Code: [MIT](LICENSE). Natural Earth outlines in `data/geo/` are public domain.
OpenFlights data is not included; the download script fetches it under ODbL v1.0.

Author: Dev Patel.
