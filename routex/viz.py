"""Offline SVG rendering of a graph and one search result.

Equirectangular projection centred on the widest empty longitude gap, so a
graph that straddles 180 degrees stays in one piece. Legs whose projected
longitude jump exceeds 180 degrees are drawn as two segments that leave one
edge of the frame and re-enter on the other. Colours come from the Okabe-Ito
palette and every state also has a distinct line style and a text legend.
"""

from __future__ import annotations

from html import escape

from .geo import wrap_lon

ROUTE = "#0072B2"  # blue, solid, thick
REJECT = "#D55E00"  # vermillion, dotted
VISITED = "#E69F00"  # orange ring
LEG = "#8A9BA8"  # neutral grey
CLOSED = "#000000"


GLOBAL_GAP = 40.0  # degrees; keep in step with static/app.js


def centre_longitude(lons):
    if not lons:
        return 0.0
    xs = sorted(wrap_lon(x) for x in lons)
    gaps = [(xs[0] + 360 - xs[-1], xs[-1])] + [(b - a, a) for a, b in zip(xs, xs[1:])]
    size, start = max(gaps)
    if size < GLOBAL_GAP:  # whole-globe data: keep the seam in the Pacific
        return 0.0
    return wrap_lon(start + size / 2 + 180)


class Projection:
    def __init__(self, coords, width=640, height=360, pad=36):
        self.c = centre_longitude([lon for _, lon in coords])
        xs = [self.lon(lon) for _, lon in coords] or [0.0]
        ys = [lat for lat, _ in coords] or [0.0]
        self.x0, self.x1 = min(xs), max(xs)
        self.y0, self.y1 = min(ys), max(ys)
        span = max(self.x1 - self.x0, (self.y1 - self.y0) * width / height, 1e-6)
        self.k = (width - 2 * pad) / span
        self.w, self.h, self.pad = width, height, pad
        self.ox = pad + ((width - 2 * pad) - (self.x1 - self.x0) * self.k) / 2
        self.oy = pad + ((height - 2 * pad) - (self.y1 - self.y0) * self.k) / 2

    def lon(self, lon):
        return wrap_lon(lon - self.c)

    def xy(self, p):
        lat, lon = p
        return (self.ox + (self.lon(lon) - self.x0) * self.k, self.oy + (self.y1 - lat) * self.k)

    def segments(self, a, b):
        """One or two line segments for the shorter way round from a to b."""
        la, lb = self.lon(a[1]), self.lon(b[1])
        if abs(lb - la) <= 180:
            return [(self.xy(a), self.xy(b))]
        # cross the seam: split at +/-180 relative longitude
        edge = 180.0 if la > 0 else -180.0
        t = (edge - la) / ((lb + (360 if la > 0 else -360)) - la)
        lat = a[0] + (b[0] - a[0]) * t
        xa = self.ox + (edge - self.x0) * self.k
        xb = self.ox + (-edge - self.x0) * self.k
        y = self.oy + (self.y1 - lat) * self.k
        return [(self.xy(a), (xa, y)), ((xb, y), self.xy(b))]


def render_svg(graph, result=None, closed=(), width=640, height=360, title=None, max_legs=6000):
    result = result or {}
    proj = Projection(graph.coords, width, height)
    route = list(result.get("itinerary") or ())
    route_legs = set(zip(route, route[1:]))
    rejected = {tuple(x) for x in result.get("rejected") or ()}
    closed = set(closed)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height + 70}" '
        f'role="img" aria-labelledby="t d" font-family="system-ui,sans-serif">',
        f'<title id="t">{escape(title or "RouteX map")}</title>',
        f'<desc id="d">{escape(_describe(graph, result))}</desc>',
        f'<rect width="{width}" height="{height + 70}" fill="#ffffff"/>',
    ]
    dash = ' stroke-dasharray="6 4"' if graph.simulated else ""
    legs = [] if graph.simulated else list(graph.edges())[:max_legs]
    if graph.simulated:  # draw only the legs that matter; never all pairs
        legs = [(a, b, 0, None) for a, b in route_legs | rejected]
    for a, b, *_ in legs:
        if (a, b) in route_legs:
            continue
        colour, style, w = (
            (REJECT, ' stroke-dasharray="1.5 3"', 1.6) if (a, b) in rejected else (LEG, dash, 1)
        )
        for (x1, y1), (x2, y2) in proj.segments(graph.points[a], graph.points[b]):
            out.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{colour}" stroke-width="{w}"{style}/>'
            )
    for a, b in zip(route, route[1:]):
        for (x1, y1), (x2, y2) in proj.segments(graph.points[a], graph.points[b]):
            out.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{ROUTE}" stroke-width="4"{dash} stroke-linecap="round"/>'
            )
    small = len(graph.ids) <= 60
    for aid in graph.ids:
        if not small and aid not in route and aid not in closed:
            continue
        x, y = proj.xy(graph.points[aid])
        if aid in closed:
            out.append(
                f'<path d="M{x - 6:.1f} {y - 6:.1f}l12 12m0 -12l-12 12" stroke="{CLOSED}" '
                'stroke-width="2.5"/>'
            )
        else:
            ring = VISITED if aid in route else "#4D5B66"
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#fff" stroke="{ring}" '
                'stroke-width="2.5"/>'
            )
        label = aid + (" (closed)" if aid in closed else "")
        out.append(
            f'<text x="{x + 8:.1f}" y="{y - 8:.1f}" font-size="14" fill="#111">'
            f"{escape(label)}</text>"
        )
    y = height + 18
    items = [
        (ROUTE, "", 4, "chosen route"),
        (REJECT, "1.5 3", 1.6, "rejected leg"),
        (
            LEG,
            "6 4" if graph.simulated else "",
            1,
            "simulated range-only leg" if graph.simulated else f"leg ({_kind(graph)})",
        ),
    ]
    x = 12
    for colour, da, w, text in items:
        d = f' stroke-dasharray="{da}"' if da else ""
        out.append(
            f'<line x1="{x}" y1="{y}" x2="{x + 28}" y2="{y}" stroke="{colour}" '
            f'stroke-width="{w}"{d}/>'
        )
        out.append(
            f'<text x="{x + 34}" y="{y + 4}" font-size="12" fill="#111">{escape(text)}</text>'
        )
        x += 46 + 7 * len(text)
    out.append(
        f'<text x="12" y="{y + 26}" font-size="12" fill="#333">'
        f"{escape(_caption(graph, result))}</text>"
    )
    out.append("</svg>")
    return "\n".join(out)


def _kind(graph):
    return "historical observed route" if graph.mode == "observed" else "synthetic"


def _caption(graph, result):
    if graph.simulated:
        mode = "simulated legs"
    elif graph.mode == "observed":
        mode = "observed routes from an imported dataset, no fares or schedules"
    else:
        mode = "synthetic data, not real schedules or fares"
    return f"Graph {graph.version} ({mode}). Schematic projection, not to scale."


def _describe(graph, result):
    if result.get("itinerary"):
        km = result.get("distance", 0)
        return (
            f"Route {' to '.join(result['itinerary'])}, {km:.0f} km, "
            f"{result.get('stops', 0)} stop(s)."
        )
    if result.get("error"):
        return f"No route: {result['error']}."
    return f"{len(graph.ids)} airports."
