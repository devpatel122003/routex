"""Closed-loop HTTP load test of /v1/route under gunicorn, on this machine.

    python scripts/loadtest.py                          # writes benchmarks/load/<stamp>/
    python scripts/loadtest.py --workers 1 2 4 --clients 4 --seconds 15

For each worker count it starts `gunicorn -w N app:app`, warms every worker, then
runs C client processes. Each client keeps one HTTP/1.1 connection open and sends
the next request as soon as the previous answer arrives (closed loop), so
throughput is what the server sustained at that concurrency, not an offered rate.

Two query mixes on the seeded 1,000-airport graph, Dijkstra on distance:
    cold   random ordered pairs (about a million exist; each worker's cache holds
           512), so nearly every request is a cache miss and runs a search
    hot    20 fixed pairs, so after warmup nearly every request is a cache hit

Limits, stated in the output: clients and server share the same CPUs, so the
client processes take cores the server could otherwise use; there is no network
between them; one run per setting.
"""

from __future__ import annotations

import argparse
import http.client
import json
import multiprocessing as mp
import os
import platform
import random
import signal
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPH = "synthetic-1000"


def pct(xs, p):
    xs = sorted(xs)
    return xs[max(0, -(-len(xs) * p // 100) - 1)] if xs else None


def pairs(mix, seed):
    sys.path.insert(0, str(ROOT))
    from routex.registry import get

    ids = list(get(GRAPH).ids)
    rng = random.Random(seed)
    if mix == "hot":
        return [tuple(rng.sample(ids, 2)) for _ in range(20)]
    return [tuple(rng.sample(ids, 2)) for _ in range(20000)]


def client(port, work, seconds, seed, out):
    rng = random.Random(seed)
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    lat, codes = [], {}
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        s, t = rng.choice(work)
        body = json.dumps({"graph": GRAPH, "origin": s, "destination": t, "algorithm": "dijkstra"})
        t0 = time.perf_counter()
        try:
            conn.request("POST", "/v1/route", body, {"Content-Type": "application/json"})
            resp = conn.getresponse()
            resp.read()
            code = resp.status
        except (OSError, http.client.HTTPException):
            code = "error"
            conn.close()
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        lat.append((time.perf_counter() - t0) * 1000)
        codes[str(code)] = codes.get(str(code), 0) + 1
    out.put({"lat": lat, "codes": codes})


def wait_ready(port, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        try:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
            c.request("GET", "/healthz")
            if c.getresponse().status == 200:
                return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("gunicorn did not become ready")


def run_level(workers, clients, seconds, mix, port, seed):
    work = pairs(mix, seed)
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "gunicorn",
            "-w",
            str(workers),
            "-b",
            f"127.0.0.1:{port}",
            "--log-level",
            "warning",
            "app:app",
        ],
        cwd=ROOT,
        start_new_session=True,
    )
    try:
        wait_ready(port)
        # warm every worker: build the graph and, for "hot", fill each cache
        q: mp.Queue = mp.Queue()
        warm = [
            mp.Process(target=client, args=(port, work, 3.0, seed + 100 + i, q))
            for i in range(clients)
        ]
        [p.start() for p in warm]
        [q.get() for _ in warm]
        [p.join() for p in warm]
        procs = [
            mp.Process(target=client, args=(port, work, seconds, seed + i, q))
            for i in range(clients)
        ]
        t0 = time.perf_counter()
        [p.start() for p in procs]
        results = [q.get() for _ in procs]
        [p.join() for p in procs]
        wall = time.perf_counter() - t0
    finally:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=10)
    lat = [x for r in results for x in r["lat"]]
    codes: dict[str, int] = {}
    for r in results:
        for k, v in r["codes"].items():
            codes[k] = codes.get(k, 0) + v
    return {
        "workers": workers,
        "clients": clients,
        "mix": mix,
        "seconds": seconds,
        "requests": len(lat),
        "throughput_rps": len(lat) / wall,
        "p50_ms": pct(lat, 50),
        "p95_ms": pct(lat, 95),
        "p99_ms": pct(lat, 99),
        "mean_ms": statistics.mean(lat),
        "status_codes": codes,
    }


def report(meta, rows):
    lines = [
        f"Load test `{meta['run']}` · revision `{(meta['revision'] or '?')[:12]}` · "
        f"{meta['started_utc']}",
        "",
        f"{meta['cpu']}, {meta['usable_cpus']} usable CPUs, Python {meta['python']}, "
        f"gunicorn {meta['gunicorn']} sync workers. Closed loop: {meta['clients']} client "
        f"processes, "
        f"one keep-alive connection each, {meta['seconds']} s per setting after a 3 s warmup. "
        f"Graph `{GRAPH}`, Dijkstra on distance. Clients run on the same CPUs as the server.",
        "",
        "| mix | workers | requests | throughput (req/s) | p50 ms | p95 ms | p99 ms | non-200 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        bad = sum(v for k, v in r["status_codes"].items() if k != "200")
        lines.append(
            f"| {r['mix']} | {r['workers']} | {r['requests']:,} | {r['throughput_rps']:,.0f} | "
            f"{r['p50_ms']:.2f} | {r['p95_ms']:.2f} | {r['p99_ms']:.2f} | {bad} |"
        )
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--workers", type=int, nargs="+", default=[1, 2, 4])
    ap.add_argument("--clients", type=int, default=4)
    ap.add_argument("--seconds", type=float, default=15.0)
    ap.add_argument("--mix", nargs="+", default=["cold", "hot"], choices=["cold", "hot"])
    ap.add_argument("--port", type=int, default=5099)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    from importlib.metadata import version

    rev = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    dirty = bool(
        subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        ).stdout.strip()
    )
    cpu = platform.processor()
    try:
        cpu = next(
            x.split(":", 1)[1].strip()
            for x in Path("/proc/cpuinfo").read_text().splitlines()
            if x.startswith("model name")
        )
    except (OSError, StopIteration):
        pass
    stamp = datetime.now(UTC).strftime("%Y-%m-%d")
    out = a.out or ROOT / "benchmarks" / "load" / f"{stamp}-{(rev or 'unknown')[:7]}"
    out.mkdir(parents=True, exist_ok=False)
    meta = {
        "run": out.name,
        "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "command": " ".join([Path(sys.executable).name, *sys.argv]),
        "revision": rev,
        "dirty": dirty,
        "cpu": cpu,
        "usable_cpus": len(os.sched_getaffinity(0))
        if hasattr(os, "sched_getaffinity")
        else os.cpu_count(),
        "python": platform.python_version(),
        "gunicorn": version("gunicorn"),
        "clients": a.clients,
        "seconds": a.seconds,
        "graph": GRAPH,
    }
    rows = []
    for mix in a.mix:
        for w in a.workers:
            r = run_level(w, a.clients, a.seconds, mix, a.port, a.seed)
            rows.append(r)
            print(
                f"{mix} w={w}: {r['throughput_rps']:,.0f} req/s, p50 {r['p50_ms']:.2f} ms, "
                f"p99 {r['p99_ms']:.2f} ms, codes {r['status_codes']}",
                flush=True,
            )
    (out / "results.json").write_text(json.dumps({"meta": meta, "rows": rows}, indent=2) + "\n")
    (out / "report.md").write_text(report(meta, rows))
    print(report(meta, rows))
    return 0 if all(set(r["status_codes"]) == {"200"} for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
