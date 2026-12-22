# Draft: When does A* explore fewer airports without changing route quality?

*Draft for Dev to edit. Not published. Numbers come from run
`benchmarks/runs/2026-12-22-full-63e82fd`.*

## The setup

A greedy route search picks the next airport that looks closest to the
destination. On RouteX's five-airport teaching graph that rule fails at once. From
A, airport E is nearest D, but E has no onward leg, and greedy never backtracks.
Of the 20 ordered pairs on that graph, 6 are connected, and greedy reaches 5.

Exact search fixes that, but it pays for it in airports explored. A\* is supposed
to pay less by aiming at the destination with a great-circle estimate. The
question is when that actually saves work, and whether it ever changes the
answer.

## Reproduce it

```bash
python bench.py --profile full --out runs/article
python bench_report.py runs/article
```

The run uses seeded random geometric graphs with 100, 1,000 and 5,000 airports,
1,000 distinct queries each, and a 6,000 km range. Every exact answer is checked
against networkx.

## What happened

- **Route quality never changed.** A\* and Dijkstra returned the same distance on
  all 2,966 reachable queries, within a 1e-9 relative tolerance.
- **A\* expanded a median 14–33% of Dijkstra's airports.** The relative saving was
  biggest on the shortest third of queries at 5,000 airports (0.14×). It was
  smallest on the shortest third at 100 airports (0.33×), where there is little
  to prune.
- **The relative saving does not keep growing with distance.** On the longest
  third, the ratio rose slightly again (0.20× at 5,000). The *absolute* saving
  does grow: a median 4,024.5 airports for Dijkstra versus 814.5 for A\*.
- **The tail is worse than the median.** A\*'s cold p99 at 5,000 airports was
  12,428.1 µs against a 1,516.1 µs median. On unreachable pairs both algorithms
  explore the whole reachable component, and A\* also pays a haversine call per
  step.

## Alternative explanations

- These graphs connect each airport to neighbours within a fixed radius, so
  geography lines up well with graph distance. That is the best case for a
  great-circle heuristic. That was tested on the real OpenFlights network
  (3,214 airports, routes as of June 2014): A\* expanded a median 0.07–0.10× of
  Dijkstra's airports there, a larger saving than on the seeded graphs, so the
  worry did not hold on that network. Why it saved more was not separately tested.
- Latency includes Python overhead per call. A compiled implementation would
  shift the time ratios even if the expansion counts stayed the same.
- One VM, five repeats. The per-repeat medians moved by a few percent (see the
  latency table), which is small next to the 4–5× differences discussed here.

## Limits

Synthetic data, single process, up to 5,000 airports. Nothing here is a claim
about real airline networks or larger graphs.

## Next experiment

Generate graphs with hubs (preferential attachment) at the same sizes, and check
whether the A\* ratio holds. Then try bidirectional A\*, which this repo does not
implement yet.
