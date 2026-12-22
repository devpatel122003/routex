"""RouteX web app: interactive map, versioned JSON API and an offline SVG fallback.

python app.py            # http://127.0.0.1:5000
"""

from __future__ import annotations

import os
import uuid

from flask import Flask, Response, jsonify, render_template, request, send_from_directory

from routex import registry
from routex.cache import RouteCache
from routex.search import ALGORITHMS, OBJECTIVES
from routex.trace import Trace
from routex.viz import render_svg

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
app.json.sort_keys = True  # type: ignore[attr-defined]

ROUTE_KEYS = {"origin", "destination", "algorithm", "objective", "closed", "range", "max_stops"}
TRACES = RouteCache(64)  # bounded store of recent traces for batch replay
COMPARE = ("greedy", "dijkstra", "astar")


class BadGraph(Exception):
    pass


def _graph(name):
    try:
        return registry.get(name)
    except LookupError:
        raise BadGraph(name) from None


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    data = dict(data)
    name = data.pop("graph", "fixture")
    if data.pop("range_only", False) is True:  # v1 flag
        name = "fixture-range" if name == "fixture" else name
    if not isinstance(name, str):
        raise ValueError("graph must be a string")
    return _graph(name), data


def _only(data, allowed):
    extra = set(data) - allowed
    if extra:
        raise ValueError(f"unexpected fields: {sorted(extra)}")
    return data


@app.errorhandler(BadGraph)
def _bad_graph(exc):
    return {"error": "unknown graph", "graph": str(exc), "graphs": registry.names()}, 404


@app.errorhandler(KeyError)
def _unknown(exc):
    return {"error": "unknown airport", "detail": str(exc.args[0]) if exc.args else ""}, 404


@app.errorhandler(ValueError)
def _invalid(exc):
    return {"error": "invalid constraints", "detail": str(exc)}, 400


# ------------------------------------------------------------------ JSON API
@app.post("/v1/route")
def route():
    g, data = _body()
    return g.route(**_only(data, ROUTE_KEYS))


@app.post("/v1/trace")
def trace():
    g, data = _body()
    limit = data.pop("limit", 1000)
    if type(limit) is not int:
        raise ValueError("limit must be an integer")
    t = Trace(g.ids)
    result = g.route(**_only(data, ROUTE_KEYS), trace=t)
    tid = uuid.uuid4().hex
    TRACES.put(tid, t)
    return {"result": result, "trace_id": tid, "trace": t.batch(0, limit)}


@app.get("/v1/trace/<tid>")
def trace_batch(tid):
    t = TRACES.get(tid)
    if t is None:
        return {"error": "trace expired or unknown"}, 404
    return t.batch(
        request.args.get("offset", 0, type=int), request.args.get("limit", 1000, type=int)
    )


@app.post("/v1/alternatives")
def alternatives():
    g, data = _body()
    return g.alternatives(
        **_only(data, {"origin", "destination", "k", "objective", "closed", "range", "max_stops"})
    )


@app.post("/v1/pareto")
def pareto():
    g, data = _body()
    return g.pareto(
        **_only(data, {"origin", "destination", "closed", "range", "max_stops", "max_labels"})
    )


@app.get("/v1/graphs")
def graphs():
    return {
        "graphs": [{"name": n, "label": registry.label(n)} for n in registry.names()],
        "algorithms": list(ALGORITHMS),
        "objectives": list(OBJECTIVES),
    }


@app.get("/v1/graphs/<name>")
def graph_detail(name):
    g = _graph(name)
    return jsonify(
        **{**g.describe(), "name": name, "label": registry.label(name)},
        airports=[[a, lat, lon, g.names.get(a, a)] for a, (lat, lon) in zip(g.ids, g.coords)],
        legs=[] if g.simulated else [[a, b, round(km, 3), f] for a, b, km, f in g.edges()],
        cache=g.solve.stats(),
    )


@app.get("/geo/land-110m.json")
def land():
    """Natural Earth 1:110m land outlines (public domain), for map orientation only."""
    return send_from_directory(registry.ROOT / "data" / "geo", "land-110m.json", max_age=86400)


@app.get("/healthz")
def healthz():
    return {"ok": True}


# ------------------------------------------------------------------ pages
def _query_from_args(args):
    name = args.get("graph", "fixture")
    g = _graph(name)
    ids = g.ids
    q = {
        "graph": name,
        "origin": args.get("origin") or ("A" if "A" in g.index else ids[0]),
        "destination": args.get("destination") or ("D" if "D" in g.index else ids[-1]),
        "objective": args.get("objective", "distance"),
        "algorithm": args.get("algorithm", "dijkstra"),
        "compare": args.get("compare", ""),
        "range": args.get("range", 6000, type=float),
        "max_stops": args.get("max_stops", None, type=int),
        "closed": sorted(
            set(args.getlist("closed"))
            | {c.strip() for c in args.get("closed_csv", "").split(",") if c.strip()}
        ),
    }
    return g, q


def _constraints(q):
    return {"closed": q["closed"], "range": q["range"], "max_stops": q["max_stops"]}


@app.get("/")
def home():
    try:
        g, q = _query_from_args(request.args)
        rows = {
            a: g.route(q["origin"], q["destination"], algorithm=a, **_constraints(q))
            for a in COMPARE + (() if g.simulated else ("alt",))
        }
        chosen = g.route(
            q["origin"],
            q["destination"],
            algorithm=q["algorithm"],
            objective=q["objective"],
            **_constraints(q),
        )
        error = None
    except (KeyError, ValueError, BadGraph) as exc:
        g = registry.get("fixture")
        q, rows, chosen = None, {}, {}
        error = f"Could not run that query: {exc}"
    svg = (
        render_svg(g, chosen, closed=q["closed"] if q else (), title="RouteX offline map")
        if q
        else ""
    )
    status = 400 if error else 200
    return render_template(
        "index.html",
        q=q,
        g=g,
        rows=rows,
        chosen=chosen,
        svg=svg,
        error=error,
        graphs=[(n, registry.label(n)) for n in registry.names()],
        algorithms=ALGORITHMS,
        objectives=OBJECTIVES,
    ), status


@app.get("/svg")
def svg():
    g, q = _query_from_args(request.args)
    result = g.route(
        q["origin"],
        q["destination"],
        algorithm=q["algorithm"],
        objective=q["objective"],
        **_constraints(q),
    )
    return Response(render_svg(g, result, closed=q["closed"]), mimetype="image/svg+xml")


if __name__ == "__main__":
    app.run(
        host=os.environ.get("ROUTEX_HOST", "127.0.0.1"),
        port=int(os.environ.get("ROUTEX_PORT", "5000")),
    )
