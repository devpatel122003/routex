Run `2026-12-22-full-63e82fd` · profile `full` · revision `63e82fd02126` · seed 7 · 2026-12-22T02:17:59+00:00

Hardware: Intel(R) Xeon(R) Processor @ 2.10GHz, 4 usable CPUs, 16473340 kB, Linux-6.18.44-fc-v4990-x86_64-with-glibc2.39. Python 3.13.18, networkx 3.7 (oracle). Command: `python bench.py --profile full --out ../full2`. Warmup: one untimed pass over every query and solver (also the correctness pass). Timed repeats: 5 (solver order rotated each repeat). Range 6,000 km on every query.

Validation: 49/49 checks passed ([validation.json](./validation.json)).

**Graphs**

| graph | version | airports | directed legs | build ms | queries | distinct pairs |
|---|---|---:|---:|---:|---:|---:|
| fixture | `fixture-1` | 5 | 5 | 0.16 | 20 | 20 |
| 100 | `c21703016135` | 100 | 400 | 5.01 | 1,000 | 1,000 |
| 1000 | `4bb97101baea` | 1,000 | 3,999 | 56.46 | 1,000 | 1,000 |
| 5000 | `9ce343278976` | 5,000 | 19,988 | 290.83 | 1,000 | 1,000 |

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
| fixture | greedy/distance | 100 | 6.1 | 13.7 | — | 5.4–6.9 | 2.8 | 100.0% | 4.4 |
| fixture | dijkstra/distance | 100 | 6.8 | 14.2 | — | 6.8–7.4 | 2.9 | 100.0% | 4.7 |
| fixture | astar/distance | 100 | 8.6 | 17.6 | — | 8.2–9.3 | 3.2 | 100.0% | 4.8 |
| fixture | bidijkstra/distance | 100 | 8.1 | 14.4 | — | 7.6–8.9 | 2.9 | 100.0% | 5.0 |
| fixture | dijkstra/fare | 100 | 7.2 | 14.4 | — | 6.5–7.7 | 2.9 | 100.0% | 4.7 |
| fixture | astar/fare | 100 | 8.5 | 18.9 | — | 8.1–9.6 | 2.9 | 100.0% | 4.9 |
| fixture | bidijkstra/fare | 100 | 8.2 | 16.1 | — | 8.0–8.7 | 3.0 | 100.0% | 5.0 |
| fixture | bfs/legs | 100 | 7.2 | 14.9 | — | 7.0–7.5 | 2.9 | 100.0% | 5.4 |
| 100 | greedy/distance | 5,000 | 28.2 | 67.5 | 99.5 | 22.7–29.9 | 4.5 | 100.0% | 23.2 |
| 100 | dijkstra/distance | 5,000 | 112.8 | 203.9 | 236.4 | 95.4–126.6 | 5.8 | 100.0% | 55.1 |
| 100 | astar/distance | 5,000 | 52.0 | 161.4 | 302.0 | 44.5–56.9 | 5.4 | 100.0% | 55.5 |
| 100 | bidijkstra/distance | 5,000 | 63.3 | 137.2 | 167.9 | 53.5–68.3 | 5.6 | 100.0% | 40.0 |
| 100 | dijkstra/fare | 5,000 | 115.0 | 203.4 | 223.7 | 99.0–126.7 | 5.7 | 100.0% | 54.7 |
| 100 | astar/fare | 5,000 | 79.1 | 238.0 | 313.0 | 68.1–87.3 | 5.7 | 100.0% | 55.4 |
| 100 | bidijkstra/fare | 5,000 | 65.9 | 142.8 | 171.2 | 59.7–70.7 | 5.8 | 100.0% | 40.1 |
| 100 | bfs/legs | 5,000 | 106.2 | 185.7 | 214.9 | 102.8–108.5 | 5.9 | 100.0% | 55.6 |
| 1000 | greedy/distance | 5,000 | 84.1 | 159.6 | 214.6 | 69.0–92.5 | 14.2 | 100.0% | 21.8 |
| 1000 | dijkstra/distance | 5,000 | 1,191.3 | 2,305.5 | 2,492.8 | 1,017.6–1,269.2 | 18.5 | 100.0% | 314.4 |
| 1000 | astar/distance | 5,000 | 317.5 | 1,397.0 | 3,049.6 | 280.2–364.0 | 15.8 | 100.0% | 357.7 |
| 1000 | bidijkstra/distance | 5,000 | 579.6 | 1,562.6 | 1,911.9 | 491.8–652.4 | 17.5 | 100.0% | 249.0 |
| 1000 | dijkstra/fare | 5,000 | 1,288.5 | 2,471.5 | 2,786.8 | 1,172.7–1,362.3 | 19.3 | 100.0% | 314.5 |
| 1000 | astar/fare | 5,000 | 654.0 | 2,645.3 | 3,597.7 | 634.0–676.3 | 18.3 | 100.0% | 337.1 |
| 1000 | bidijkstra/fare | 5,000 | 618.8 | 1,579.2 | 1,842.7 | 597.3–653.4 | 18.0 | 100.0% | 243.9 |
| 1000 | bfs/legs | 5,000 | 1,043.4 | 1,972.3 | 2,188.7 | 981.0–1,089.0 | 18.7 | 100.0% | 312.8 |
| 5000 | greedy/distance | 5,000 | 201.4 | 314.9 | 373.5 | 185.0–208.7 | 58.5 | 100.0% | 20.9 |
| 5000 | dijkstra/distance | 5,000 | 6,901.4 | 12,926.0 | 14,100.8 | 6,767.5–7,193.4 | 75.2 | 100.0% | 1,998.8 |
| 5000 | astar/distance | 5,000 | 1,516.1 | 5,872.4 | 12,428.1 | 1,427.6–1,615.8 | 64.2 | 100.0% | 2,335.5 |
| 5000 | bidijkstra/distance | 5,000 | 3,284.9 | 8,504.4 | 10,723.9 | 3,083.2–3,563.2 | 67.5 | 100.0% | 1,195.7 |
| 5000 | dijkstra/fare | 5,000 | 7,131.9 | 13,128.7 | 14,385.1 | 6,846.3–7,397.7 | 75.8 | 100.0% | 1,988.5 |
| 5000 | astar/fare | 5,000 | 3,328.6 | 12,792.4 | 19,394.8 | 3,092.0–3,385.7 | 71.1 | 100.0% | 2,027.0 |
| 5000 | bidijkstra/fare | 5,000 | 3,290.1 | 8,460.0 | 10,788.9 | 3,123.9–3,454.7 | 70.1 | 100.0% | 1,170.6 |
| 5000 | bfs/legs | 5,000 | 5,863.3 | 10,808.7 | 11,897.2 | 5,320.3–6,216.1 | 74.7 | 100.0% | 1,976.5 |

**Trace on vs off** (cold calls; trace records every expansion, relaxation and rejection)

| graph | solver | p50 trace off µs | p50 trace on µs | ratio |
|---|---|---:|---:|---:|
| fixture | dijkstra/distance | 7.0 | 8.1 | 1.16× |
| fixture | astar/distance | 8.6 | 10.0 | 1.17× |
| 100 | dijkstra/distance | 119.9 | 189.8 | 1.58× |
| 100 | astar/distance | 55.4 | 76.2 | 1.38× |
| 1000 | dijkstra/distance | 1,264.6 | 1,922.0 | 1.52× |
| 1000 | astar/distance | 338.9 | 461.5 | 1.36× |
| 5000 | dijkstra/distance | 6,961.9 | 11,040.3 | 1.59× |
| 5000 | astar/distance | 1,524.0 | 2,085.6 | 1.37× |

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
