# v1 benchmark (historical)

`results.jsonl` is the original v1 output, kept unchanged. It came from the v1
`bench.py`: seed 7, 100 ordered pairs sampled *with repetition* from the five
fixture airports, one measured pass.

`reproduced-2026-12-22.jsonl` is the same v1 script re-run on commit
`04962d494f03d1e03a528babb94adaacc34ded94` in a temporary copy before any v2
change (Python 3.13.18, Intel Xeon @ 2.10GHz, 4 CPUs). The success counts match
exactly: greedy 29/100, Dijkstra 33/100, A* 33/100. Latency figures differ, as
expected for sub-0.1 ms single-pass timings on a different machine.

Why v2 reports this differently: the 100 samples cover only 20 distinct ordered
pairs, and only 6 of those pairs are connected at all. "29 of 100" mixes repeated
queries with unreachable ones. v2 runs all 20 ordered pairs once and reports
feasibility separately: 6 feasible pairs, greedy reaches 5 of them (it misses
A→D, the teaching dead end). The repeated-sample numbers above cannot say
anything about scale.
