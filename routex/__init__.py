"""RouteX: constrained route search over small directed airport graphs.

Layers (each importable on its own):

- ``geo``      great-circle distance and coordinate validation
- ``graph``    immutable graph snapshots with compact adjacency arrays
- ``spatial``  grid index for range-only neighbour lookup
- ``search``   BFS, Dijkstra, A*, greedy, bidirectional Dijkstra, Yen, Pareto
- ``trace``    bounded search event recording for replay
- ``ingest``   validated CSV ingestion with a data-quality report
- ``synth``    seeded synthetic graphs for benchmarks
- ``viz``      offline SVG rendering
"""

__version__ = "2.0.0"
