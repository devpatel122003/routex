Load test `2026-12-22-ebe6730` · revision `ebe67309b7e2` · 2026-12-22T03:47:39+00:00

Intel(R) Xeon(R) Processor @ 2.10GHz, 4 usable CPUs, Python 3.13.18, gunicorn 27.0.1 sync workers. Closed loop: 4 client processes, one keep-alive connection each, 15.0 s per setting after a 3 s warmup. Graph `synthetic-1000`, Dijkstra on distance. Clients run on the same CPUs as the server.

| mix | workers | requests | throughput (req/s) | p50 ms | p95 ms | p99 ms | non-200 |
|---|---:|---:|---:|---:|---:|---:|---:|
| cold | 1 | 7,144 | 476 | 8.36 | 11.29 | 12.69 | 0 |
| cold | 2 | 14,507 | 967 | 4.09 | 5.96 | 6.76 | 0 |
| cold | 4 | 26,758 | 1,783 | 2.23 | 3.49 | 4.20 | 0 |
| hot | 1 | 21,897 | 1,459 | 2.61 | 3.69 | 4.97 | 0 |
| hot | 2 | 47,196 | 3,144 | 1.19 | 1.75 | 2.33 | 0 |
| hot | 4 | 75,124 | 5,005 | 0.73 | 1.24 | 1.68 | 0 |
