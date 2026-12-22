import math
import random

import pytest

from routex.geo import distance
from routex.graph import Graph

from . import oracle
from .conftest import make, random_case

EXACT = [
    ("dijkstra", "distance"),
    ("astar", "distance"),
    ("alt", "distance"),
    ("bidijkstra", "distance"),
    ("dijkstra", "fare"),
    ("astar", "fare"),
    ("alt", "fare"),
    ("bidijkstra", "fare"),
    ("bfs", "legs"),
]


def check_path(g, points, edges, res, closed, r, max_stops, objective):
    """The returned itinerary uses real allowed legs and its totals add up."""
    it = res["itinerary"]
    assert len(set(it)) == len(it), "itinerary must be loopless"
    table = oracle.legs_table(points, edges, r)
    for u, v in zip(it, it[1:]):
        assert (u, v) in table and u not in closed and v not in closed
    if max_stops is not None:
        assert len(it) - 2 <= max_stops
    km = sum(distance(points[u], points[v]) for u, v in zip(it, it[1:]))
    assert res["distance"] == pytest.approx(km, rel=1e-12, abs=1e-9)
    return oracle.path_cost(table, list(it), objective)


@pytest.mark.parametrize("seed", range(40))
def test_exact_solvers_match_exhaustive_oracle(seed):
    points, edges = random_case(seed)
    g = make(points, edges)
    rng = random.Random(1000 + seed)
    ids = sorted(points)
    for _ in range(12):
        s, t = rng.choice(ids), rng.choice(ids)
        closed = tuple(x for x in rng.sample(ids, rng.randint(0, 2)) if x not in (s, t))
        r = rng.choice([math.inf, 1200.0, 800.0])
        cap = rng.choice([None, None, 0, 1, 2])
        for alg, obj in EXACT:
            want = oracle.best(points, edges, s, t, obj, closed, r, cap)
            res = g.route(
                s, t, alg, obj, closed=closed, range=r if r != math.inf else 1e9, max_stops=cap
            )
            if want is None:
                assert res["itinerary"] == () and res["error"] == "no feasible route", (alg, obj)
                continue
            got = check_path(g, points, edges, res, closed, r, cap, obj)
            assert got == pytest.approx(want, rel=1e-12, abs=1e-9), (alg, obj, s, t, cap)
            if obj == "fare":
                assert res["cost"] == pytest.approx(want)


@pytest.mark.parametrize("seed", range(25))
def test_greedy_only_returns_feasible_paths(seed):
    points, edges = random_case(seed, p=0.3)
    g = make(points, edges)
    for s in points:
        for t in points:
            res = g.route(s, t, "greedy")
            opt = oracle.best(points, edges, s, t, "distance")
            if res["itinerary"]:
                assert opt is not None
                got = check_path(g, points, edges, res, (), math.inf, None, "distance")
                assert got >= opt - 1e-9
            else:
                assert res["error"] == "dead end"


@pytest.mark.parametrize("seed", range(20))
def test_yen_matches_k_smallest_simple_paths(seed):
    points, edges = random_case(seed, p=0.4)
    g = make(points, edges)
    rng = random.Random(seed)
    ids = sorted(points)
    for _ in range(6):
        s, t = rng.sample(ids, 2)
        cap = rng.choice([None, 1, 2])
        for obj in ("distance", "fare", "legs"):
            k = rng.randint(1, 6)
            want = oracle.all_costs(points, edges, s, t, obj, max_stops=cap)[:k]
            res = g.alternatives(s, t, k=k, objective=obj, max_stops=cap)
            got = [p["objective_cost"] for p in res["paths"]]
            assert got == pytest.approx(want, abs=1e-9), (s, t, obj, k, cap)
            its = [p["itinerary"] for p in res["paths"]]
            assert len(set(its)) == len(its), "alternatives are deduplicated"
            assert all(len(set(p)) == len(p) for p in its), "alternatives are loopless"
            assert res["complete"] == (len(got) == k)


@pytest.mark.parametrize("seed", range(20))
def test_pareto_matches_oracle_front(seed):
    points, edges = random_case(seed, p=0.4)
    g = make(points, edges)
    for s in sorted(points)[:3]:
        for t in sorted(points):
            if s == t:
                continue
            for cap in (None, 1):
                res = g.pareto(s, t, max_stops=cap)
                got = sorted((o["cost"], o["legs"]) for o in res["options"])
                assert res["complete"]
                assert got == oracle.pareto_front(points, edges, s, t, max_stops=cap)


def test_pareto_truncation_is_labelled():
    points, edges = random_case(3, n=8, p=0.8)
    res = make(points, edges).pareto("A", "H", max_labels=3)
    assert res["complete"] is False and "label cap" in res["note"]


# ---- named edge cases ------------------------------------------------------
P = {"A": (0, 0), "B": (0, 1), "C": (0, 2), "D": (1, 1), "X": (5, 5)}


def test_disconnected_node():
    g = make(P, [("A", "B", 1)])
    for alg, obj in EXACT + [("greedy", "distance")]:
        assert g.route("A", "X", alg, obj)["itinerary"] == ()


def test_same_origin_and_destination():
    g = make(P, [("A", "B", 1)])
    for alg, obj in EXACT + [("greedy", "distance")]:
        r = g.route("A", "A", alg, obj)
        assert r["itinerary"] == ("A",) and r["distance"] == 0 and r["stops"] == 0


def test_closed_origin_or_destination_is_infeasible():
    g = make(P, [("A", "B", 1)])
    for alg, obj in EXACT:
        assert g.route("A", "B", alg, obj, closed=["A"])["itinerary"] == ()
        assert g.route("A", "B", alg, obj, closed=["B"])["itinerary"] == ()


def test_asymmetric_legs():
    g = make(P, [("A", "B", 1)])
    assert g.route("A", "B")["itinerary"] == ("A", "B")
    assert g.route("B", "A")["error"] == "no feasible route"
    assert g.route("B", "A", "bidijkstra")["error"] == "no feasible route"


def test_exact_range_boundary_is_inclusive():
    g = make(P, [("A", "B", 1)])
    km = distance(P["A"], P["B"])
    assert g.route("A", "B", range=km)["itinerary"] == ("A", "B")
    r = g.route("A", "B", range=math.nextafter(km, 0))
    assert r["itinerary"] == () and r["rejected_reasons"] == {"range": 1}


def test_equal_costs_tie_break_is_deterministic():
    pts = {"A": (0, 0), "B": (1, 1), "C": (-1, 1), "D": (0, 2)}
    edges = [("A", "B", 1), ("B", "D", 1), ("A", "C", 1), ("C", "D", 1)]
    first = {make(pts, edges).route("A", "D", "dijkstra", "fare")["itinerary"] for _ in range(5)}
    shuffled = {
        make(pts, list(reversed(edges))).route("A", "D", "dijkstra", "fare")["itinerary"]
        for _ in range(5)
    }
    assert first == shuffled == {("A", "B", "D")}  # lowest id wins among equal costs


def test_longer_cheap_path_and_stop_cap():
    pts = {"A": (0, 0), "B": (0, 1), "C": (0, 2), "D": (0, 3)}
    edges = [("A", "D", 10), ("A", "B", 1), ("B", "C", 1), ("C", "D", 1)]
    g = make(pts, edges)
    assert g.route("A", "D", objective="fare")["itinerary"] == ("A", "B", "C", "D")
    assert g.route("A", "D", objective="fare", max_stops=1)["itinerary"] == ("A", "D")
    assert g.route("A", "D", "astar", "fare", max_stops=1)["cost"] == 10
    assert g.route("A", "D", "bfs", "legs")["itinerary"] == ("A", "D")


@pytest.mark.parametrize("fare", [-1, math.nan, math.inf, "3", True])
def test_invalid_fares_rejected(fare):
    with pytest.raises(ValueError):
        Graph(P, [("A", "B", fare)])


def test_zero_cost_cycles_terminate_and_stay_loopless():
    pts = {"A": (0, 0), "B": (0, 1), "C": (1, 1), "D": (0, 2)}
    edges = [
        ("A", "B", 0),
        ("B", "C", 0),
        ("C", "B", 0),
        ("C", "A", 0),
        ("B", "D", 0),
        ("C", "D", 0),
    ]
    g = make(pts, edges)
    for alg in ("dijkstra", "astar", "alt", "bidijkstra"):
        assert g.route("A", "D", alg, "fare", max_stops=0)["itinerary"] == ()  # no direct leg
        for cap in (None, 1, 3):
            r = g.route("A", "D", alg, "fare", max_stops=cap)
            assert r["cost"] == 0 and len(set(r["itinerary"])) == len(r["itinerary"])
    assert g.pareto("A", "D")["options"][0]["legs"] == 2


def test_fare_heuristic_is_a_proven_floor():
    points, edges = random_case(11, p=0.5, zero_fare=0)
    g = make(points, edges)
    rho = g.fare_per_km_floor
    assert rho > 0
    for _a, _b, km, f in g.edges():
        if f is not None:
            assert f >= rho * km
    # zero fare anywhere disables the heuristic
    assert make(P, [("A", "B", 0), ("B", "C", 3)]).fare_per_km_floor == 0


def test_astar_expands_no_more_than_dijkstra_on_distance():
    from routex.synth import synthetic_graph

    g = synthetic_graph(300, seed=3)
    rng = random.Random(5)
    for _ in range(40):
        s, t = rng.sample(g.ids, 2)
        d, a = g.route(s, t, "dijkstra"), g.route(s, t, "astar")
        assert bool(d["itinerary"]) == bool(a["itinerary"])
        if d["itinerary"]:
            assert a["distance"] == pytest.approx(d["distance"], rel=1e-12)
            assert a["expanded"] <= d["expanded"]


def test_bidirectional_falls_back_with_stop_cap():
    g = make(P, [("A", "B", 1), ("B", "C", 1)])
    r = g.route("A", "C", "bidijkstra", max_stops=0)
    assert r["solver"] == "dijkstra" and "fallback_reason" in r and r["itinerary"] == ()
    assert g.route("A", "C", "bidijkstra")["solver"] == "bidijkstra"


@pytest.mark.parametrize(
    "bad",
    [
        dict(algorithm="nope"),
        dict(objective="time"),
        dict(algorithm="bfs"),
        dict(algorithm="greedy", objective="fare"),
        dict(algorithm="dijkstra", objective="legs"),
        dict(range=-1),
        dict(range=math.nan),
        dict(range=True),
        dict(max_stops=-1),
        dict(max_stops=33),
        dict(range=10**400),
        dict(max_stops=1.5),
        dict(closed="AB"),
        dict(closed=[1]),
    ],
)
def test_invalid_constraints(bad):
    g = make(P, [("A", "B", 1)])
    with pytest.raises(ValueError):
        g.route("A", "B", **bad)


def test_unknown_airports_are_key_errors():
    g = make(P, [("A", "B", 1)])
    for kw in (dict(origin="Q", destination="A"), dict(origin="A", destination="B", closed=["Q"])):
        with pytest.raises(KeyError):
            g.route(**kw)


def test_range_only_mode_uses_spatial_lookup_not_stored_pairs():
    g = Graph(P, (), version="r", mode="range_only")
    assert g.edge_count == 0
    km = distance(P["A"], P["B"])
    r = g.route("A", "C", range=km)
    assert r["itinerary"] == ("A", "B", "C") and r["simulated"] is True and r["cost"] is None
    assert g.route("A", "C", objective="fare")["itinerary"] == ()
    with pytest.raises(ValueError):
        Graph(P, [("A", "B", None)], mode="range_only")


def test_landmark_bounds_never_overestimate():
    from routex.landmarks import Landmarks

    for seed in range(15):
        points, edges = random_case(seed, p=0.35)
        g = make(points, edges)
        for obj in ("distance", "fare"):
            lm = Landmarks(g, obj, k=3)
            for t in points:
                h = lm.bound(g.index[t])
                for v in points:
                    want = oracle.best(points, edges, v, t, obj)
                    got = h(g.index[v])
                    if want is None:
                        continue  # any bound is admissible when v cannot reach t
                    assert got <= want + 1e-9, (seed, obj, v, t)


def test_alt_expands_no_more_than_astar_and_prunes_dead_ends():
    from routex.synth import synthetic_graph

    g = synthetic_graph(300, seed=3)
    rng = random.Random(9)
    totals = {"astar": 0, "alt": 0}
    for _ in range(40):
        s, t = rng.sample(g.ids, 2)
        for obj in ("distance", "fare"):
            a, b = g.route(s, t, "astar", obj), g.route(s, t, "alt", obj)
            assert bool(a["itinerary"]) == bool(b["itinerary"])
            key = "distance" if obj == "distance" else "cost"
            if a["itinerary"]:
                assert b[key] == pytest.approx(a[key], rel=1e-12)
            totals["astar"] += a["expanded"]
            totals["alt"] += b["expanded"]
    assert totals["alt"] < totals["astar"]
    # A leads only into the E-F loop, which never reaches the C-D pair. D can
    # reach landmark C and E cannot, so ALT proves E hopeless and never opens it.
    pts = {"A": (0, 0), "E": (1, 0), "F": (2, 0), "C": (0, 5), "D": (0, 6)}
    legs = [("A", "E", 1), ("E", "F", 1), ("F", "E", 1), ("C", "D", 1), ("D", "C", 1)]
    g2 = make(pts, legs)
    assert g2.route("A", "D", "dijkstra")["expanded"] == 3
    r = g2.route("A", "D", "alt")
    assert r["itinerary"] == () and r["expanded"] == 1


def test_alt_is_refused_on_range_only_graphs():
    from routex.registry import get

    with pytest.raises(ValueError, match="stored legs"):
        get("fixture-range").route("A", "D", "alt")
