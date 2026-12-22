"""Independent brute-force oracle: enumerate every simple path.

Deliberately shares no code with routex.search. With non-negative weights an
optimal walk can always be shortcut to a simple path that is no worse and has
no more legs, so simple paths are enough for every objective and stop cap.
"""

import math

from routex.geo import distance


def legs_table(points, edges, r=math.inf):
    """{(u, v): [(km, fare_or_None), ...]} for legs within range r."""
    table = {}
    for a, b, f in edges:
        if a == b:
            continue
        km = distance(points[a], points[b])
        if km <= r:
            table.setdefault((a, b), []).append((km, f))
    return table


def simple_paths(points, table, s, t, closed=(), max_legs=None):
    if s in closed or t in closed:
        return
    out = {}
    for u, v in table:
        out.setdefault(u, []).append(v)
    for u in out:
        out[u] = sorted(set(out[u]))
    stack = [(s, [s])]
    while stack:
        node, path = stack.pop()
        if node == t:
            yield path
            continue
        if max_legs is not None and len(path) - 1 >= max_legs:
            continue
        for v in out.get(node, ()):
            if v not in path and v not in closed:
                stack.append((v, path + [v]))


def path_cost(table, path, objective):
    total = 0.0
    for u, v in zip(path, path[1:]):
        opts = table[(u, v)]
        if objective == "distance":
            total += opts[0][0]
        elif objective == "legs":
            total += 1
        else:
            fares = [f for _, f in opts if f is not None]
            if not fares:
                return None
            total += min(fares)
    return total


def best(points, edges, s, t, objective, closed=(), r=math.inf, max_stops=None):
    table = legs_table(points, edges, r)
    max_legs = None if max_stops is None else max_stops + 1
    costs = [
        c
        for p in simple_paths(points, table, s, t, closed, max_legs)
        if (c := path_cost(table, p, objective)) is not None
    ]
    return min(costs) if costs else None


def all_costs(points, edges, s, t, objective, closed=(), r=math.inf, max_stops=None):
    table = legs_table(points, edges, r)
    max_legs = None if max_stops is None else max_stops + 1
    return sorted(
        c
        for p in simple_paths(points, table, s, t, closed, max_legs)
        if (c := path_cost(table, p, objective)) is not None
    )


def pareto_front(points, edges, s, t, closed=(), r=math.inf, max_stops=None):
    table = legs_table(points, edges, r)
    max_legs = None if max_stops is None else max_stops + 1
    pts = {
        (path_cost(table, p, "fare"), len(p) - 1)
        for p in simple_paths(points, table, s, t, closed, max_legs)
    }
    pts = {p for p in pts if p[0] is not None}
    return sorted(p for p in pts if not any(q != p and q[0] <= p[0] and q[1] <= p[1] for q in pts))
