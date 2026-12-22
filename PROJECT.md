# RouteX | Constrained graph routing and algorithm comparison

**New repository** — devpatel122003/routex
**Release goal** — Demonstrate a route the baseline greedy algorithm misses and verify the minimum-distance solution.

Build from scratch. Use local fixtures and free tools by default. Never commit secrets, personal data, employer code, model weights or restricted datasets.

## Demonstration

Create a directed synthetic network where a seemingly attractive next stop leads to a dead end. Display the baseline greedy result beside Dijkstra and A*. Highlight rejected legs and show total distance, stops and expanded nodes. Clearly distinguish synthetic connections from scheduled routes.

## Required milestones

1. **Build the baseline.** Create a standalone Python Flask app and synthetic airport dataset. Implement a greedy baseline choosing the unvisited feasible neighbor closest to the destination, with deterministic ties, a default 6,000 km range and explicit dead-end detection.
2. **Graph model.** Implement a pure Python routing module with typed airport IDs, validated coordinates, directed edges and optional nonnegative fares. In a separate range-only mode build possible geographic legs. Filter by range, closure and direction before relaxing an edge. Use great-circle distances with consistent units. Cache immutable adjacency per graph version.
3. **Algorithms.** Implement BFS for fewest legs, heap-based Dijkstra for distance or fare and A* for distance using great-circle distance only where it is a valid lower bound. Use a zero heuristic otherwise. For a stop cap, track (airport, legs used) as the state. Preserve predecessor data and deterministic tie breaks. Distinguish unknown airports from no feasible path.
4. **API and map.** Implement a versioned route endpoint taking origin, destination, objective, range, algorithm and closed airports. Return itinerary, distance, stops, cost if known, nodes expanded and elapsed time. Show results on a local map or offline SVG with a comparison table. Include graph version, objective and all constraints in bounded cache keys.

## Acceptance checks

- [ ] Use a hand-checkable graph with routes A-B-D costing 2+9 and A-C-D costing 5+2. Cheapest path costs 7. Closing C raises it to 11. Treat costs as fares.
- [ ] Test a direct leg, same airport, unreachable node, asymmetric links, duplicate edges, invalid coordinates, the date line and the exact range boundary.
- [ ] Compare Dijkstra and A* distances against an independent oracle on seeded small graphs. Check feasible edges and total weight, allowing tied paths. Test a case where a stop limit changes the best path.
- [ ] Update a closure and verify stale cached paths are excluded. Test the versioned API contract.

**Benchmark.** Run identical seeded queries against greedy, Dijkstra and A* for distance. Report valid-route rate, excess distance versus optimum, node expansions, cold/warm latency and memory. Exclude impossible pairs from excess-distance averages. Separate graph build time. Defer K-shortest paths, spatial indexing and external caching until profiling supports them.

## Release checklist

- [ ] Provide one documented command each for setup, tests, demo and a small benchmark. Prefer native project commands. Include prerequisites, example inputs, expected outputs and cleanup.
- [ ] Run formatting, static checks, unit tests and integration tests. Add CI for the deterministic suite. Stub external services at their boundaries and clearly identify simulated results. Verify the demo from a clean checkout when possible.
- [ ] Put a short demo and an architecture diagram near the top of README. Include the main tradeoff, known limitations and a failure case. Use actual output for screenshots.
- [ ] Supply a reproducible benchmark script and BENCHMARKS.md with dataset, seed, code revision, hardware, versions, warmup, repetitions and measured results. Keep raw machine-readable output. Label unrun experiments pending. Do not invent metrics.
- [ ] Finish with changed files, commands and outcomes, missing dependencies, remaining risks and a 60-second interview walkthrough. Draft two resume bullets grounded in verified work only.

If a dependency is unavailable, finish independent work and provide exact reproduction commands. Keep the required implementation distinct from any fallback. Leave stretch work for a later change.
