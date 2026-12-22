"""Reproducible RouteX benchmark.

    python bench.py                          # fast smoke profile (CI)
    python bench.py --profile full           # opt-in: 100 / 1,000 / 5,000 airports
    python bench.py --profile openflights    # opt-in: real OpenFlights network (see below)
    python bench.py --out runs/my-run        # choose the run directory
    python bench_report.py runs/<run-id>     # tables + SVG charts from the raw files

Every run writes an isolated directory containing
    meta.json          revision, dirty state, data versions, seed, hardware,
                       dependency versions, exact command, warmup, repeats, units
    queries.jsonl.gz   one row per (graph, query): oracle answer and each
                       solver's answer, expansions and legs examined
    timings.jsonl.gz   one row per (graph, solver, repeat, phase) holding the
                       latency samples in microseconds
    memory.jsonl       peak traced bytes per isolated (graph, solver) process
    validation.json    pass/fail checks computed from the raw rows

Methodology: each graph runs in its own worker process. Queries are fixed
before timing. A warmup pass (also the correctness pass) runs first and is not
timed. Each timed repeat rotates the solver order. "cold" clears the route
cache before the call; "warm" repeats the identical call so it must be a cache
hit. Traced runs never touch the cache and are timed separately. Graph build
time is measured apart from query time. Peak memory comes from separate
processes, one per (graph, solver), so solvers cannot inflate each other.
ALT's landmark preprocessing runs once per graph and objective before the
warmup; its time and size are reported separately and excluded from latency
and query memory.

The openflights profile needs data/openflights/, made by
scripts/fetch_openflights.py (ODbL data, not committed). That graph has no
fares, so fare solvers are skipped, and its range is 20,016 km (more than half
the Earth's circumference), so no observed leg is excluded.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import platform
import random
import resource
import subprocess
import sys
import time
import tracemalloc
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

SOLVERS = [  # (algorithm, objective); fare and legs results stay separate
    ("greedy", "distance"),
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
TRACED = [("dijkstra", "distance"), ("astar", "distance")]
RANGE_KM = 6000.0
OPENFLIGHTS_DIR = ROOT / "data" / "openflights"
TOLERANCE = {"rel": 1e-9, "abs": 1e-6}  # km or SYN; float summation order differs from networkx
PROFILES = {
    "smoke": {"sizes": [100], "queries": 200, "repeats": 2, "memory_queries": 50},
    "full": {"sizes": [100, 1000, 5000], "queries": 1000, "repeats": 5, "memory_queries": 200},
    "openflights": {
        "sizes": [],
        "graphs": ["openflights"],
        "queries": 1000,
        "repeats": 5,
        "memory_queries": 200,
        "range_km": 20016.0,
    },
}


# ------------------------------------------------------------------ graphs and queries
def build(spec):
    from routex.registry import get
    from routex.synth import synthetic_graph

    if spec == "openflights":
        from routex.ingest import load_dataset

        if not (OPENFLIGHTS_DIR / "manifest.json").exists():
            raise SystemExit("data/openflights/ is missing: run scripts/fetch_openflights.py")
        t0 = time.perf_counter_ns()
        g, _ = load_dataset(OPENFLIGHTS_DIR)
        return g, (time.perf_counter_ns() - t0) / 1e6
    t0 = time.perf_counter_ns()
    g = get("fixture") if spec == "fixture" else synthetic_graph(int(spec), seed=7)
    build_ms = (time.perf_counter_ns() - t0) / 1e6
    if spec == "fixture":  # registry caches; rebuild from data for an honest build time
        from routex.ingest import load_dataset
        from routex.registry import FIXTURE_DIR

        t0 = time.perf_counter_ns()
        g, _ = load_dataset(FIXTURE_DIR)
        build_ms = (time.perf_counter_ns() - t0) / 1e6
    return g, build_ms


def make_queries(g, spec, n_queries, seed):
    ids = list(g.ids)
    if spec == "fixture":
        return [(a, b) for a in ids for b in ids if a != b]  # all ordered pairs
    rng = random.Random(seed * 1_000_003 + len(ids))
    limit = min(n_queries, len(ids) * (len(ids) - 1))
    seen, out = set(), []
    while len(out) < limit:
        a, b = rng.sample(ids, 2)
        if (a, b) not in seen:
            seen.add((a, b))
            out.append((a, b))
    return out


def solvers_for(g):
    """All solvers, minus fare objectives on a graph that has no fares."""
    if any(fare is not None for *_, fare in g.edges()):
        return list(SOLVERS)
    return [(a, o) for a, o in SOLVERS if o != "fare"]


def oracle(g, queries, range_km):
    """Independent answers from networkx (min parallel leg, range-filtered)."""
    import networkx as nx

    graphs = {"distance": nx.DiGraph(), "fare": nx.DiGraph(), "legs": nx.DiGraph()}
    for G in graphs.values():
        G.add_nodes_from(g.ids)
    for a, b, km, fare in g.edges():
        if km > range_km:
            continue
        for obj, w in (("distance", km), ("fare", fare), ("legs", 1.0)):
            if w is None:
                continue
            G = graphs[obj]
            if not G.has_edge(a, b) or G[a][b]["weight"] > w:
                G.add_edge(a, b, weight=w)
    out = []
    for s, t in queries:
        row = {}
        for obj, G in graphs.items():
            try:
                row[obj] = nx.dijkstra_path_length(G, s, t, weight="weight")
            except nx.NetworkXNoPath:
                row[obj] = None
        out.append(row)
    return out


# ------------------------------------------------------------------ workers
def _value(res, obj):
    if not res["itinerary"]:
        return None
    return {"distance": res["distance"], "fare": res["cost"], "legs": res["legs"]}[obj]


def timing_worker(spec, n_queries, repeats, seed, out_dir, range_km):
    from routex.geo import distance

    g, build_ms = build(spec)
    solvers = solvers_for(g)
    queries = make_queries(g, spec, n_queries, seed)
    truth = oracle(g, queries, range_km)
    gc = [distance(g.points[s], g.points[t]) for s, t in queries]
    cuts = sorted(gc)
    t1, t2 = cuts[len(cuts) // 3], cuts[2 * len(cuts) // 3]

    # ALT landmark preprocessing: timed on its own, before (and outside) query timing
    landmark_ms, landmark_bytes = {}, {}
    for obj in sorted({o for a, o in solvers if a == "alt"}):
        t0 = time.perf_counter_ns()
        lm = g.landmarks(obj)
        landmark_ms[obj] = (time.perf_counter_ns() - t0) / 1e6
        landmark_bytes[obj] = lm.nbytes()

    # warmup + correctness pass (not timed)
    qrows = []
    for qi, (s, t) in enumerate(queries):
        row = {
            "g": spec,
            "q": qi,
            "s": s,
            "t": t,
            "gc_km": round(gc[qi], 3),
            "band": "short" if gc[qi] < t1 else "medium" if gc[qi] < t2 else "long",
            "oracle": truth[qi],
            "res": {},
        }
        for alg, obj in solvers:
            g.solve.cache_clear()
            r = g.route(s, t, alg, obj, range=range_km)
            row["res"][f"{alg}/{obj}"] = [
                _value(r, obj),
                r["expanded"],
                r["edges_examined"],
                r.get("solver"),
            ]
        qrows.append(row)

    trows = []
    n_s = len(solvers)
    for rep in range(repeats):
        k = rep % n_s
        order = solvers[k:] + solvers[:k]
        if rep % 2:
            order = order[::-1]
        for alg, obj in order:
            cold, warm, hits = [], [], 0
            for s, t in queries:
                g.solve.cache_clear()
                a = time.perf_counter_ns()
                g.route(s, t, alg, obj, range=range_km)
                b = time.perf_counter_ns()
                r2 = g.route(s, t, alg, obj, range=range_km)
                c = time.perf_counter_ns()
                cold.append(round((b - a) / 1000, 2))
                warm.append(round((c - b) / 1000, 2))
                hits += bool(r2["cached"])
            trows.append(
                {"g": spec, "solver": f"{alg}/{obj}", "rep": rep, "phase": "cold", "us": cold}
            )
            trows.append(
                {
                    "g": spec,
                    "solver": f"{alg}/{obj}",
                    "rep": rep,
                    "phase": "warm",
                    "us": warm,
                    "hits": hits,
                }
            )
        traced = TRACED if rep % 2 == 0 else TRACED[::-1]
        for alg, obj in traced:
            for with_trace in (True, False) if rep % 2 == 0 else (False, True):
                us = []
                for s, t in queries:
                    g.solve.cache_clear()
                    a = time.perf_counter_ns()
                    g.route(s, t, alg, obj, range=range_km, trace=True if with_trace else None)
                    us.append(round((time.perf_counter_ns() - a) / 1000, 2))
                trows.append(
                    {
                        "g": spec,
                        "solver": f"{alg}/{obj}",
                        "rep": rep,
                        "phase": "trace_on" if with_trace else "trace_off",
                        "us": us,
                    }
                )
    info = {
        "g": spec,
        "version": g.version,
        "mode": g.mode,
        "airports": len(g.ids),
        "legs": g.edge_count,
        "build_ms": build_ms,
        "queries": len(queries),
        "distinct_pairs": len(set(queries)),
        "band_cuts_km": [round(t1, 1), round(t2, 1)],
        "solvers": [f"{a}/{o}" for a, o in solvers],
        "landmark_ms": landmark_ms,
        "landmark_bytes": landmark_bytes,
        "meta": dict(g.meta),
    }
    with open(out_dir / f"worker-{spec}.json", "w") as fh:
        json.dump({"info": info, "queries": qrows, "timings": trows}, fh)


def memory_worker(spec, alg, obj, n_queries, seed, out_dir, range_km):
    tracemalloc.start()
    g, _ = build(spec)
    build_peak = tracemalloc.get_traced_memory()[1]
    queries = make_queries(g, spec, n_queries, seed)
    g.route(*queries[0], alg, obj, range=range_km)  # first call (and ALT landmarks) outside
    g.solve.cache_clear()
    tracemalloc.reset_peak()
    base = tracemalloc.get_traced_memory()[0]
    for s, t in queries:
        g.solve.cache_clear()
        g.route(s, t, alg, obj, range=range_km)
    peak = tracemalloc.get_traced_memory()[1]
    row = {
        "g": spec,
        "solver": f"{alg}/{obj}",
        "queries": len(queries),
        "build_peak_bytes": build_peak,
        "query_peak_bytes_above_graph": peak - base,
        "ru_maxrss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    with open(out_dir / f"mem-{spec}-{alg}-{obj}.json", "w") as fh:
        json.dump(row, fh)


# ------------------------------------------------------------------ run metadata
def _git(*args):
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def hardware():
    cpu = platform.processor()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    mem = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal"):
                mem = line.split(":", 1)[1].strip()
    except OSError:
        pass
    affinity = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu": cpu,
        "cpu_count": os.cpu_count(),
        "usable_cpus": affinity,
        "mem_total": mem,
    }


def deps():
    from importlib.metadata import PackageNotFoundError, version

    out = {"python": platform.python_version()}
    for name in ("flask", "networkx", "pytest"):
        try:
            out[name] = version(name)
        except PackageNotFoundError:
            out[name] = None
    return out


def _spawn(args, timeout):
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(ROOT / "bench.py"), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if proc.returncode:
        raise RuntimeError(f"worker {args} failed:\n{proc.stderr[-2000:]}")
    return time.perf_counter() - t0


def run(profile, out, seed, sizes, queries, repeats, timeout):
    cfg = dict(PROFILES[profile])
    if sizes:
        cfg["sizes"] = sizes
    if queries:
        cfg["queries"] = queries
    if repeats:
        cfg["repeats"] = repeats
    range_km = cfg.pop("range_km", RANGE_KM)
    graphs = cfg.pop("graphs", None) or ["fixture", *map(str, cfg["sizes"])]
    out.mkdir(parents=True, exist_ok=False)
    dirty = _git("status", "--porcelain", "--untracked-files=no")
    meta = {
        "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "command": " ".join([Path(sys.executable).name, *sys.argv]),
        "profile": profile,
        "seed": seed,
        **cfg,
        "graphs": graphs,
        "range_km": range_km,
        "solvers": [f"{a}/{o}" for a, o in SOLVERS],
        "traced_solvers": [f"{a}/{o}" for a, o in TRACED],
        "warmup": "one untimed pass over every query and solver (also the correctness pass)",
        "units": {
            "latency": "microseconds per route() call, wall clock (perf_counter_ns)",
            "distance": "km",
            "fare": "SYN (synthetic unit)",
            "memory": "bytes",
        },
        "tolerance": TOLERANCE,
        "revision": _git("rev-parse", "HEAD"),
        "dirty": bool(dirty),
        "dirty_files": dirty.splitlines() if dirty else [],
        "hardware": hardware(),
        "dependencies": deps(),
        "workers": [],
        "failures": [],
    }
    for spec in meta["graphs"]:
        args = [
            "--worker",
            "timing",
            "--spec",
            spec,
            "--queries",
            str(cfg["queries"]),
            "--repeats",
            str(cfg["repeats"]),
            "--seed",
            str(seed),
            "--range",
            str(range_km),
            "--out",
            str(out),
        ]
        try:
            secs = _spawn(args, timeout)
            meta["workers"].append({"kind": "timing", "g": spec, "seconds": round(secs, 1)})
            print(f"timing {spec}: {secs:.1f}s", flush=True)
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            meta["failures"].append({"kind": "timing", "g": spec, "error": str(exc)[-500:]})
            print(f"timing {spec}: FAILED ({type(exc).__name__})", flush=True)
            continue
        info = json.loads((out / f"worker-{spec}.json").read_text())["info"]
        for solver in info["solvers"]:
            alg, obj = solver.split("/")
            args = [
                "--worker",
                "memory",
                "--spec",
                spec,
                "--alg",
                alg,
                "--obj",
                obj,
                "--queries",
                str(cfg["memory_queries"]),
                "--seed",
                str(seed),
                "--range",
                str(range_km),
                "--out",
                str(out),
            ]
            try:
                _spawn(args, timeout)
            except (RuntimeError, subprocess.TimeoutExpired) as exc:
                meta["failures"].append(
                    {
                        "kind": "memory",
                        "g": spec,
                        "solver": f"{alg}/{obj}",
                        "error": str(exc)[-500:],
                    }
                )
    # merge worker files into the compact raw files
    graphs, qrows, trows, mrows = [], [], [], []
    for spec in meta["graphs"]:
        f = out / f"worker-{spec}.json"
        if f.exists():
            data = json.loads(f.read_text())
            graphs.append(data["info"])
            qrows += data["queries"]
            trows += data["timings"]
            f.unlink()
    for f in sorted(out.glob("mem-*.json")):
        mrows.append(json.loads(f.read_text()))
        f.unlink()
    meta["graph_info"] = graphs
    meta["finished_utc"] = datetime.now(UTC).isoformat(timespec="seconds")
    for name, rows in (("queries.jsonl.gz", qrows), ("timings.jsonl.gz", trows)):
        with gzip.open(out / name, "wt") as fh:
            fh.writelines(json.dumps(r, separators=(",", ":")) + "\n" for r in rows)
    with open(out / "memory.jsonl", "w") as fh:
        fh.writelines(json.dumps(r) + "\n" for r in mrows)
    (out / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    checks = validate(meta, qrows, trows, mrows)
    (out / "validation.json").write_text(json.dumps(checks, indent=2) + "\n")
    failed = [c for c in checks if not c["pass"]]
    print(f"{len(checks) - len(failed)}/{len(checks)} validation checks passed -> {out}")
    for c in failed:
        print(f"  FAIL {c['check']}: {c['detail']}")
    return 1 if failed or meta["failures"] else 0


def _close(a, b):
    return math.isclose(a, b, rel_tol=TOLERANCE["rel"], abs_tol=TOLERANCE["abs"])


def validate(meta, qrows, trows, mrows):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    add("no worker failures", not meta["failures"], json.dumps(meta["failures"])[:300])
    info = {i["g"]: i for i in meta.get("graph_info", [])}
    for g in meta["graphs"]:
        rows = [r for r in qrows if r["g"] == g]
        add(f"{g}: correctness rows present", rows, f"{len(rows)} queries")
        solvers = info.get(g, {}).get("solvers") or [f"{a}/{o}" for a, o in SOLVERS]
        for key in solvers:
            alg, obj = key.split("/")
            bad = []
            for r in rows:
                got, want = r["res"][key][0], r["oracle"][obj]
                if alg == "greedy":
                    if got is not None and (want is None or got < want - TOLERANCE["abs"]):
                        bad.append(r["q"])
                elif (got is None) != (want is None) or (got is not None and not _close(got, want)):
                    bad.append(r["q"])
            label = "never beats the oracle" if alg == "greedy" else "matches the oracle"
            add(f"{g}: {key} {label}", not bad, f"mismatched queries: {bad[:10]}")
        warm = [t for t in trows if t["g"] == g and t["phase"] == "warm"]
        add(
            f"{g}: every warm call was a cache hit",
            warm and all(t["hits"] == len(t["us"]) for t in warm),
        )
        n = {len(t["us"]) for t in trows if t["g"] == g}
        add(f"{g}: equal sample counts per timed group", len(n) == 1, f"sizes {sorted(n)}")
        add(
            f"{g}: memory rows for every solver",
            len([m for m in mrows if m["g"] == g]) == len(solvers),
        )
    return checks


def main():
    ap = argparse.ArgumentParser(description="RouteX benchmark (see module docstring)")
    ap.add_argument("--profile", choices=sorted(PROFILES), default="smoke")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--sizes", type=int, nargs="*")
    ap.add_argument("--queries", type=int)
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--timeout", type=int, default=3600, help="seconds per worker process")
    ap.add_argument("--worker", choices=["timing", "memory"], help=argparse.SUPPRESS)
    ap.add_argument("--spec", help=argparse.SUPPRESS)
    ap.add_argument("--alg", help=argparse.SUPPRESS)
    ap.add_argument("--obj", help=argparse.SUPPRESS)
    ap.add_argument("--range", type=float, default=RANGE_KM, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.worker == "timing":
        return timing_worker(a.spec, a.queries, a.repeats, a.seed, a.out, a.range) or 0
    if a.worker == "memory":
        return memory_worker(a.spec, a.alg, a.obj, a.queries, a.seed, a.out, a.range) or 0
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = a.out or ROOT / "runs" / f"{stamp}-{a.profile}"
    return run(a.profile, out, a.seed, a.sizes, a.queries, a.repeats, a.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
