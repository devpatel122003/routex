"""Turn a benchmark run directory into tables and charts. Never edit numbers by hand.

python bench_report.py runs/<run-id>                  # writes report.md, summary.json, *.svg
python bench_report.py runs/<run-id> --update-docs    # also refreshes BENCHMARKS.md
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import statistics
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# validated categorical slots 1-3 (dataviz reference palette, light surface)
SERIES = ["#257de0", "#f47230", "#00b894"]
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"


def load(run: Path):
    meta = json.loads((run / "meta.json").read_text())
    with gzip.open(run / "queries.jsonl.gz", "rt") as fh:
        queries = [json.loads(x) for x in fh]
    with gzip.open(run / "timings.jsonl.gz", "rt") as fh:
        timings = [json.loads(x) for x in fh]
    memory = [json.loads(x) for x in (run / "memory.jsonl").read_text().splitlines() if x]
    checks = json.loads((run / "validation.json").read_text())
    return meta, queries, timings, memory, checks


def pct(xs, p):
    """Nearest-rank percentile."""
    xs = sorted(xs)
    return xs[max(0, math.ceil(p / 100 * len(xs)) - 1)]


def summarise(meta, queries, timings, memory):
    rows = []
    info = {g["g"]: g for g in meta["graph_info"]}
    for g in meta["graphs"]:
        if g not in info:
            continue
        qs = [q for q in queries if q["g"] == g]
        for solver in info[g].get("solvers", meta["solvers"]):
            alg, obj = solver.split("/")
            res = [q["res"][solver] for q in qs]
            truth = [q["oracle"][obj] for q in qs]
            feasible = sum(t is not None for t in truth)
            solved = sum(r[0] is not None for r in res)
            solved_feasible = sum(r[0] is not None and t is not None for r, t in zip(res, truth))
            cold = [
                x
                for t in timings
                if t["g"] == g and t["solver"] == solver and t["phase"] == "cold"
                for x in t["us"]
            ]
            warm_rows = [
                t for t in timings if t["g"] == g and t["solver"] == solver and t["phase"] == "warm"
            ]
            warm = [x for t in warm_rows for x in t["us"]]
            rep_medians = [
                statistics.median(t["us"])
                for t in timings
                if t["g"] == g and t["solver"] == solver and t["phase"] == "cold"
            ]
            row = {
                "graph": g,
                "airports": info[g]["airports"],
                "legs": info[g]["legs"],
                "solver": solver,
                "objective": obj,
                "queries": len(qs),
                "distinct_pairs": info[g]["distinct_pairs"],
                "feasible": feasible,
                "solved": solved,
                "solved_among_feasible": solved_feasible,
                "success_rate_among_feasible": solved_feasible / feasible if feasible else None,
                "expanded_mean": statistics.mean(r[1] for r in res),
                "expanded_median": statistics.median(r[1] for r in res),
                "examined_mean": statistics.mean(r[2] for r in res),
                "cold_samples": len(cold),
                "cold_p50_us": pct(cold, 50),
                "cold_p95_us": pct(cold, 95),
                "cold_p99_us": pct(cold, 99) if len(cold) >= 1000 else None,
                "cold_rep_median_min_us": min(rep_medians),
                "cold_rep_median_max_us": max(rep_medians),
                "warm_p50_us": pct(warm, 50),
                "warm_p95_us": pct(warm, 95),
                "warm_hit_rate": sum(t["hits"] for t in warm_rows) / len(warm),
                "build_ms": info[g]["build_ms"],
            }
            if alg == "greedy":
                both = [(r[0], t) for r, t in zip(res, truth) if r[0] is not None and t is not None]
                excess = [a - b for a, b in both]
                ratio = [(a - b) / b for a, b in both if b > 0]
                row.update(
                    excess_n=len(both),
                    excess_km_mean=statistics.mean(excess) if excess else None,
                    excess_km_max=max(excess) if excess else None,
                    excess_pct_median=100 * statistics.median(ratio) if ratio else None,
                )
            mem = [m for m in memory if m["g"] == g and m["solver"] == solver]
            if mem:
                row["query_peak_bytes"] = mem[0]["query_peak_bytes_above_graph"]
                row["build_peak_bytes"] = mem[0]["build_peak_bytes"]
                row["memory_queries"] = mem[0]["queries"]
            for phase in ("trace_on", "trace_off"):
                xs = [
                    x
                    for t in timings
                    if t["g"] == g and t["solver"] == solver and t["phase"] == phase
                    for x in t["us"]
                ]
                if xs:
                    row[f"{phase}_p50_us"] = pct(xs, 50)
            rows.append(row)
    return rows


def astar_bands(meta, queries):
    """A* vs Dijkstra expansions on distance, per graph and great-circle band."""
    out = []
    for g in meta["graphs"]:
        for band in ("short", "medium", "long"):
            qs = [
                q
                for q in queries
                if q["g"] == g and q["band"] == band and q["oracle"]["distance"] is not None
            ]
            if not qs:
                continue
            d = [q["res"]["dijkstra/distance"][1] for q in qs]
            a = [q["res"]["astar/distance"][1] for q in qs]
            same = sum(
                math.isclose(
                    q["res"]["dijkstra/distance"][0],
                    q["res"]["astar/distance"][0],
                    rel_tol=1e-9,
                    abs_tol=1e-6,
                )
                for q in qs
            )
            ratios = [x / y for x, y in zip(a, d)]
            alt = [q["res"]["alt/distance"][1] for q in qs if "alt/distance" in q["res"]]
            extra = {}
            if len(alt) == len(qs):
                extra = {
                    "alt_expanded_median": statistics.median(alt),
                    "alt_ratio_median": statistics.median(x / y for x, y in zip(alt, d)),
                    "alt_same_distance": sum(
                        math.isclose(
                            q["res"]["dijkstra/distance"][0],
                            q["res"]["alt/distance"][0],
                            rel_tol=1e-9,
                            abs_tol=1e-6,
                        )
                        for q in qs
                    ),
                }
            out.append(
                {
                    **extra,
                    "graph": g,
                    "band": band,
                    "n": len(qs),
                    "same_distance": same,
                    "dijkstra_expanded_median": statistics.median(d),
                    "astar_expanded_median": statistics.median(a),
                    "ratio_median": statistics.median(ratios),
                    "ratio_p90": pct(ratios, 90),
                    "astar_fewer_share": sum(x < y for x, y in zip(a, d)) / len(qs),
                }
            )
    return out


def fare_effort(meta, queries):
    """Median airports expanded on the fare objective, per graph, reachable pairs."""
    out = []
    for g in meta["graphs"]:
        qs = [q for q in queries if q["g"] == g and q["oracle"]["fare"] is not None]
        if not qs or "alt/fare" not in qs[0]["res"]:
            continue
        med = {
            k: statistics.median(q["res"][f"{k}/fare"][1] for q in qs)
            for k in ("dijkstra", "astar", "alt")
        }
        out.append({"graph": g, "n": len(qs), **med})
    return out


# ------------------------------------------------------------------ SVG charts
def _axis_ticks(lo, hi, n=5):
    span = hi - lo or 1
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    t = math.ceil(lo / step) * step
    ticks = []
    while t <= hi + 1e-9:
        ticks.append(round(t, 10))
        t += step
    return ticks


def _fmt(v):
    return f"{v:,.0f}" if abs(v) >= 10 else f"{v:g}"


def ratio_chart(bands, path: Path, graphs):
    """Grouped bars: median A*/Dijkstra expansion ratio per distance band and graph size."""
    W, H, L, R, T, B = 720, 380, 64, 20, 56, 64
    pw, ph = W - L - R, H - T - B
    groups = ["short", "medium", "long"]
    graphs = [g for g in graphs if any(b["graph"] == g for b in bands)]
    shown = [b["ratio_median"] for b in bands if b["graph"] in graphs]
    title = (
        f"A* expanded {min(shown):.2f}–{max(shown):.2f}× of Dijkstra's airports (median), "
        "same route lengths"
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="system-ui,sans-serif" role="img" aria-labelledby="t d">',
        '<title id="t">A* expansions relative to Dijkstra</title>',
        '<desc id="d">Median ratio of airports expanded by A* to airports expanded by Dijkstra on the same distance query, by great-circle distance band and graph size. Lower means A* explored fewer airports. Route distances were identical in every query.</desc>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="{L}" y="22" font-size="15" font-weight="600" fill="{INK}">{escape(title)}</text>',
        f'<text x="{L}" y="40" font-size="12" fill="{MUTED}">Median of (A* airports expanded / Dijkstra airports expanded) per query; 1.0 = no saving. Reachable queries only.</text>',
    ]
    for t in _axis_ticks(0, 1.0):
        y = T + ph - t * ph
        out.append(
            f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{L - 8}" y="{y + 4:.1f}" font-size="11" fill="{MUTED}" text-anchor="end">{t:.1f}</text>'
        )
    gw = pw / len(groups)
    bw = min(36, (gw - 24) / max(1, len(graphs)) - 2)
    for gi, band in enumerate(groups):
        x0 = L + gi * gw + (gw - len(graphs) * (bw + 2)) / 2
        for si, g in enumerate(graphs):
            b = next((b for b in bands if b["graph"] == g and b["band"] == band), None)
            if not b:
                continue
            h = b["ratio_median"] * ph
            x, y = x0 + si * (bw + 2), T + ph - h
            r = min(4, bw / 2, h)
            out.append(
                f'<path d="M{x:.1f} {T + ph:.1f}V{y + r:.1f}q0 -{r} {r} -{r}h{bw - 2 * r:.1f}q{r} 0 {r} {r}V{T + ph:.1f}Z" fill="{SERIES[si % 3]}"/>'
            )
            out.append(
                f'<text x="{x + bw / 2:.1f}" y="{y - 5:.1f}" font-size="11" fill="{INK}" text-anchor="middle">{b["ratio_median"]:.2f}</text>'
            )
        out.append(
            f'<text x="{L + gi * gw + gw / 2:.1f}" y="{T + ph + 18}" font-size="12" fill="{INK}" text-anchor="middle">{band} third of queries</text>'
        )
    out.append(
        f'<line x1="{L}" x2="{W - R}" y1="{T + ph}" y2="{T + ph}" stroke="{MUTED}" stroke-width="1"/>'
    )
    lx = L
    for si, g in enumerate(graphs):
        label = f"{g} airports" if g != "fixture" else "5-airport fixture"
        out.append(
            f'<rect x="{lx}" y="{H - 24}" width="12" height="12" rx="2" fill="{SERIES[si % 3]}"/>'
        )
        out.append(
            f'<text x="{lx + 18}" y="{H - 14}" font-size="12" fill="{INK}">{escape(label)}</text>'
        )
        lx += 30 + 8 * len(label)
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n")


def scatter_chart(queries, graph, path: Path):
    """Airports expanded per query vs great-circle distance, Dijkstra and A*."""
    qs = [q for q in queries if q["g"] == graph and q["oracle"]["distance"] is not None]
    if not qs:
        return False
    W, H, L, R, T, B = 720, 400, 70, 20, 56, 58
    pw, ph = W - L - R, H - T - B
    fewer = sum(q["res"]["astar/distance"][1] < q["res"]["dijkstra/distance"][1] for q in qs)
    same = sum(
        math.isclose(
            q["res"]["astar/distance"][0],
            q["res"]["dijkstra/distance"][0],
            rel_tol=1e-9,
            abs_tol=1e-6,
        )
        for q in qs
    )
    headline_text = (
        f"A* expanded fewer airports on {fewer:,} of {len(qs):,} queries; "
        f"same route length on {same:,}"
    )
    xmax = max(q["gc_km"] for q in qs)
    ymax = max(max(q["res"]["dijkstra/distance"][1], q["res"]["astar/distance"][1]) for q in qs)
    xt, yt = _axis_ticks(0, xmax), _axis_ticks(0, ymax)
    xmax, ymax = max(xmax, xt[-1]), max(ymax, yt[-1])
    sx = lambda v: L + v / xmax * pw  # noqa: E731
    sy = lambda v: T + ph - v / ymax * ph  # noqa: E731
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="system-ui,sans-serif" role="img" aria-labelledby="t d">',
        f'<title id="t">Airports expanded per query, {graph}-airport graph</title>',
        f'<desc id="d">Each query appears twice: once for Dijkstra and once for A*. Horizontal axis is great-circle distance between origin and destination in km, vertical axis is airports expanded. {len(qs)} reachable queries.</desc>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="{L}" y="22" font-size="15" font-weight="600" fill="{INK}">{escape(headline_text)}</text>',
        f'<text x="{L}" y="40" font-size="12" fill="{MUTED}">{graph}-airport seeded graph, {len(qs)} reachable distance queries; one dot per query per algorithm.</text>',
    ]
    for t in yt:
        out.append(
            f'<line x1="{L}" x2="{W - R}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" stroke="{GRID}"/>'
        )
        out.append(
            f'<text x="{L - 8}" y="{sy(t) + 4:.1f}" font-size="11" fill="{MUTED}" text-anchor="end">{_fmt(t)}</text>'
        )
    for t in xt:
        out.append(
            f'<text x="{sx(t):.1f}" y="{T + ph + 16}" font-size="11" fill="{MUTED}" text-anchor="middle">{_fmt(t)}</text>'
        )
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{T + ph}" y2="{T + ph}" stroke="{MUTED}"/>')
    out.append(
        f'<text x="{L + pw / 2}" y="{H - 8}" font-size="12" fill="{INK}" text-anchor="middle">great-circle distance, origin to destination (km)</text>'
    )
    out.append(
        f'<text transform="translate(16 {T + ph / 2}) rotate(-90)" font-size="12" fill="{INK}" text-anchor="middle">airports expanded</text>'
    )
    for si, key in enumerate(("dijkstra/distance", "astar/distance")):
        for q in qs:
            out.append(
                f'<circle cx="{sx(q["gc_km"]):.1f}" cy="{sy(q["res"][key][1]):.1f}" r="2.6" fill="{SERIES[si]}" fill-opacity="0.75" stroke="#ffffff" stroke-width="0.8"/>'
            )
    for si, name in enumerate(("Dijkstra", "A* (great-circle heuristic)")):
        x = L + 10 + si * 130
        out.append(f'<circle cx="{x}" cy="{T + 8}" r="5" fill="{SERIES[si]}"/>')
        out.append(
            f'<text x="{x + 10}" y="{T + 12}" font-size="12" fill="{INK}">{escape(name)}</text>'
        )
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n")
    return True


# ------------------------------------------------------------------ markdown
def _n(v, d=1):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:,.{d}f}"
    return f"{v:,}"


def markdown(run: Path, meta, rows, bands, checks, rel: str, queries=()):
    hw = meta["hardware"]
    passed = sum(c["pass"] for c in checks)
    lines = [
        f"Run `{run.name}` · profile `{meta['profile']}` · revision `{(meta['revision'] or 'unknown')[:12]}`"
        f"{' (dirty)' if meta['dirty'] else ''} · seed {meta['seed']} · {meta['started_utc']}",
        "",
        f"Hardware: {hw['cpu']}, {hw['usable_cpus']} usable CPUs, {hw['mem_total']}, {hw['platform']}. "
        f"Python {meta['dependencies']['python']}, networkx {meta['dependencies']['networkx']} (oracle). "
        f"Command: `{meta['command']}`. Warmup: {meta['warmup']}. Timed repeats: {meta['repeats']} "
        f"(solver order rotated each repeat). Range {meta['range_km']:,.0f} km on every query.",
        "",
        f"Validation: {passed}/{len(checks)} checks passed ([validation.json]({rel}/validation.json)).",
        "",
        "**Graphs**",
        "",
        "| graph | version | airports | directed legs | build ms | ALT landmarks ms (KiB) | queries | distinct pairs |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for g in meta["graph_info"]:
        lm = g.get("landmark_ms") or {}
        lmb = g.get("landmark_bytes") or {}
        lms = " · ".join(f"{o} {lm[o]:.1f} ({lmb[o] / 1024:,.0f})" for o in sorted(lm)) or "—"
        lines.append(
            f"| {g['g']} | `{g['version']}` | {g['airports']:,} | {g['legs']:,} | "
            f"{g['build_ms']:.2f} | {lms} | {g['queries']:,} | {g['distinct_pairs']:,} |"
        )
    lines += [
        "",
        "**Correctness and search effort** (exact solvers compared with networkx; "
        f"tolerance rel {meta['tolerance']['rel']}, abs {meta['tolerance']['abs']})",
        "",
        "| graph | solver | feasible / queries | solved among feasible | airports expanded (mean) | legs examined (mean) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['graph']} | {r['solver']} | {r['feasible']:,} / {r['queries']:,} | "
            f"{r['solved_among_feasible']:,} ({_n(100 * r['success_rate_among_feasible'] if r['feasible'] else None)}%) | "
            f"{_n(r['expanded_mean'])} | {_n(r['examined_mean'])} |"
        )
    lines += [
        "",
        "**Greedy baseline** (excess distance only where greedy and the oracle both found a route)",
        "",
        "| graph | reached / feasible | excess km mean | excess km max | median excess % |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        if r["solver"].startswith("greedy"):
            lines.append(
                f"| {r['graph']} | {r['solved_among_feasible']:,} / {r['feasible']:,} | "
                f"{_n(r.get('excess_km_mean'))} | {_n(r.get('excess_km_max'))} | {_n(r.get('excess_pct_median'))} |"
            )
    lines += [
        "",
        "**Latency** (µs per `route()` call; cold = cache cleared, warm = identical repeat; "
        "p99 only with ≥1,000 samples; range shows the slowest and fastest per-repeat median)",
        "",
        "| graph | solver | samples | cold p50 | cold p95 | cold p99 | per-repeat median range | warm p50 | warm hit rate | query peak KiB |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        mem = r.get("query_peak_bytes")
        lines.append(
            f"| {r['graph']} | {r['solver']} | {r['cold_samples']:,} | {_n(r['cold_p50_us'])} | "
            f"{_n(r['cold_p95_us'])} | {_n(r['cold_p99_us'])} | {_n(r['cold_rep_median_min_us'])}–{_n(r['cold_rep_median_max_us'])} | "
            f"{_n(r['warm_p50_us'])} | {_n(100 * r['warm_hit_rate'])}% | {_n(mem / 1024 if mem is not None else None)} |"
        )
    lines += [
        "",
        "**Trace on vs off** (cold calls; trace records every expansion, relaxation and rejection)",
        "",
        "| graph | solver | p50 trace off µs | p50 trace on µs | ratio |",
        "|---|---|---:|---:|---:|",
    ]
    for r in rows:
        if "trace_on_p50_us" in r:
            lines.append(
                f"| {r['graph']} | {r['solver']} | {_n(r['trace_off_p50_us'])} | {_n(r['trace_on_p50_us'])} | "
                f"{r['trace_on_p50_us'] / r['trace_off_p50_us']:.2f}× |"
            )
    lines += [
        "",
        "**When does A\\* explore fewer airports?** (distance objective, reachable queries, "
        "split into thirds by great-circle distance)",
        "",
        "| graph | band | queries | identical distance | Dijkstra median expanded | A* median expanded | median ratio | A* expanded fewer | ALT median expanded | ALT median ratio |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for b in bands:
        alt = (
            f"{_n(b['alt_expanded_median'])} | {b['alt_ratio_median']:.2f}"
            if "alt_expanded_median" in b
            else "— | —"
        )
        lines.append(
            f"| {b['graph']} | {b['band']} | {b['n']:,} | {b['same_distance']:,} | "
            f"{_n(b['dijkstra_expanded_median'])} | {_n(b['astar_expanded_median'])} | "
            f"{b['ratio_median']:.2f} | {100 * b['astar_fewer_share']:.0f}% | {alt} |"
        )
    fares = fare_effort(meta, queries)
    if fares:
        lines += [
            "",
            "**Fare objective: median airports expanded** (reachable pairs; A\\* uses the "
            "fare-per-km floor, ALT adds landmark bounds; ratios are to Dijkstra)",
            "",
            "| graph | queries | Dijkstra | A* | ALT | A*/Dijkstra | ALT/Dijkstra |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for f in fares:
            lines.append(
                f"| {f['graph']} | {f['n']:,} | {_n(f['dijkstra'])} | {_n(f['astar'])} | {_n(f['alt'])} | "
                f"{f['astar'] / f['dijkstra']:.2f} | {f['alt'] / f['dijkstra']:.2f} |"
            )
    return "\n".join(lines) + "\n"


def _alt_line(meta, queries, g, short, long):
    fare = next((f for f in fare_effort(meta, queries) if f["graph"] == g), None)
    info = next(i for i in meta["graph_info"] if i["g"] == g)
    text = (
        f"- ALT (A* plus landmark bounds) on the same queries: {short['alt_ratio_median']:.2f}× "
        f"(shortest third) and {long['alt_ratio_median']:.2f}× (longest third) of Dijkstra's airports"
    )
    if fare:
        text += (
            f"; on fares {fare['alt'] / fare['dijkstra']:.2f}× against A*'s "
            f"{fare['astar'] / fare['dijkstra']:.2f}×"
        )
    lm = info.get("landmark_ms") or {}
    if lm:
        text += (
            f". Landmark preprocessing: {max(lm.values()):,.0f} ms per objective, once per graph"
        )
    return text + "."


def headline(meta, rows, bands, checks, rel, queries=()):
    """Short summary block: every number here comes from the run files."""
    by = {(r["graph"], r["solver"]): r for r in rows}
    out = []
    fx = by.get(("fixture", "greedy/distance"))
    if fx:
        out.append(
            f"- On the 5-airport teaching graph, all {fx['queries']} ordered pairs: "
            f"{fx['feasible']} are connected; greedy reaches {fx['solved_among_feasible']} of them."
        )
    largest = max((g for g in meta["graphs"] if g != "fixture"), key=int, default=None)
    if largest:
        gr = by[(largest, "greedy/distance")]
        out.append(
            f"- {int(largest):,}-airport seeded graph, {gr['queries']:,} queries: greedy reaches "
            f"{gr['solved_among_feasible']:,} of {gr['feasible']:,} connected pairs; where it does arrive, "
            f"its median route is {_n(gr.get('excess_pct_median'))}% longer than the shortest."
        )
        long = next((b for b in bands if b["graph"] == largest and b["band"] == "long"), None)
        short = next((b for b in bands if b["graph"] == largest and b["band"] == "short"), None)
        if long and short:
            out.append(
                f"- Same graph: A* expands a median {long['ratio_median']:.2f}× of Dijkstra's airports on the "
                f"longest third of queries and {short['ratio_median']:.2f}× on the shortest third, with identical "
                f"route distance in {long['same_distance'] + short['same_distance']:,} of "
                f"{long['n'] + short['n']:,} of those queries."
            )
            if "alt_ratio_median" in long:
                out.append(_alt_line(meta, queries, largest, short, long))
    exact = [r for r in rows if not r["solver"].startswith("greedy")]
    total = sum(r["queries"] for r in exact)
    out.append(
        f"- Exact solvers were checked against an independent networkx oracle: "
        f"{sum(c['pass'] for c in checks)}/{len(checks)} validation checks passed "
        f"over {total:,} solver-query pairs."
    )
    out.append(
        f"\nRun `{Path(rel).name}`, revision `{(meta['revision'] or '?')[:12]}`, "
        f"{meta['hardware']['cpu']}. [Full tables](BENCHMARKS.md) · [raw data]({rel}).\n"
    )
    return "\n".join(out) + "\n"


def headline_openflights(meta, rows, bands, checks, rel, queries=()):
    """Summary block for the real-network run; every number comes from the run files."""
    by = {(r["graph"], r["solver"]): r for r in rows}
    g = "openflights"
    gr = by[(g, "greedy/distance")]
    dj, a = by[(g, "dijkstra/distance")], by[(g, "astar/distance")]
    reach = [b for b in bands if b["graph"] == g]
    n = sum(b["n"] for b in reach)
    same = sum(b["same_distance"] for b in reach)
    fewer = round(sum(b["astar_fewer_share"] * b["n"] for b in reach))
    lo = min(b["ratio_median"] for b in reach)
    hi = max(b["ratio_median"] for b in reach)
    exact = [r for r in rows if not r["solver"].startswith("greedy")]
    out = [
        f"- OpenFlights network ({gr['airports']:,} airports, {gr['legs']:,} directed legs, "
        f"route data frozen in June 2014), {gr['queries']:,} random airport pairs: "
        f"{gr['feasible']:,} are connected.",
        f"- Greedy reaches {gr['solved_among_feasible']:,} of {gr['feasible']:,}; where it arrives, "
        f"its median route is {_n(gr.get('excess_pct_median'))}% longer than the shortest.",
        f"- A* expanded fewer airports than Dijkstra on {fewer:,} of {n:,} connected pairs "
        f"(median ratio {lo:.2f}–{hi:.2f}× by distance band), with identical distance on {same:,}. "
        f"Cold p50: Dijkstra {_n(dj['cold_p50_us'])} µs, A* {_n(a['cold_p50_us'])} µs.",
        *(
            [
                f"- ALT (A* plus landmark bounds): median {min(b['alt_ratio_median'] for b in reach):.2f}–"
                f"{max(b['alt_ratio_median'] for b in reach):.2f}× of Dijkstra's airports, identical distance on "
                f"{sum(b['alt_same_distance'] for b in reach):,}; cold p50 "
                f"{_n(by[(g, 'alt/distance')]['cold_p50_us'])} µs."
            ]
            if all("alt_ratio_median" in b for b in reach)
            else []
        ),
        f"- {sum(c['pass'] for c in checks)}/{len(checks)} validation checks passed over "
        f"{sum(r['queries'] for r in exact):,} solver-query pairs (no fares in this data, "
        f"so fare solvers were not run).",
        f"\nRun `{Path(rel).name}`, revision `{(meta['revision'] or '?')[:12]}`. "
        f"Data: [OpenFlights](https://openflights.org/data.php), ODbL. "
        f"[Full tables](BENCHMARKS.md#real-network-openflights) · [raw data]({rel}).\n",
    ]
    return "\n".join(out) + "\n"


def replace_block(path: Path, text: str, name: str = "bench"):
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    body = path.read_text()
    if start not in body or end not in body:
        raise SystemExit(f"{path} has no {start} ... {end} markers")
    head, rest = body.split(start, 1)
    _, tail = rest.split(end, 1)
    path.write_text(
        f"{head}{start}\n<!-- generated by bench_report.py; do not edit by hand -->\n{text}{end}{tail}"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("--update-docs", action="store_true")
    a = ap.parse_args()
    run = a.run.resolve()
    meta, queries, timings, memory, checks = load(run)
    rows = summarise(meta, queries, timings, memory)
    bands = astar_bands(meta, queries)
    (run / "summary.json").write_text(
        json.dumps({"rows": rows, "astar_bands": bands}, indent=1) + "\n"
    )
    real = meta["profile"] == "openflights"
    big = [g for g in meta["graphs"] if g != "fixture"]
    if not real:  # no charts drawn from third-party data (OpenFlights asks for a license)
        ratio_chart(bands, run / "astar_ratio.svg", big)
    if big and not real:
        scatter_chart(queries, "1000" if "1000" in big else big[-1], run / "expanded_by_query.svg")
    try:
        rel = run.relative_to(ROOT).as_posix()
    except ValueError:
        rel = "."
    md = markdown(run, meta, rows, bands, checks, rel, queries)
    (run / "report.md").write_text(markdown(run, meta, rows, bands, checks, ".", queries))
    if a.update_docs and real:
        replace_block(ROOT / "BENCHMARKS.md", md, "bench-openflights")
        replace_block(
            ROOT / "BENCHMARKS.md",
            headline_openflights(meta, rows, bands, checks, rel, queries),
            "summary-openflights",
        )
    elif a.update_docs:
        replace_block(ROOT / "BENCHMARKS.md", md)
        replace_block(
            ROOT / "BENCHMARKS.md", headline(meta, rows, bands, checks, rel, queries), "summary"
        )
    print(md)
    return 0 if all(c["pass"] for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
