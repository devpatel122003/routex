from routex.cache import RouteCache
from routex.graph import Graph

P = {"A": (0, 0), "B": (2, 3), "C": (-3, 3), "D": (0, 7), "E": (0, 6)}
E = [("A", "B", 2), ("B", "D", 9), ("A", "C", 5), ("C", "D", 2), ("A", "E", 1)]


def test_closure_never_returns_stale_path_and_keeps_other_entries():
    g = Graph(P, E)
    open_ = g.route("A", "D", objective="fare")
    assert open_["itinerary"] == ("A", "C", "D") and not open_["cached"]
    closed = g.route("A", "D", objective="fare", closed=["C"])
    assert closed["itinerary"] == ("A", "B", "D") and not closed["cached"]
    again = g.route("A", "D", objective="fare")
    assert again["cached"] and again["itinerary"] == ("A", "C", "D")  # untouched entry
    assert g.route("A", "D", objective="fare", closed=["C"])["cached"]


def test_every_constraint_and_the_version_are_in_the_key():
    g = Graph(P, E, version="v-test")
    g.route("A", "D")
    g.route("A", "D", range=5000)
    g.route("A", "D", max_stops=1)
    g.route("A", "D", algorithm="astar")
    g.route("A", "D", objective="fare")
    g.route("A", "D", closed=["E"])
    assert len(g.solve) == 6
    for key in g.solve._data:
        assert key[1] == "v-test" and key[2] == "synthetic_fare"


def test_separate_graph_versions_do_not_share_answers():
    a = Graph(P, E, version="one")
    b = Graph(P, E[:-1] + [("A", "E", 1), ("E", "D", 1)], version="two")
    assert a.route("A", "D", objective="fare")["cost"] == 7
    assert b.route("A", "D", objective="fare")["cost"] == 2


def test_cache_is_bounded_lru():
    c = RouteCache(2)
    c.put(1, "a")
    c.put(2, "b")
    assert c.get(1) == "a"
    c.put(3, "c")
    assert 2 not in c and 1 in c and len(c) == 2
    assert c.stats()["hits"] == 1
    c.cache_clear()
    assert len(c) == 0 and c.hits == 0


def test_traced_runs_bypass_cache():
    g = Graph(P, E)
    r = g.route("A", "D", trace=True)
    assert len(g.solve) == 0 and not r["cached"]


def test_cache_survives_concurrent_get_put_and_eviction():
    import threading

    c = RouteCache(4)
    errors = []

    def worker(seed):
        import random

        rng = random.Random(seed)
        try:
            for _ in range(20000):
                k = rng.randrange(16)
                if c.get(k) is None:
                    c.put(k, k)
        except Exception as exc:  # pragma: no cover - only on a regression
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors and len(c) <= 4
    assert c.hits + c.misses == 6 * 20000
