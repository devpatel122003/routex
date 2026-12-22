"""Bounded search traces for replay in the map.

Events are compact lists so a trace serialises cheaply:

    ["expand", airport, legs, cost, side]      a state was settled
    ["relax",  from, to, cost, side]           a better label was found
    ["reject", from, to, reason, side]         a leg was filtered out

``side`` is "f" (forward) or "b" (backward, bidirectional search only).
Recording stops at ``max_events``; ``truncated`` then reports it honestly.
"""

from __future__ import annotations


class Trace:
    def __init__(self, ids, max_events: int = 50_000):
        self.ids = ids
        self.max_events = max_events
        self.events: list[list] = []
        self.total = 0

    @property
    def truncated(self) -> bool:
        return self.total > len(self.events)

    def _add(self, event):
        self.total += 1
        if len(self.events) < self.max_events:
            self.events.append(event)

    def expand(self, i, legs, cost, side="f"):
        self._add(["expand", self.ids[i], legs, round(cost, 6), side])

    def relax(self, i, j, cost, side="f"):
        self._add(["relax", self.ids[i], self.ids[j], round(cost, 6), side])

    def reject(self, i, j, reason, side="f"):
        self._add(["reject", self.ids[i], self.ids[j], reason, side])

    def batch(self, offset: int = 0, limit: int = 1000) -> dict:
        offset = max(0, offset)
        limit = max(1, min(limit, 5000))
        return {
            "offset": offset,
            "events": self.events[offset : offset + limit],
            "stored": len(self.events),
            "total": self.total,
            "truncated": self.truncated,
            "done": offset + limit >= len(self.events),
        }
