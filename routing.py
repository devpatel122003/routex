"""Compatibility facade for v1 imports (``from routing import graph, Graph, ...``).

The implementation lives in the ``routex`` package; see routex/__init__.py.
"""

from routex.geo import distance
from routex.graph import Graph
from routex.registry import get

Airport = str

graph = get("fixture")  # 5-airport teaching graph, synthetic fares
geographic = get("fixture-range")  # same airports, simulated range-only legs
points = dict(graph.points)
edges = [(a, b, f) for a, b, _, f in graph.edges()]

__all__ = ["Airport", "Graph", "distance", "edges", "geographic", "graph", "points"]
