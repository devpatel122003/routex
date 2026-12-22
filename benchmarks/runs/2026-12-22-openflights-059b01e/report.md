Run `2026-12-22-openflights-059b01e` · profile `openflights` · revision `059b01e955f1` · seed 7 · 2026-12-22T02:51:11+00:00

Hardware: Intel(R) Xeon(R) Processor @ 2.10GHz, 4 usable CPUs, 16473340 kB, Linux-6.18.44-fc-v4990-x86_64-with-glibc2.39. Python 3.13.18, networkx 3.7 (oracle). Command: `python bench.py --profile openflights --out /tmp/claude-0/s/942099014810/scratchpad/ofrun`. Warmup: one untimed pass over every query and solver (also the correctness pass). Timed repeats: 5 (solver order rotated each repeat). Range 20,016 km on every query.

Validation: 10/10 checks passed ([validation.json](./validation.json)).

**Graphs**

| graph | version | airports | directed legs | build ms | queries | distinct pairs |
|---|---|---:|---:|---:|---:|---:|
| openflights | `openflights-bd3737062381` | 3,214 | 36,906 | 185.80 | 1,000 | 1,000 |

**Correctness and search effort** (exact solvers compared with networkx; tolerance rel 1e-09, abs 1e-06)

| graph | solver | feasible / queries | solved among feasible | airports expanded (mean) | legs examined (mean) |
|---|---|---:|---:|---:|---:|
| openflights | greedy/distance | 979 / 1,000 | 698 (71.3%) | 7.3 | 309.5 |
| openflights | dijkstra/distance | 979 / 1,000 | 979 (100.0%) | 1,595.3 | 20,777.8 |
| openflights | astar/distance | 979 / 1,000 | 979 (100.0%) | 226.2 | 3,660.9 |
| openflights | bidijkstra/distance | 979 / 1,000 | 979 (100.0%) | 1,123.1 | 15,603.1 |
| openflights | bfs/legs | 979 / 1,000 | 979 (100.0%) | 1,601.9 | 28,259.5 |

**Greedy baseline** (excess distance only where greedy and the oracle both found a route)

| graph | reached / feasible | excess km mean | excess km max | median excess % |
|---|---:|---:|---:|---:|
| openflights | 698 / 979 | 1,863.5 | 26,880.5 | 13.3 |

**Latency** (µs per `route()` call; cold = cache cleared, warm = identical repeat; p99 only with ≥1,000 samples; range shows the slowest and fastest per-repeat median)

| graph | solver | samples | cold p50 | cold p95 | cold p99 | per-repeat median range | warm p50 | warm hit rate | query peak KiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| openflights | greedy/distance | 5,000 | 276.8 | 567.4 | 1,314.6 | 245.2–297.1 | 38.7 | 100.0% | 33.8 |
| openflights | dijkstra/distance | 5,000 | 10,413.1 | 18,142.8 | 19,230.2 | 10,114.2–10,674.1 | 55.5 | 100.0% | 1,336.8 |
| openflights | astar/distance | 5,000 | 1,214.8 | 8,404.4 | 19,229.7 | 1,140.1–1,287.0 | 43.6 | 100.0% | 1,399.9 |
| openflights | bidijkstra/distance | 5,000 | 6,899.9 | 13,173.5 | 15,183.2 | 6,233.9–7,345.2 | 50.3 | 100.0% | 949.5 |
| openflights | bfs/legs | 5,000 | 11,471.5 | 15,049.1 | 15,718.2 | 11,012.0–12,435.2 | 56.5 | 100.0% | 1,306.8 |

**Trace on vs off** (cold calls; trace records every expansion, relaxation and rejection)

| graph | solver | p50 trace off µs | p50 trace on µs | ratio |
|---|---|---:|---:|---:|
| openflights | dijkstra/distance | 10,374.8 | 13,724.7 | 1.32× |
| openflights | astar/distance | 1,153.6 | 1,614.3 | 1.40× |

**When does A\* explore fewer airports?** (distance objective, reachable queries, split into thirds by great-circle distance)

| graph | band | queries | identical distance | Dijkstra median expanded | A* median expanded | median ratio | A* expanded fewer |
|---|---|---:|---:|---:|---:|---:|---:|
| openflights | short | 324 | 324 | 552.5 | 33.0 | 0.10 | 100% |
| openflights | medium | 326 | 326 | 1,585.5 | 103.0 | 0.08 | 100% |
| openflights | long | 329 | 329 | 2,553 | 162 | 0.07 | 100% |
