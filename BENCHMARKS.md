# RouteX measurements

Greedy reached 29 of 100 destinations. Dijkstra and A* each reached 33. All three agreed on distance for paths the greedy search completed.

Run `python bench.py` after setup. Seed 7, 100 identical ordered pairs sampled from five nodes. Python 3.12. Cold cache cleared for each query, then one warm repeat. Mean excess km covers successful paths only. Peak bytes are cumulative tracemalloc high-water values.

One measured pass per configuration on shared Linux x86-64, AMD EPYC 9V74 with a two-CPU quota. Python 3.12.14 where used. Other tests ran concurrently, so latency is illustrative. No Git revision was created. Source bundle SHA-256 (ordered inputs excluding results and generated documentation) is `785553abcae67efcbd84713924f4b048c79f1bb796de5a0e040a5870163035f2`.

[Full machine-readable output](results.jsonl) contains 4 records. The first three records follow.

```json
[
  {
    "build_ms": 0.21428299999115552
  },
  {
    "algorithm": "greedy",
    "valid": 0.29,
    "extra_km": 0.0,
    "expanded": 1.59,
    "cold_ms": 0.04315966999229204,
    "warm_ms": 0.028420949995506817,
    "peak_bytes": 29630
  },
  {
    "algorithm": "dijkstra",
    "valid": 0.33,
    "extra_km": 0.0,
    "expanded": 1.87,
    "cold_ms": 0.07745016000285432,
    "warm_ms": 0.004694649995826694,
    "peak_bytes": 31178
  }
]
```
