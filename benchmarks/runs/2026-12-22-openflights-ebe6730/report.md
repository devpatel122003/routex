Run `2026-12-22-openflights-ebe6730` · profile `openflights` · revision `ebe67309b7e2` · seed 7 · 2026-12-22T03:40:16+00:00

Hardware: Intel(R) Xeon(R) Processor @ 2.10GHz, 4 usable CPUs, 16473340 kB, Linux-6.18.44-fc-v4990-x86_64-with-glibc2.39. Python 3.13.18, networkx 3.7 (oracle). Command: `python bench.py --profile openflights --out ../of4`. Warmup: one untimed pass over every query and solver (also the correctness pass). Timed repeats: 5 (solver order rotated each repeat). Range 20,016 km on every query.

Validation: 11/11 checks passed ([validation.json](./validation.json)).

**Graphs**

| graph | version | airports | directed legs | build ms | ALT landmarks ms (KiB) | queries | distinct pairs |
|---|---|---:|---:|---:|---:|---:|---:|
| openflights | `openflights-bd3737062381` | 3,214 | 36,906 | 197.62 | distance 108.2 (402) | 1,000 | 1,000 |

**Correctness and search effort** (exact solvers compared with networkx; tolerance rel 1e-09, abs 1e-06)

| graph | solver | feasible / queries | solved among feasible | airports expanded (mean) | legs examined (mean) |
|---|---|---:|---:|---:|---:|
| openflights | greedy/distance | 979 / 1,000 | 698 (71.3%) | 7.3 | 309.5 |
| openflights | dijkstra/distance | 979 / 1,000 | 979 (100.0%) | 1,595.3 | 20,777.8 |
| openflights | astar/distance | 979 / 1,000 | 979 (100.0%) | 226.2 | 3,660.9 |
| openflights | alt/distance | 979 / 1,000 | 979 (100.0%) | 117.1 | 1,952.5 |
| openflights | bidijkstra/distance | 979 / 1,000 | 979 (100.0%) | 1,123.1 | 15,603.1 |
| openflights | bfs/legs | 979 / 1,000 | 979 (100.0%) | 1,601.9 | 28,259.5 |

**Greedy baseline** (excess distance only where greedy and the oracle both found a route)

| graph | reached / feasible | excess km mean | excess km max | median excess % |
|---|---:|---:|---:|---:|
| openflights | 698 / 979 | 1,863.5 | 26,880.5 | 13.3 |

**Latency** (µs per `route()` call; cold = cache cleared, warm = identical repeat; p99 only with ≥1,000 samples; range shows the slowest and fastest per-repeat median)

| graph | solver | samples | cold p50 | cold p95 | cold p99 | per-repeat median range | warm p50 | warm hit rate | query peak KiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| openflights | greedy/distance | 5,000 | 271.7 | 557.7 | 1,150.3 | 231.9–299.6 | 38.4 | 100.0% | 33.8 |
| openflights | dijkstra/distance | 5,000 | 10,331.6 | 17,617.5 | 18,459.3 | 9,639.9–10,632.2 | 54.0 | 100.0% | 1,336.8 |
| openflights | astar/distance | 5,000 | 1,291.6 | 8,806.7 | 21,627.0 | 1,233.5–1,357.6 | 45.5 | 100.0% | 1,399.9 |
| openflights | alt/distance | 5,000 | 1,090.7 | 5,576.6 | 22,027.2 | 996.1–1,231.8 | 41.8 | 100.0% | 1,390.5 |
| openflights | bidijkstra/distance | 5,000 | 6,906.0 | 12,959.9 | 14,733.7 | 6,726.6–7,375.7 | 49.8 | 100.0% | 949.5 |
| openflights | bfs/legs | 5,000 | 11,896.1 | 15,055.5 | 16,090.6 | 11,115.1–12,347.6 | 57.1 | 100.0% | 1,306.8 |

**Trace on vs off** (cold calls; trace records every expansion, relaxation and rejection)

| graph | solver | p50 trace off µs | p50 trace on µs | ratio |
|---|---|---:|---:|---:|
| openflights | dijkstra/distance | 10,133.2 | 13,135.6 | 1.30× |
| openflights | astar/distance | 1,253.6 | 1,679.4 | 1.34× |

**When does A\* explore fewer airports?** (distance objective, reachable queries, split into thirds by great-circle distance)

| graph | band | queries | identical distance | Dijkstra median expanded | A* median expanded | median ratio | A* expanded fewer | ALT median expanded | ALT median ratio |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| openflights | short | 324 | 324 | 552.5 | 33.0 | 0.10 | 100% | 16.5 | 0.04 |
| openflights | medium | 326 | 326 | 1,585.5 | 103.0 | 0.08 | 100% | 43.5 | 0.03 |
| openflights | long | 329 | 329 | 2,553 | 162 | 0.07 | 100% | 79 | 0.03 |
