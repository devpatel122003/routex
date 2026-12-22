import xml.etree.ElementTree as ET

import pytest

from app import app
from routex.graph import Graph
from routex.registry import get
from routex.viz import Projection, render_svg


@pytest.fixture
def c():
    return app.test_client()


def test_v1_contract(c):
    r = c.post(
        "/v1/route",
        json={"origin": "A", "destination": "D", "objective": "fare", "algorithm": "dijkstra"},
    )
    body = r.get_json()
    assert r.status_code == 200 and body["cost"] == 7 and body["itinerary"] == ["A", "C", "D"]
    for k in ("distance", "stops", "expanded", "elapsed_ms", "version", "rejected"):
        assert k in body
    body = c.post(
        "/v1/route", json={"origin": "A", "destination": "D", "objective": "fare", "closed": ["C"]}
    ).get_json()
    assert body["cost"] == 11
    body = c.post(
        "/v1/route", json={"origin": "A", "destination": "D", "range_only": True, "range": 400}
    ).get_json()
    assert body["itinerary"] == [] and body["simulated"] is True and "explanation" in body


@pytest.mark.parametrize(
    "body,status",
    [
        ({"origin": "X", "destination": "D"}, 404),
        ({"origin": "A", "destination": "D", "closed": ["X"]}, 404),
        ({"origin": "A", "destination": "D", "graph": "nope"}, 404),
        ({"origin": "A", "destination": "D", "closed": "CE"}, 400),
        ({"origin": "A", "destination": "D", "extra": 1}, 400),
        ({"origin": ["A"], "destination": "D"}, 400),
        ({"origin": "A", "destination": "D", "range": "far"}, 400),
        ({"origin": "A", "destination": "D", "range": 10**400}, 400),  # was a 500
        ({"origin": "A", "destination": "D", "max_stops": 1000}, 400),
        ([], 400),
    ],
)
def test_errors(c, body, status):
    assert c.post("/v1/route", json=body).status_code == status


def test_non_json_body(c):
    assert c.post("/v1/route", data="x", content_type="text/plain").status_code == 400


def test_trace_batches(c):
    first = c.post(
        "/v1/trace",
        json={"graph": "synthetic-100", "origin": "S00", "destination": "S99", "limit": 5},
    ).get_json()
    assert len(first["trace"]["events"]) <= 5
    events = list(first["trace"]["events"])
    offset = len(events)
    while not first["trace"]["done"]:
        nxt = c.get(f"/v1/trace/{first['trace_id']}?offset={offset}&limit=7").get_json()
        events += nxt["events"]
        offset += len(nxt["events"])
        if nxt["done"]:
            break
    assert len(events) == first["trace"]["stored"]
    assert sum(e[0] == "expand" for e in events) == first["result"]["expanded"]
    assert c.get("/v1/trace/unknown").status_code == 404


def test_alternatives_and_pareto(c):
    alt = c.post(
        "/v1/alternatives", json={"origin": "A", "destination": "D", "k": 3, "objective": "fare"}
    ).get_json()
    assert [p["cost"] for p in alt["paths"]] == [7, 11] and alt["complete"] is False
    par = c.post("/v1/pareto", json={"origin": "A", "destination": "D"}).get_json()
    assert par["options"][0]["cost"] == 7 and par["complete"]
    assert (
        c.post("/v1/alternatives", json={"origin": "A", "destination": "D", "k": 99}).status_code
        == 400
    )


def test_pages(c):
    page = c.get("/")
    assert page.status_code == 200 and b"dead end" in page.data and b"synthetic" in page.data
    assert b"A \xe2\x86\x92 B \xe2\x86\x92 D" in c.get("/?closed=E").data  # greedy recovers
    assert c.get("/?closed=Z").status_code == 400
    assert c.get("/?graph=nope").status_code == 400
    assert c.get("/?graph=synthetic-100").status_code == 200
    svg = c.get("/svg?closed=E")
    assert svg.mimetype == "image/svg+xml"
    ET.fromstring(svg.data)
    graphs = c.get("/v1/graphs").get_json()
    assert {"fixture", "fixture-range", "synthetic-100"} <= {g["name"] for g in graphs["graphs"]}
    detail = c.get("/v1/graphs/fixture").get_json()
    assert len(detail["airports"]) == 5 and len(detail["legs"]) == 5
    assert c.get("/v1/graphs/fixture-range").get_json()["legs"] == []


def test_imported_dataset_via_env(c, monkeypatch, tmp_path):
    from routex import registry

    (tmp_path / "manifest.json").write_text(
        '{"name":"x","version":"x-1","mode":"observed","source":"s","license":"l",'
        '"collected":"2026-01-01"}'
    )
    (tmp_path / "airports.csv").write_text("id,name,lat,lon\nP,p,0,0\nQ,q,0,1\n")
    (tmp_path / "connections.csv").write_text("origin,destination\nP,Q\n")
    monkeypatch.setenv("ROUTEX_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(registry, "_BUILDERS", dict(registry._BUILDERS))
    monkeypatch.setattr(registry, "_cache", {})
    r = c.post("/v1/route", json={"graph": "imported", "origin": "P", "destination": "Q"})
    assert r.get_json()["itinerary"] == ["P", "Q"] and r.get_json()["mode"] == "observed"


def test_projection_splits_legs_across_the_antimeridian():
    pts = [(10, 170), (10, -170), (-10, 175)]
    proj = Projection(pts)
    segs = proj.segments((10, 170), (10, -170))
    assert len(segs) == 1  # centred on the gap, so this pair is contiguous
    wide = Projection([(0, -170), (0, -10), (0, 100)])  # widest gap is -170..-10
    assert len(wide.segments((0, 100), (0, -170))) == 1  # crosses 180 but not the seam
    (a, b), (c, d) = wide.segments((0, -170), (0, -10))  # spans the gap: split at seam
    assert b[0] > a[0] and c[0] < d[0] and b[1] == c[1]


def test_svg_is_valid_and_labelled():
    g = get("fixture")
    res = g.route("A", "D", "greedy")
    svg = render_svg(g, res, closed=["C"])
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    assert "chosen route" in svg and "rejected leg" in svg and "C (closed)" in svg
    sim = Graph(dict(g.points), (), version="r", mode="range_only")
    ssvg = render_svg(sim, sim.route("A", "D"))
    assert 'stroke-dasharray="6 4"' in ssvg and "simulated" in ssvg
    ET.fromstring(ssvg)


def test_projection_keeps_pacific_seam_for_whole_globe_data():
    from routex.viz import centre_longitude

    # regional data: centred opposite its widest empty gap
    assert abs(centre_longitude([170, 175, -175]) - 177.5) < 1e-9
    # airports every 30 degrees all the way round: no gap of 40 degrees or more
    assert centre_longitude(list(range(-180, 180, 30))) == 0.0
