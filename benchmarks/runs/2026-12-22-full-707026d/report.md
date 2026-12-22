Run `2026-12-22-full-707026d` · profile `full` · revision `707026d428b4` · seed 7 · 2026-12-22T01:48:09+00:00

Hardware: Intel(R) Xeon(R) Processor @ 2.10GHz, 4 usable CPUs, 16473340 kB, Linux-6.18.44-fc-v4990-x86_64-with-glibc2.39. Python 3.13.18, networkx 3.7 (oracle). Command: `python bench.py --profile full --out ../full-run`. Warmup: one untimed pass over every query and solver (also the correctness pass). Timed repeats: 5 (solver order rotated each repeat). Range 6,000 km on every query.

Validation: 49/49 checks passed ([validation.json](./validation.json)).

**Graphs**

| graph | version | airports | directed legs | build ms | queries | distinct pairs |
|---|---|---:|---:|---:|---:|---:|
| fixture | `fixture-1` | 5 | 5 | 0.22 | 20 | 20 |
| 100 | `c21703016135` | 100 | 400 | 6.38 | 1,000 | 1,000 |
| 1000 | `4bb97101baea` | 1,000 | 3,999 | 50.55 | 1,000 | 1,000 |
| 5000 | `9ce343278976` | 5,000 | 19,988 | 277.67 | 1,000 | 1,000 |

**Correctness and search effort** (exact solvers compared with networkx; tolerance rel 1e-09, abs 1e-06)

| graph | solver | feasible / queries | solved among feasible | airports expanded (mean) | legs examined (mean) |
|---|---|---:|---:|---:|---:|
| fixture | greedy/distance | 6 / 20 | 5 (83.3%) | 1.6 | 1 |
| fixture | dijkstra/distance | 6 / 20 | 6 (100.0%) | 1.9 | 1.2 |
| fixture | astar/distance | 6 / 20 | 6 (100.0%) | 1.7 | 1.1 |
| fixture | bidijkstra/distance | 6 / 20 | 6 (100.0%) | 1.6 | 1.4 |
| fixture | dijkstra/fare | 6 / 20 | 6 (100.0%) | 1.9 | 1.1 |
| fixture | astar/fare | 6 / 20 | 6 (100.0%) | 1.9 | 1.1 |
| fixture | bidijkstra/fare | 6 / 20 | 6 (100.0%) | 1.8 | 1.4 |
| fixture | bfs/legs | 6 / 20 | 6 (100.0%) | 1.9 | 1.2 |
| 100 | greedy/distance | 985 / 1,000 | 958 (97.3%) | 7.8 | 27.4 |
| 100 | dijkstra/distance | 985 / 1,000 | 985 (100.0%) | 51.0 | 200.1 |
| 100 | astar/distance | 985 / 1,000 | 985 (100.0%) | 15.0 | 56.1 |
| 100 | bidijkstra/distance | 985 / 1,000 | 985 (100.0%) | 28.8 | 114.5 |
| 100 | dijkstra/fare | 985 / 1,000 | 985 (100.0%) | 51.0 | 200.3 |
| 100 | astar/fare | 985 / 1,000 | 985 (100.0%) | 24.0 | 92.2 |
| 100 | bidijkstra/fare | 985 / 1,000 | 985 (100.0%) | 28.3 | 112.4 |
| 100 | bfs/legs | 985 / 1,000 | 985 (100.0%) | 51.1 | 200.5 |
| 1000 | greedy/distance | 987 / 1,000 | 875 (88.7%) | 19.8 | 75.6 |
| 1000 | dijkstra/distance | 987 / 1,000 | 987 (100.0%) | 505.2 | 2,016.5 |
| 1000 | astar/distance | 987 / 1,000 | 987 (100.0%) | 119.6 | 474.4 |
| 1000 | bidijkstra/distance | 987 / 1,000 | 987 (100.0%) | 294.3 | 1,175.1 |
| 1000 | dijkstra/fare | 987 / 1,000 | 987 (100.0%) | 504.8 | 2,015.0 |
| 1000 | astar/fare | 987 / 1,000 | 987 (100.0%) | 224.1 | 892.3 |
| 1000 | bidijkstra/fare | 987 / 1,000 | 987 (100.0%) | 287.1 | 1,146.4 |
| 1000 | bfs/legs | 987 / 1,000 | 987 (100.0%) | 506.4 | 2,021.4 |
| 5000 | greedy/distance | 994 / 1,000 | 906 (91.1%) | 37.4 | 146.0 |
| 5000 | dijkstra/distance | 994 / 1,000 | 994 (100.0%) | 2,480.0 | 9,910.7 |
| 5000 | astar/distance | 994 / 1,000 | 994 (100.0%) | 491.6 | 1,961.7 |
| 5000 | bidijkstra/distance | 994 / 1,000 | 994 (100.0%) | 1,495.7 | 5,974.3 |
| 5000 | dijkstra/fare | 994 / 1,000 | 994 (100.0%) | 2,479.9 | 9,910.4 |
| 5000 | astar/fare | 994 / 1,000 | 994 (100.0%) | 1,032.2 | 4,122.8 |
| 5000 | bidijkstra/fare | 994 / 1,000 | 994 (100.0%) | 1,466.4 | 5,856.7 |
| 5000 | bfs/legs | 994 / 1,000 | 994 (100.0%) | 2,478.1 | 9,903.0 |

**Greedy baseline** (excess distance only where greedy and the oracle both found a route)

| graph | reached / feasible | excess km mean | excess km max | median excess % |
|---|---:|---:|---:|---:|
| fixture | 5 / 6 | 0.0 | 0.0 | 0.0 |
| 100 | 958 / 985 | 5,623.0 | 81,510.4 | 10.6 |
| 1000 | 875 / 987 | 4,531.9 | 37,141.2 | 25.1 |
| 5000 | 906 / 994 | 4,133.6 | 21,742.3 | 29.1 |

**Latency** (µs per `route()` call; cold = cache cleared, warm = identical repeat; p99 only with ≥1,000 samples; range shows the slowest and fastest per-repeat median)

| graph | solver | samples | cold p50 | cold p95 | cold p99 | per-repeat median range | warm p50 | warm hit rate | query peak KiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fixture | greedy/distance | 100 | 6.4 | 15.1 | — | 6.2–7.5 | 2.9 | 100.0% | 4.4 |
| fixture | dijkstra/distance | 100 | 7.1 | 14.0 | — | 6.7–7.9 | 3.0 | 100.0% | 4.7 |
| fixture | astar/distance | 100 | 8.5 | 20.3 | — | 8.3–9.1 | 3.0 | 100.0% | 4.8 |
| fixture | bidijkstra/distance | 100 | 8.2 | 14.0 | — | 7.8–8.5 | 3.1 | 100.0% | 5.0 |
| fixture | dijkstra/fare | 100 | 7.3 | 14.4 | — | 7.1–8.1 | 3.0 | 100.0% | 4.7 |
| fixture | astar/fare | 100 | 8.8 | 19.0 | — | 8.6–10.1 | 3.2 | 100.0% | 4.9 |
| fixture | bidijkstra/fare | 100 | 8.6 | 16.6 | — | 8.3–8.8 | 3.1 | 100.0% | 5.0 |
| fixture | bfs/legs | 100 | 7.3 | 14.5 | — | 7.1–7.6 | 3.0 | 100.0% | 5.4 |
| 100 | greedy/distance | 5,000 | 24.3 | 57.2 | 85.8 | 21.9–28.6 | 3.7 | 100.0% | 23.2 |
| 100 | dijkstra/distance | 5,000 | 102.5 | 188.6 | 213.1 | 93.1–122.6 | 5.1 | 100.0% | 55.1 |
| 100 | astar/distance | 5,000 | 48.0 | 153.7 | 268.3 | 43.3–56.7 | 4.8 | 100.0% | 55.6 |
| 100 | bidijkstra/distance | 5,000 | 57.7 | 124.5 | 150.2 | 52.7–65.1 | 4.9 | 100.0% | 40.0 |
| 100 | dijkstra/fare | 5,000 | 105.3 | 189.4 | 210.4 | 97.0–118.4 | 5.1 | 100.0% | 54.8 |
| 100 | astar/fare | 5,000 | 72.4 | 211.8 | 281.8 | 66.5–82.9 | 5.0 | 100.0% | 55.5 |
| 100 | bidijkstra/fare | 5,000 | 57.3 | 123.4 | 148.0 | 53.1–64.7 | 4.8 | 100.0% | 40.1 |
| 100 | bfs/legs | 5,000 | 88.1 | 157.7 | 174.8 | 82.5–98.3 | 4.8 | 100.0% | 55.7 |
| 1000 | greedy/distance | 5,000 | 87.6 | 157.5 | 212.5 | 83.3–89.7 | 14.5 | 100.0% | 21.8 |
| 1000 | dijkstra/distance | 5,000 | 1,260.3 | 2,376.5 | 2,502.8 | 1,225.9–1,285.9 | 19.1 | 100.0% | 314.5 |
| 1000 | astar/distance | 5,000 | 352.8 | 1,461.4 | 3,603.3 | 342.3–358.2 | 17.5 | 100.0% | 357.8 |
| 1000 | bidijkstra/distance | 5,000 | 615.6 | 1,658.5 | 2,039.8 | 518.4–672.1 | 18.3 | 100.0% | 249.0 |
| 1000 | dijkstra/fare | 5,000 | 1,289.9 | 2,490.7 | 2,800.5 | 1,199.5–1,341.3 | 19.6 | 100.0% | 314.6 |
| 1000 | astar/fare | 5,000 | 647.3 | 2,633.5 | 3,565.4 | 619.9–659.6 | 18.2 | 100.0% | 337.2 |
| 1000 | bidijkstra/fare | 5,000 | 647.2 | 1,642.3 | 1,895.9 | 613.4–665.0 | 18.6 | 100.0% | 243.9 |
| 1000 | bfs/legs | 5,000 | 1,069.9 | 2,004.4 | 2,122.6 | 1,028.4–1,095.7 | 19.1 | 100.0% | 312.9 |
| 5000 | greedy/distance | 5,000 | 199.6 | 317.3 | 379.2 | 175.8–214.7 | 58.7 | 100.0% | 20.9 |
| 5000 | dijkstra/distance | 5,000 | 6,884.9 | 12,680.7 | 14,024.8 | 6,671.7–7,106.0 | 74.1 | 100.0% | 1,998.9 |
| 5000 | astar/distance | 5,000 | 1,454.6 | 5,487.8 | 11,445.7 | 1,268.3–1,602.8 | 64.1 | 100.0% | 2,335.5 |
| 5000 | bidijkstra/distance | 5,000 | 3,362.1 | 8,580.0 | 10,683.2 | 3,225.3–3,476.2 | 71.5 | 100.0% | 1,195.7 |
| 5000 | dijkstra/fare | 5,000 | 6,987.0 | 12,709.6 | 13,833.6 | 6,816.1–7,318.9 | 73.7 | 100.0% | 1,988.6 |
| 5000 | astar/fare | 5,000 | 3,260.4 | 12,488.0 | 19,076.6 | 3,066.0–3,416.1 | 70.2 | 100.0% | 2,027.0 |
| 5000 | bidijkstra/fare | 5,000 | 3,251.4 | 8,214.5 | 10,291.0 | 2,988.3–3,423.8 | 69.8 | 100.0% | 1,170.6 |
| 5000 | bfs/legs | 5,000 | 5,706.4 | 10,491.6 | 11,549.6 | 5,444.4–5,900.7 | 74.0 | 100.0% | 1,976.6 |

**Trace on vs off** (cold calls; trace records every expansion, relaxation and rejection)

| graph | solver | p50 trace off µs | p50 trace on µs | ratio |
|---|---|---:|---:|---:|
| fixture | dijkstra/distance | 6.8 | 8.5 | 1.25× |
| fixture | astar/distance | 8.3 | 10.2 | 1.23× |
| 100 | dijkstra/distance | 101.5 | 155.8 | 1.53× |
| 100 | astar/distance | 47.2 | 64.5 | 1.37× |
| 1000 | dijkstra/distance | 1,200.3 | 1,797.3 | 1.50× |
| 1000 | astar/distance | 354.8 | 481.3 | 1.36× |
| 5000 | dijkstra/distance | 6,754.6 | 10,797.3 | 1.60× |
| 5000 | astar/distance | 1,475.5 | 2,053.3 | 1.39× |

**When does A\* explore fewer airports?** (distance objective, reachable queries, split into thirds by great-circle distance)

| graph | band | queries | identical distance | Dijkstra median expanded | A* median expanded | median ratio | A* expanded fewer |
|---|---|---:|---:|---:|---:|---:|---:|
| fixture | short | 1 | 1 | 2 | 2 | 1.00 | 0% |
| fixture | medium | 2 | 2 | 2.5 | 2.0 | 0.83 | 50% |
| fixture | long | 3 | 3 | 4 | 2 | 0.80 | 67% |
| 100 | short | 327 | 327 | 17 | 5 | 0.33 | 98% |
| 100 | medium | 329 | 329 | 49 | 10 | 0.22 | 100% |
| 100 | long | 329 | 329 | 80 | 17 | 0.23 | 100% |
| 1000 | short | 331 | 331 | 172 | 26 | 0.17 | 100% |
| 1000 | medium | 326 | 326 | 497.0 | 77.0 | 0.16 | 100% |
| 1000 | long | 330 | 330 | 830.5 | 170.0 | 0.21 | 100% |
| 5000 | short | 331 | 331 | 779 | 94 | 0.14 | 100% |
| 5000 | medium | 333 | 333 | 2,545 | 348 | 0.14 | 100% |
| 5000 | long | 330 | 330 | 4,024.5 | 814.5 | 0.20 | 100% |
