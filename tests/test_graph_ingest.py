import json
import math

import pytest

from routex.graph import Graph
from routex.ingest import load_dataset, main
from routex.registry import FIXTURE_DIR
from routex.synth import synthetic_graph

P = {"A": (0, 0), "B": (0, 1)}


@pytest.mark.parametrize(
    "pt", [(91, 0), (0, 181), (math.nan, 0), (0, math.inf), (True, 0), ("1", 0)]
)
def test_invalid_coordinates(pt):
    with pytest.raises(ValueError):
        Graph({"X": pt}, [])


@pytest.mark.parametrize("aid", ["", "a b", "x" * 17, 3])
def test_invalid_ids(aid):
    with pytest.raises(ValueError):
        Graph({aid: (0, 0)}, [])


def test_unknown_edge_endpoint():
    with pytest.raises(ValueError):
        Graph(P, [("A", "Z", 1)])


def test_snapshot_is_immutable_and_compact():
    g = Graph(P, [("A", "B", 1), ("A", "B", 1), ("A", "B", 2), ("B", "B", 1)])
    assert g.edge_count == 2 and g.self_loops_dropped == 1  # exact duplicate collapsed
    with pytest.raises(TypeError):
        g.points["A"] = (1, 1)  # type: ignore[index]
    off, tgt, km, fare = g._fwd
    assert off.typecode == "l" and km.typecode == "d" and list(off) == [0, 2, 2]
    assert [x[0] for x in g.in_edges(1)] == [0, 0]


def test_dateline_and_poles_are_valid_coordinates():
    g = Graph({"W": (0, 179.5), "E": (0, -179.5), "N": (90, 0)}, [("W", "E", 1)])
    assert g.route("W", "E", range=112)["itinerary"] == ("W", "E")


def test_content_hash_is_stable_and_versioned():
    a = synthetic_graph(50, seed=1)
    b = synthetic_graph(50, seed=1)
    c = synthetic_graph(50, seed=2)
    assert a.version == b.version != c.version


def test_fixture_dataset_loads_with_clean_report():
    g, report = load_dataset(FIXTURE_DIR)
    assert g.version == "fixture-1" and g.mode == "synthetic_fare"
    assert report["airports"] == 5 and report["legs"] == 5
    for k in (
        "rejected_airports",
        "duplicate_airports",
        "missing_locations",
        "duplicate_legs",
        "rejected_legs",
    ):
        assert report[k] == []
    assert report["license"] and report["source"] and report["collected"]


def _write(tmp_path, manifest, airports, legs):
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    (tmp_path / "airports.csv").write_text("id,name,lat,lon\n" + airports)
    (tmp_path / "connections.csv").write_text("origin,destination,fare,currency\n" + legs)
    return tmp_path


MANIFEST = {
    "name": "t",
    "version": "t-1",
    "mode": "observed",
    "source": "unit test",
    "license": "test only",
    "collected": "2026-12-01",
    "fare_currency": "SYN",
}


def test_bad_rows_are_reported_not_invented(tmp_path):
    folder = _write(
        tmp_path,
        MANIFEST,
        "A,a,0,0\nB,b,0,1\nA,dup,5,5\nBAD,x,95,0\nC,c,abc,0\nD,d,1,1\n",
        "A,B,10,SYN\nA,B,10,SYN\nA,Q,1,SYN\nB,A,-1,SYN\nB,D,3,EUR\nD,D,1,SYN\nB,A,,\n",
    )
    g, rep = load_dataset(folder)
    assert len(rep["duplicate_airports"]) == 1
    assert len(rep["rejected_airports"]) == 2
    assert rep["missing_locations"] == [{"line": 4, "airports": ["Q"]}]
    assert len(rep["duplicate_legs"]) == 1
    reasons = [r["reason"] for r in rep["rejected_legs"]]
    assert len(reasons) == 3 and any("currency" in r for r in reasons)
    assert sorted((a, b) for a, b, *_ in g.edges()) == [("A", "B"), ("B", "A")]
    assert g.route("D", "A")["itinerary"] == ()  # no leg invented from coordinates
    assert g.mode == "observed" and g.route("B", "A", objective="fare")["itinerary"] == ()


def test_manifest_requires_provenance(tmp_path):
    folder = _write(tmp_path, {**MANIFEST, "license": ""}, "A,a,0,0\n", "")
    with pytest.raises(ValueError):
        load_dataset(folder)
    assert main([str(folder)]) == 1


def test_cli_writes_report(tmp_path, capsys):
    out = tmp_path / "r.json"
    assert main([str(FIXTURE_DIR), "--report", str(out)]) == 0
    assert json.loads(out.read_text())["version"] == "fixture-1"
