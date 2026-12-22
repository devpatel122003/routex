"""Download the OpenFlights airport and route databases and convert them to a
RouteX dataset directory (manifest.json, airports.csv, connections.csv).

    python scripts/fetch_openflights.py                # writes data/openflights/
    python scripts/fetch_openflights.py --out DIR
    python scripts/fetch_openflights.py --from-dir DIR # use already-downloaded .dat files

The output is NOT committed to this repository (data/openflights/ is ignored).
OpenFlights publishes these databases under the Open Database License (ODbL)
v1.0, with individual contents under the Database Contents License. If you
publish anything derived from them, credit OpenFlights (https://openflights.org/data.php)
and license the derived database under the ODbL as well.

The route data stopped being updated in June 2014, so it describes historical
service, not today's network. There are no fares: the graph uses mode
"observed" and supports distance and leg-count searches only.

Conversion rules (nothing is inferred):
- Only direct routes (Stops = 0). Codeshare rows are kept, then each directed
  airport pair is stored once, so the graph says "some airline flew A to B".
- Routes are joined to airports by OpenFlights airport ID, not by code, because
  some codes are missing or reused.
- An airport's RouteX id is its IATA code, else its ICAO code, else "OF<id>".
- Airports that no kept route touches are dropped.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://raw.githubusercontent.com/jpatokal/openflights/master/data/"
# SHA-256 of the files this repository's committed benchmark was run on.
EXPECTED = {
    "airports.dat": "9387cdb38df5bd664da823f8ccb69fdd9b33a1888f5b7cca09c34a3cd9ff59f9",
    "routes.dat": "bd373706238134f619c624c606dccc74c05c2582a977c489c81de501735f2390",
}
NULL = "\\N"


def fetch(name: str, src: Path | None) -> bytes:
    if src is not None:
        return (src / name).read_bytes()
    with urllib.request.urlopen(BASE + name, timeout=60) as resp:  # noqa: S310 (fixed https URL)
        return resp.read()


def _code(value: str) -> str | None:
    value = value.strip()
    return value if value and value != NULL else None


def convert(airports_raw: bytes, routes_raw: bytes) -> tuple[list, list, dict]:
    airports = {}
    for row in csv.reader(io.StringIO(airports_raw.decode("utf-8"))):
        if len(row) < 8:
            continue
        of_id, name, city, country, iata, icao, lat, lon = row[:8]
        try:
            latf, lonf = float(lat), float(lon)
        except ValueError:
            continue
        rid = _code(iata) or _code(icao) or f"OF{of_id}"
        airports[of_id.strip()] = (rid, f"{name} ({city}, {country})", latf, lonf)

    pairs, stats = set(), {"routes_read": 0, "not_direct": 0, "unknown_airport": 0, "self_loop": 0}
    for row in csv.reader(io.StringIO(routes_raw.decode("utf-8"))):
        if len(row) < 8:
            continue
        stats["routes_read"] += 1
        if row[7].strip() != "0":
            stats["not_direct"] += 1
            continue
        a, b = airports.get(row[3].strip()), airports.get(row[5].strip())
        if a is None or b is None:
            stats["unknown_airport"] += 1
            continue
        if a[0] == b[0]:
            stats["self_loop"] += 1
            continue
        pairs.add((a[0], b[0]))

    used = {x for p in pairs for x in p}
    by_id = {}
    for rid, name, lat, lon in airports.values():
        if rid in used and rid not in by_id:
            by_id[rid] = (rid, name, lat, lon)
    stats["directed_pairs"] = len(pairs)
    stats["airports"] = len(by_id)
    return sorted(by_id.values()), sorted(pairs), stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "openflights")
    ap.add_argument("--from-dir", type=Path, help="read airports.dat and routes.dat from here")
    ap.add_argument(
        "--allow-changed",
        action="store_true",
        help="accept files whose SHA-256 differs from the benchmarked snapshot",
    )
    args = ap.parse_args(argv)

    raw, hashes = {}, {}
    for name in EXPECTED:
        raw[name] = fetch(name, args.from_dir)
        hashes[name] = hashlib.sha256(raw[name]).hexdigest()
        if hashes[name] != EXPECTED[name] and not args.allow_changed:
            print(
                f"{name}: SHA-256 {hashes[name]} differs from the benchmarked snapshot "
                f"{EXPECTED[name]}. Rerun with --allow-changed to use it anyway.",
                file=sys.stderr,
            )
            return 1

    airports, pairs, stats = convert(raw["airports.dat"], raw["routes.dat"])
    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "airports.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "name", "lat", "lon"])
        w.writerows(airports)
    with open(args.out / "connections.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["origin", "destination"])
        w.writerows(pairs)
    manifest = {
        "name": "openflights",
        "version": "openflights-" + hashes["routes.dat"][:12],
        "mode": "observed",
        "source": (
            "OpenFlights airports.dat and routes.dat (https://openflights.org/data.php), "
            "direct routes only, one leg per directed airport pair. Route data was last "
            "updated in June 2014 and is historical."
        ),
        "license": (
            "Open Database License (ODbL) v1.0; contents under the Database Contents License. "
            "Credit OpenFlights; not redistributed in this repository."
        ),
        "collected": datetime.now(UTC).date().isoformat(),
        "sha256": hashes,
        "conversion": stats,
    }
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(stats))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
