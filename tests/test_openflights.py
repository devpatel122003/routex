"""OpenFlights conversion and the real-data benchmark path, on tiny inline files.

No network access and no third-party data: the rows below are made up in the
OpenFlights column layout.
"""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from routex.ingest import load_dataset

ROOT = Path(__file__).resolve().parent.parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


fetch = _load("fetch_openflights", ROOT / "scripts" / "fetch_openflights.py")
bench = _load("bench_module", ROOT / "bench.py")

AIRPORTS = b"""1,"Alpha Intl","Alpha","Testland","AAA","TAAA",10.0,20.0,5,0,"U","X/Y","airport","OA"
2,"Beta Field","Beta","Testland",\\N,"TBBB",11.0,21.0,5,0,"U","X/Y","airport","OA"
3,"Gamma Strip","Gamma","Testland",\\N,\\N,12.0,22.0,5,0,"U","X/Y","airport","OA"
4,"Unused","Delta","Testland","DDD","TDDD",13.0,23.0,5,0,"U","X/Y","airport","OA"
5,"Bad coords","Eps","Testland","EEE","TEEE",north,23.0,5,0,"U","X/Y","airport","OA"
"""
ROUTES = b"""XX,1,AAA,1,TBBB,2,,0,320
YY,2,AAA,1,TBBB,2,Y,0,320
XX,1,TBBB,2,OF3,3,,0,320
XX,1,AAA,1,OF3,3,,1,320
XX,1,AAA,1,ZZZ,99,,0,320
XX,1,AAA,1,AAA,1,,0,320
"""


def test_convert_keeps_direct_known_routes_once():
    airports, pairs, stats = fetch.convert(AIRPORTS, ROUTES)
    ids = [a[0] for a in airports]
    # IATA, else ICAO, else OF<id>; airports no route touches are dropped
    assert ids == ["AAA", "OF3", "TBBB"]
    # the codeshare duplicate collapses; the one-stop route is not a leg
    assert pairs == [("AAA", "TBBB"), ("TBBB", "OF3")]
    assert stats == {
        "routes_read": 6,
        "not_direct": 1,
        "unknown_airport": 1,
        "self_loop": 1,
        "directed_pairs": 2,
        "airports": 3,
    }


def test_fetch_writes_a_dataset_the_importer_accepts(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "airports.dat").write_bytes(AIRPORTS)
    (src / "routes.dat").write_bytes(ROUTES)
    out = tmp_path / "out"
    # different bytes from the benchmarked snapshot: refused unless allowed
    assert fetch.main(["--from-dir", str(src), "--out", str(out)]) == 1
    assert not out.exists()
    assert fetch.main(["--from-dir", str(src), "--out", str(out), "--allow-changed"]) == 0
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["mode"] == "observed"
    assert "ODbL" in manifest["license"] and "June 2014" in manifest["source"]
    g, report = load_dataset(out)
    assert report["rejected_legs"] == [] and report["missing_locations"] == []
    assert g.edge_count == 2 and g.fare_currency is None
    r = g.route("AAA", "OF3", "dijkstra", "distance", range=20016)
    assert r["itinerary"] == ("AAA", "TBBB", "OF3")
    assert not g.route("AAA", "OF3", "dijkstra", "fare", range=20016)["itinerary"]


def test_benchmark_skips_fare_solvers_without_fares(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "airports.dat").write_bytes(AIRPORTS)
    (src / "routes.dat").write_bytes(ROUTES)
    fetch.main(["--from-dir", str(src), "--out", str(tmp_path / "of"), "--allow-changed"])
    g, _ = load_dataset(tmp_path / "of")
    solvers = bench.solvers_for(g)
    assert ("dijkstra", "fare") not in solvers and ("astar", "distance") in solvers
    fixture, _ = bench.build("fixture")
    assert bench.solvers_for(fixture) == bench.SOLVERS


def test_oracle_respects_the_range_argument():
    g, _ = bench.build("fixture")
    queries = [(a, b) for a in g.ids for b in g.ids if a != b]
    wide = bench.oracle(g, queries, 20016.0)
    none = bench.oracle(g, queries, 0.0)
    assert any(row["distance"] is not None for row in wide)
    assert all(row["distance"] is None for row in none)


def test_registry_lists_openflights_only_when_converted(tmp_path, monkeypatch):
    from routex import registry

    builders, labels = dict(registry._BUILDERS), dict(registry._LABELS)
    builders.pop("openflights", None)  # a local data/openflights/ may already be registered
    labels.pop("openflights", None)
    monkeypatch.setattr(registry, "_BUILDERS", builders)
    monkeypatch.setattr(registry, "_LABELS", labels)
    monkeypatch.setattr(registry, "OPENFLIGHTS_DIR", tmp_path / "missing")
    assert "openflights" not in registry.names()
    src = tmp_path / "src"
    src.mkdir()
    (src / "airports.dat").write_bytes(AIRPORTS)
    (src / "routes.dat").write_bytes(ROUTES)
    fetch.main(["--from-dir", str(src), "--out", str(tmp_path / "of"), "--allow-changed"])
    monkeypatch.setattr(registry, "OPENFLIGHTS_DIR", tmp_path / "of")
    monkeypatch.setattr(registry, "_cache", {})
    assert "openflights" in registry.names()
    assert "June 2014" in registry.label("openflights")
    assert registry.get("openflights").edge_count == 2


@pytest.mark.parametrize("bad", [b"", b"1,only,three\n"])
def test_convert_ignores_short_rows(bad):
    airports, pairs, _ = fetch.convert(bad, bad)
    assert airports == [] and pairs == []
