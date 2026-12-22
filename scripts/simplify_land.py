"""Reduce Natural Earth 110m land polygons to rounded coordinate rings (lon, lat).

Usage: python -I scripts/simplify_land.py ne_110m_land.geojson data/geo/land-110m.json
Source: github.com/nvkelso/natural-earth-vector, geojson/ne_110m_land.geojson (public domain).
"""

import json
import math
import sys

src, dst = sys.argv[1], sys.argv[2]
data = json.load(open(src))
assert data.get("type") == "FeatureCollection"
rings = []
for f in data["features"]:
    geom = f["geometry"]
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        for ring in poly:
            pts = []
            for lon, lat in ring:
                assert isinstance(lon, (int, float)) and isinstance(lat, (int, float))
                assert (
                    math.isfinite(lon)
                    and math.isfinite(lat)
                    and -180 <= lon <= 180
                    and -90 <= lat <= 90
                )
                p = [round(lon, 2), round(lat, 2)]
                if not pts or p != pts[-1]:
                    pts.append(p)
            if len(pts) >= 4:
                rings.append(pts)
out = {
    "source": "Natural Earth 1:110m physical land (ne_110m_land), naturalearthdata.com",
    "license": "Public domain (Natural Earth terms of use)",
    "retrieved": "2026-12-22",
    "processing": "rings extracted from polygons, coordinates rounded to 0.01 degree; [lon, lat]",
    "rings": rings,
}
json.dump(out, open(dst, "w"), separators=(",", ":"))
print(len(rings), "rings", sum(len(r) for r in rings), "points")
