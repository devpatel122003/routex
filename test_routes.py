import random

import networkx as nx
import pytest
from app import app
from routing import Graph, distance, edges, graph, points


def test_examples():
    r = graph.route
    assert r("A", "D", objective="fare")["cost"] == 7
    assert r("A", "D", objective="fare", closed=["C"])["cost"] == 11
    assert r("A", "D", "greedy")["error"]
    assert r("D", "A")["error"] and r("A", "A")["distance"] == 0
    assert r("A", "B", range=distance(points["A"], points["B"]))["cost"] == 2
    assert distance((0, 179), (0, -179)) < 223
    with pytest.raises(ValueError):
        Graph({"X": (91, 0)}, [])
    assert (
        Graph(points, edges * 2 + [("A", "D", 15)]).route(
            "A", "D", objective="fare", max_stops=0
        )["cost"]
        == 15
    )
    c = app.test_client()
    assert c.get("/").status_code == 200
    assert (
        c.post("/v1/route", json={"origin": "X", "destination": "D"}).status_code == 404
    )
    assert (
        c.post(
            "/v1/route",
            json={
                "origin": "A",
                "destination": "D",
                "algorithm": "bfs",
                "objective": "legs",
            },
        ).json["stops"]
        == 1
    )


def test_oracle():
    rng = random.Random(8)
    for _ in range(30):
        p = {str(i): (rng.random(), rng.random()) for i in range(8)}
        e = [(a, b, None) for a in p for b in p if rng.random() < 0.4]
        g = Graph(p, e)
        o = nx.DiGraph()
        o.add_nodes_from(p)
        o.add_weighted_edges_from((a, b, distance(p[a], p[b])) for a, b, _ in e)
        for a in ["astar", "dijkstra"]:
            r = g.route("0", "7", a)
            if nx.has_path(o, "0", "7"):
                assert nx.path_weight(o, r["itinerary"], "weight") == pytest.approx(
                    nx.shortest_path_length(o, "0", "7", weight="weight")
                )
            else:
                assert r["error"]
