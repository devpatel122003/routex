Run `2026-12-22-full-ebe6730` · profile `full` · revision `ebe67309b7e2` · seed 7 · 2026-12-22T03:20:27+00:00

Hardware: Intel(R) Xeon(R) Processor @ 2.10GHz, 4 usable CPUs, 16473340 kB, Linux-6.18.44-fc-v4990-x86_64-with-glibc2.39. Python 3.13.18, networkx 3.7 (oracle). Command: `python bench.py --profile full --out /tmp/claude-0/s/942099014810/scratchpad/full3`. Warmup: one untimed pass over every query and solver (also the correctness pass). Timed repeats: 5 (solver order rotated each repeat). Range 6,000 km on every query.

Validation: 57/57 checks passed ([validation.json](./validation.json)).

**Graphs**

| graph | version | airports | directed legs | build ms | ALT landmarks ms (KiB) | queries | distinct pairs |
|---|---|---:|---:|---:|---:|---:|---:|
| fixture | `fixture-1` | 5 | 5 | 0.20 | distance 0.0 (0) · fare 0.1 (0) | 20 | 20 |
| 100 | `c21703016135` | 100 | 400 | 5.07 | distance 1.7 (12) · fare 1.7 (12) | 1,000 | 1,000 |
| 1000 | `4bb97101baea` | 1,000 | 3,999 | 62.58 | distance 17.7 (125) · fare 18.0 (125) | 1,000 | 1,000 |
| 5000 | `9ce343278976` | 5,000 | 19,988 | 293.00 | distance 91.7 (625) · fare 87.7 (625) | 1,000 | 1,000 |

**Correctness and search effort** (exact solvers compared with networkx; tolerance rel 1e-09, abs 1e-06)

| graph | solver | feasible / queries | solved among feasible | airports expanded (mean) | legs examined (mean) |
|---|---|---:|---:|---:|---:|
| fixture | greedy/distance | 6 / 20 | 5 (83.3%) | 1.6 | 1 |
| fixture | dijkstra/distance | 6 / 20 | 6 (100.0%) | 1.9 | 1.2 |
| fixture | astar/distance | 6 / 20 | 6 (100.0%) | 1.7 | 1.1 |
| fixture | alt/distance | 6 / 20 | 6 (100.0%) | 1.5 | 1.1 |
| fixture | bidijkstra/distance | 6 / 20 | 6 (100.0%) | 1.6 | 1.4 |
| fixture | dijkstra/fare | 6 / 20 | 6 (100.0%) | 1.9 | 1.1 |
| fixture | astar/fare | 6 / 20 | 6 (100.0%) | 1.9 | 1.1 |
| fixture | alt/fare | 6 / 20 | 6 (100.0%) | 1.5 | 1.1 |
| fixture | bidijkstra/fare | 6 / 20 | 6 (100.0%) | 1.8 | 1.4 |
| fixture | bfs/legs | 6 / 20 | 6 (100.0%) | 1.9 | 1.2 |
| 100 | greedy/distance | 985 / 1,000 | 958 (97.3%) | 7.8 | 27.4 |
| 100 | dijkstra/distance | 985 / 1,000 | 985 (100.0%) | 51.0 | 200.1 |
| 100 | astar/distance | 985 / 1,000 | 985 (100.0%) | 15.0 | 56.1 |
| 100 | alt/distance | 985 / 1,000 | 985 (100.0%) | 8.8 | 31.3 |
| 100 | bidijkstra/distance | 985 / 1,000 | 985 (100.0%) | 28.8 | 114.5 |
| 100 | dijkstra/fare | 985 / 1,000 | 985 (100.0%) | 51.0 | 200.3 |
| 100 | astar/fare | 985 / 1,000 | 985 (100.0%) | 24.0 | 92.2 |
| 100 | alt/fare | 985 / 1,000 | 985 (100.0%) | 9.6 | 34.3 |
| 100 | bidijkstra/fare | 985 / 1,000 | 985 (100.0%) | 28.3 | 112.4 |
| 100 | bfs/legs | 985 / 1,000 | 985 (100.0%) | 51.1 | 200.5 |
| 1000 | greedy/distance | 987 / 1,000 | 875 (88.7%) | 19.8 | 75.6 |
| 1000 | dijkstra/distance | 987 / 1,000 | 987 (100.0%) | 505.2 | 2,016.5 |
| 1000 | astar/distance | 987 / 1,000 | 987 (100.0%) | 119.6 | 474.4 |
| 1000 | alt/distance | 987 / 1,000 | 987 (100.0%) | 61.1 | 240.5 |
| 1000 | bidijkstra/distance | 987 / 1,000 | 987 (100.0%) | 294.3 | 1,175.1 |
| 1000 | dijkstra/fare | 987 / 1,000 | 987 (100.0%) | 504.8 | 2,015.0 |
| 1000 | astar/fare | 987 / 1,000 | 987 (100.0%) | 224.1 | 892.3 |
| 1000 | alt/fare | 987 / 1,000 | 987 (100.0%) | 66.8 | 263.3 |
| 1000 | bidijkstra/fare | 987 / 1,000 | 987 (100.0%) | 287.1 | 1,146.4 |
| 1000 | bfs/legs | 987 / 1,000 | 987 (100.0%) | 506.4 | 2,021.4 |
| 5000 | greedy/distance | 994 / 1,000 | 906 (91.1%) | 37.4 | 146.0 |
| 5000 | dijkstra/distance | 994 / 1,000 | 994 (100.0%) | 2,480.0 | 9,910.7 |
| 5000 | astar/distance | 994 / 1,000 | 994 (100.0%) | 491.6 | 1,961.7 |
| 5000 | alt/distance | 994 / 1,000 | 994 (100.0%) | 239.1 | 952.0 |
| 5000 | bidijkstra/distance | 994 / 1,000 | 994 (100.0%) | 1,495.7 | 5,974.3 |
| 5000 | dijkstra/fare | 994 / 1,000 | 994 (100.0%) | 2,479.9 | 9,910.4 |
| 5000 | astar/fare | 994 / 1,000 | 994 (100.0%) | 1,032.2 | 4,122.8 |
| 5000 | alt/fare | 994 / 1,000 | 994 (100.0%) | 269.2 | 1,072.4 |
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
| fixture | greedy/distance | 100 | 5.8 | 12.8 | — | 5.5–6.8 | 2.7 | 100.0% | 4.4 |
| fixture | dijkstra/distance | 100 | 6.5 | 13.3 | — | 6.3–6.9 | 2.7 | 100.0% | 4.7 |
| fixture | astar/distance | 100 | 7.8 | 15.5 | — | 7.7–8.2 | 2.9 | 100.0% | 4.8 |
| fixture | alt/distance | 100 | 9.5 | 19.4 | — | 9.0–10.0 | 3.0 | 100.0% | 5.4 |
| fixture | bidijkstra/distance | 100 | 7.5 | 13.1 | — | 7.1–8.1 | 2.8 | 100.0% | 5.0 |
| fixture | dijkstra/fare | 100 | 6.6 | 13.0 | — | 6.4–7.1 | 2.8 | 100.0% | 4.7 |
| fixture | astar/fare | 100 | 7.7 | 16.7 | — | 7.6–8.6 | 2.9 | 100.0% | 5.0 |
| fixture | alt/fare | 100 | 10.1 | 19.6 | — | 9.7–10.5 | 3.1 | 100.0% | 5.4 |
| fixture | bidijkstra/fare | 100 | 7.5 | 14.2 | — | 7.1–8.0 | 2.8 | 100.0% | 5.0 |
| fixture | bfs/legs | 100 | 6.7 | 12.5 | — | 6.6–7.0 | 2.8 | 100.0% | 5.4 |
| 100 | greedy/distance | 5,000 | 29.3 | 67.9 | 94.9 | 26.6–30.3 | 4.6 | 100.0% | 23.2 |
| 100 | dijkstra/distance | 5,000 | 122.2 | 212.1 | 232.7 | 112.1–126.0 | 6.1 | 100.0% | 55.1 |
| 100 | astar/distance | 5,000 | 57.3 | 174.9 | 325.1 | 52.1–59.0 | 5.8 | 100.0% | 55.6 |
| 100 | alt/distance | 5,000 | 58.6 | 129.7 | 403.7 | 51.0–60.7 | 6.1 | 100.0% | 56.1 |
| 100 | bidijkstra/distance | 5,000 | 67.4 | 142.8 | 166.7 | 60.2–69.8 | 6.0 | 100.0% | 40.0 |
| 100 | dijkstra/fare | 5,000 | 124.2 | 219.6 | 242.7 | 107.3–130.4 | 6.1 | 100.0% | 54.7 |
| 100 | astar/fare | 5,000 | 88.0 | 258.5 | 337.0 | 83.1–89.7 | 6.2 | 100.0% | 55.4 |
| 100 | alt/fare | 5,000 | 65.6 | 153.4 | 426.9 | 64.9–67.1 | 6.3 | 100.0% | 56.5 |
| 100 | bidijkstra/fare | 5,000 | 70.1 | 147.5 | 175.3 | 69.8–70.6 | 6.1 | 100.0% | 40.1 |
| 100 | bfs/legs | 5,000 | 109.6 | 185.6 | 204.6 | 108.4–111.6 | 6.1 | 100.0% | 55.6 |
| 1000 | greedy/distance | 5,000 | 88.0 | 157.3 | 208.3 | 83.2–91.0 | 14.6 | 100.0% | 21.6 |
| 1000 | dijkstra/distance | 5,000 | 1,247.3 | 2,375.8 | 2,512.1 | 1,161.6–1,286.5 | 18.9 | 100.0% | 314.4 |
| 1000 | astar/distance | 5,000 | 356.3 | 1,466.6 | 3,640.3 | 330.4–371.1 | 17.4 | 100.0% | 357.7 |
| 1000 | alt/distance | 5,000 | 238.7 | 1,028.8 | 4,209.4 | 222.4–258.0 | 16.4 | 100.0% | 359.1 |
| 1000 | bidijkstra/distance | 5,000 | 608.5 | 1,594.2 | 1,880.6 | 561.6–652.1 | 17.9 | 100.0% | 249.0 |
| 1000 | dijkstra/fare | 5,000 | 1,272.5 | 2,393.8 | 2,595.5 | 1,198.6–1,328.2 | 18.6 | 100.0% | 314.5 |
| 1000 | astar/fare | 5,000 | 625.1 | 2,533.4 | 3,473.6 | 607.7–654.9 | 17.3 | 100.0% | 337.1 |
| 1000 | alt/fare | 5,000 | 246.0 | 1,136.3 | 4,162.5 | 210.3–268.1 | 16.0 | 100.0% | 360.2 |
| 1000 | bidijkstra/fare | 5,000 | 587.8 | 1,536.4 | 1,803.8 | 495.7–656.0 | 17.6 | 100.0% | 243.9 |
| 1000 | bfs/legs | 5,000 | 1,063.1 | 1,990.9 | 2,106.9 | 987.1–1,110.9 | 18.7 | 100.0% | 312.8 |
| 5000 | greedy/distance | 5,000 | 209.1 | 328.5 | 398.2 | 203.6–213.4 | 59.1 | 100.0% | 20.9 |
| 5000 | dijkstra/distance | 5,000 | 6,852.7 | 12,630.1 | 14,112.5 | 6,159.7–7,208.0 | 73.7 | 100.0% | 1,999.0 |
| 5000 | astar/distance | 5,000 | 1,482.0 | 5,692.4 | 11,359.4 | 1,357.3–1,620.8 | 63.0 | 100.0% | 2,335.5 |
| 5000 | alt/distance | 5,000 | 935.4 | 4,126.6 | 9,163.5 | 832.5–1,068.6 | 58.2 | 100.0% | 2,339.8 |
| 5000 | bidijkstra/distance | 5,000 | 3,257.7 | 8,361.9 | 10,483.7 | 3,114.9–3,534.9 | 67.8 | 100.0% | 1,195.7 |
| 5000 | dijkstra/fare | 5,000 | 6,866.6 | 12,862.9 | 14,318.6 | 6,172.7–7,554.8 | 73.6 | 100.0% | 1,988.7 |
| 5000 | astar/fare | 5,000 | 3,174.5 | 12,049.1 | 18,820.5 | 3,043.0–3,379.3 | 68.7 | 100.0% | 2,027.1 |
| 5000 | alt/fare | 5,000 | 1,112.4 | 5,554.4 | 11,357.9 | 1,045.9–1,157.8 | 62.8 | 100.0% | 2,336.0 |
| 5000 | bidijkstra/fare | 5,000 | 3,331.8 | 8,582.8 | 10,869.2 | 3,255.9–3,445.4 | 71.2 | 100.0% | 1,170.6 |
| 5000 | bfs/legs | 5,000 | 5,828.8 | 10,906.2 | 11,979.0 | 5,605.4–6,095.1 | 76.5 | 100.0% | 1,976.7 |

**Trace on vs off** (cold calls; trace records every expansion, relaxation and rejection)

| graph | solver | p50 trace off µs | p50 trace on µs | ratio |
|---|---|---:|---:|---:|
| fixture | dijkstra/distance | 6.3 | 7.2 | 1.16× |
| fixture | astar/distance | 7.7 | 8.7 | 1.13× |
| 100 | dijkstra/distance | 124.0 | 192.1 | 1.55× |
| 100 | astar/distance | 57.9 | 76.3 | 1.32× |
| 1000 | dijkstra/distance | 1,258.1 | 1,892.8 | 1.50× |
| 1000 | astar/distance | 345.4 | 476.1 | 1.38× |
| 5000 | dijkstra/distance | 6,946.1 | 10,756.5 | 1.55× |
| 5000 | astar/distance | 1,423.4 | 2,059.0 | 1.45× |

**When does A\* explore fewer airports?** (distance objective, reachable queries, split into thirds by great-circle distance)

| graph | band | queries | identical distance | Dijkstra median expanded | A* median expanded | median ratio | A* expanded fewer | ALT median expanded | ALT median ratio |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fixture | short | 1 | 1 | 2 | 2 | 1.00 | 0% | 2 | 1.00 |
| fixture | medium | 2 | 2 | 2.5 | 2.0 | 0.83 | 50% | 2.0 | 0.83 |
| fixture | long | 3 | 3 | 4 | 2 | 0.80 | 67% | 2 | 0.80 |
| 100 | short | 327 | 327 | 17 | 5 | 0.33 | 98% | 4 | 0.25 |
| 100 | medium | 329 | 329 | 49 | 10 | 0.22 | 100% | 6 | 0.13 |
| 100 | long | 329 | 329 | 80 | 17 | 0.23 | 100% | 9 | 0.12 |
| 1000 | short | 331 | 331 | 172 | 26 | 0.17 | 100% | 12 | 0.09 |
| 1000 | medium | 326 | 326 | 497.0 | 77.0 | 0.16 | 100% | 33.5 | 0.07 |
| 1000 | long | 330 | 330 | 830.5 | 170.0 | 0.21 | 100% | 74.5 | 0.09 |
| 5000 | short | 331 | 331 | 779 | 94 | 0.14 | 100% | 38 | 0.06 |
| 5000 | medium | 333 | 333 | 2,545 | 348 | 0.14 | 100% | 138 | 0.06 |
| 5000 | long | 330 | 330 | 4,024.5 | 814.5 | 0.20 | 100% | 364.5 | 0.09 |

**Fare objective: median airports expanded** (reachable pairs; A\* uses the fare-per-km floor, ALT adds landmark bounds; ratios are to Dijkstra)

| graph | queries | Dijkstra | A* | ALT | A*/Dijkstra | ALT/Dijkstra |
|---|---:|---:|---:|---:|---:|---:|
| fixture | 6 | 2.5 | 2.5 | 2.0 | 1.00 | 0.80 |
| 100 | 985 | 51 | 18 | 7 | 0.35 | 0.14 |
| 1000 | 987 | 498 | 156 | 31 | 0.31 | 0.06 |
| 5000 | 994 | 2,557.5 | 805.5 | 140.0 | 0.31 | 0.05 |
