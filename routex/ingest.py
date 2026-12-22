"""Validated ingestion of airport and directed-leg CSV files.

Expected files in one directory:

    manifest.json     name, version, mode, source, license, collected, fare_currency
    airports.csv      id,name,lat,lon
    connections.csv   origin,destination[,fare,currency]

Nothing is inferred: a leg exists only if a row lists it, and coordinates are
never used to invent services. Bad rows are rejected into the report instead of
stopping the import, so a licensed dataset you supply locally can be audited.

    python -m routex.ingest path/to/dataset [--report report.json]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .geo import validate_point
from .graph import Graph, validate_fare, validate_id

REQUIRED_MANIFEST = ("name", "version", "mode", "source", "license", "collected")


def _num(text):
    if text is None or str(text).strip() == "":
        return None
    try:
        value = float(text)
    except ValueError:
        return text  # validation below rejects it with the original value
    return value


def load_dataset(folder: str | Path, cache_size: int = 512) -> tuple[Graph, dict]:
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text())
    missing = [k for k in REQUIRED_MANIFEST if not manifest.get(k)]
    if missing:
        raise ValueError(f"manifest.json is missing {missing}")
    mode = manifest["mode"]
    if mode not in ("observed", "synthetic_fare"):
        raise ValueError("dataset mode must be observed or synthetic_fare")
    currency = manifest.get("fare_currency")
    report: dict = {
        "source": manifest["source"],
        "license": manifest["license"],
        "collected": manifest["collected"],
        "version": manifest["version"],
        "mode": mode,
        "rejected_airports": [],
        "duplicate_airports": [],
        "missing_locations": [],
        "duplicate_legs": [],
        "rejected_legs": [],
    }
    points, names = {}, {}
    with open(folder / "airports.csv", newline="") as fh:
        for n, row in enumerate(csv.DictReader(fh), start=2):
            try:
                aid = validate_id((row.get("id") or "").strip())
                lat, lon = validate_point(_num(row.get("lat")), _num(row.get("lon")))
            except ValueError as exc:
                report["rejected_airports"].append({"line": n, "reason": str(exc)})
                continue
            if aid in points:
                report["duplicate_airports"].append({"line": n, "id": aid})
                continue
            points[aid] = (lat, lon)
            names[aid] = (row.get("name") or aid).strip()
    edges, seen = [], set()
    with open(folder / "connections.csv", newline="") as fh:
        for n, row in enumerate(csv.DictReader(fh), start=2):
            a = (row.get("origin") or "").strip()
            b = (row.get("destination") or "").strip()
            bad = [x for x in (a, b) if x not in points]
            if bad:
                report["missing_locations"].append({"line": n, "airports": bad})
                continue
            try:
                if a == b:
                    raise ValueError("self-loop")
                fare = validate_fare(_num(row.get("fare")))
                row_cur = (row.get("currency") or "").strip() or None
                if fare is not None and row_cur not in (None, currency):
                    raise ValueError(f"currency {row_cur!r} differs from manifest {currency!r}")
            except ValueError as exc:
                report["rejected_legs"].append({"line": n, "reason": str(exc)})
                continue
            if (a, b, fare) in seen:
                report["duplicate_legs"].append({"line": n, "leg": [a, b]})
                continue
            seen.add((a, b, fare))
            edges.append((a, b, fare))
    graph = Graph(
        points,
        edges,
        version=manifest["version"],
        mode=mode,
        names=names,
        fare_currency=currency,
        cache_size=cache_size,
        meta={
            "name": manifest["name"],
            "source": manifest["source"],
            "license": manifest["license"],
            "collected": manifest["collected"],
        },
    )
    report.update(airports=len(points), legs=graph.edge_count, content_hash=graph.content_hash())
    return graph, report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folder")
    ap.add_argument("--report", help="write the data-quality report as JSON here")
    args = ap.parse_args(argv)
    try:
        _, report = load_dataset(args.folder)
    except (OSError, ValueError, KeyError) as exc:
        print(f"import failed: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(report, indent=2)
    if args.report:
        Path(args.report).write_text(text + "\n")
    print(text)
    problems = sum(
        len(report[k])
        for k in ("rejected_airports", "duplicate_airports", "missing_locations", "rejected_legs")
    )
    print(
        f"{report['airports']} airports, {report['legs']} legs, {problems} rejected rows",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
