"""Track geometry derived from a centreline polyline and a width.

Everything the race needs comes from the centreline: the on-track test, ordered
checkpoint gates, the start grid, crate and hazard spots and the bots' racing line.
"""

import math
from bisect import bisect_right
from dataclasses import dataclass

from turbo_track.src.geometry import (
    angle_diff,
    chaikin_closed,
    resample_closed,
    seg_closest,
    seg_dist_sq,
)
from turbo_track.src.settings import (
    CELL_SIZE,
    CENTRELINE_SPACING,
    CHAIKIN_PASSES,
    CHECKPOINTS,
    CRATE_FRACTIONS,
    CRATE_LANES,
    GATE_REACH,
    GRID_FIRST_ROW,
    GRID_LANE,
    GRID_ROW_GAP,
    TRACK_WIDTH,
)


@dataclass(frozen=True)
class TrackSpec:
    """Hand-designed layout: a control polygon (smoothed into the centreline).

    ``mud`` and ``boost`` entries are (lap fraction, lateral fraction of the
    half-width, radius).
    """

    name: str
    control: tuple
    start_edge: int
    mud: tuple = ()
    boost: tuple = ()


@dataclass(frozen=True)
class Gate:
    """Hidden checkpoint line across the track, crossed in the driving direction."""

    a: tuple
    b: tuple
    centre: tuple
    angle: float


@dataclass(frozen=True)
class Spot:
    x: float
    y: float
    radius: float = 0.0


def _rotate_to_start(points, control, start_edge):
    (ax, ay), (bx, by) = control[start_edge], control[(start_edge + 1) % len(control)]
    mid = ((ax + bx) / 2, (ay + by) / 2)
    first = min(range(len(points)), key=lambda i: math.dist(points[i], mid))
    return points[first:] + points[:first]


class Track:
    def __init__(self, spec, width=TRACK_WIDTH):
        self.name = spec.name
        self.width = width
        self.half_width = width / 2
        smooth = chaikin_closed(spec.control, CHAIKIN_PASSES)
        smooth = _rotate_to_start(smooth, spec.control, spec.start_edge)
        self.points = resample_closed(smooth, CENTRELINE_SPACING)
        self.count = len(self.points)
        self.cum = [0.0]
        for i in range(self.count):
            nxt = self.points[(i + 1) % self.count]
            self.cum.append(self.cum[-1] + math.dist(self.points[i], nxt))
        self.length = self.cum[-1]
        self._cells = {}
        self.gates = tuple(self._make_gate(k) for k in range(CHECKPOINTS))
        self.crates = self._crate_spots()
        self.mud = self._hazards(spec.mud)
        self.boost = self._hazards(spec.boost)

    # -- arc-length queries -------------------------------------------------
    def _seg(self, i):
        a = self.points[i % self.count]
        b = self.points[(i + 1) % self.count]
        return a[0], a[1], b[0], b[1]

    def _index_at(self, s):
        s %= self.length
        return min(bisect_right(self.cum, s) - 1, self.count - 1), s

    def point_at(self, s):
        i, s = self._index_at(s)
        ax, ay, bx, by = self._seg(i)
        t = (s - self.cum[i]) / max(1e-9, self.cum[i + 1] - self.cum[i])
        return ax + (bx - ax) * t, ay + (by - ay) * t

    def tangent_at(self, s):
        i, _ = self._index_at(s)
        ax, ay, bx, by = self._seg(i)
        return math.atan2(by - ay, bx - ax)

    def offset_point(self, s, lateral):
        """Point at arc length ``s`` shifted ``lateral`` px to the right of travel."""
        x, y = self.point_at(s)
        angle = self.tangent_at(s)
        return x - math.sin(angle) * lateral, y + math.cos(angle) * lateral

    def turn_between(self, s, distance):
        """Absolute change of track direction over ``distance`` px from ``s``."""
        return abs(angle_diff(self.tangent_at(s), self.tangent_at(s + distance)))

    # -- position queries ---------------------------------------------------
    def _candidates(self, cx, cy):
        cell = self._cells.get((cx, cy))
        if cell is None:
            mx, my = (cx + 0.5) * CELL_SIZE, (cy + 0.5) * CELL_SIZE
            reach = (self.half_width + CELL_SIZE * 0.7072) ** 2
            cell = tuple(
                i
                for i in range(self.count)
                if seg_dist_sq(mx, my, *self._seg(i)) <= reach
            )
            self._cells[(cx, cy)] = cell
        return cell

    def on_track(self, x, y):
        limit = self.half_width**2
        cell = self._candidates(int(x // CELL_SIZE), int(y // CELL_SIZE))
        return any(seg_dist_sq(x, y, *self._seg(i)) <= limit for i in cell)

    def closest_point(self, x, y):
        """Return (cx, cy, dist, arc_s) of the nearest centreline point."""
        best = None
        for i in range(self.count):
            cx, cy, t = seg_closest(x, y, *self._seg(i))
            d = math.hypot(x - cx, y - cy)
            if best is None or d < best[2]:
                best = (cx, cy, d, self.cum[i] + t * (self.cum[i + 1] - self.cum[i]))
        return best

    def edge_normal(self, x, y):
        """Unit vector pointing away from the centreline (for bounces)."""
        cx, cy, dist, _ = self.closest_point(x, y)
        if dist < 1e-9:
            return 1.0, 0.0
        return (x - cx) / dist, (y - cy) / dist

    def index_at(self, s):
        """Index of the centreline segment containing arc length ``s``."""
        return self._index_at(s)[0]

    def project(self, x, y, hint, rescan=True):
        """Return (segment_index, arc_s) near segment ``hint``.

        With ``rescan`` a far-off point is looked up over the whole loop instead.
        """
        best = None
        for i in range(hint - 2, hint + 7):
            cx, cy, t = seg_closest(x, y, *self._seg(i))
            d = (x - cx) ** 2 + (y - cy) ** 2
            if best is None or d < best[0]:
                idx = i % self.count
                best = (d, idx, self.cum[idx] + t * (self.cum[idx + 1] - self.cum[idx]))
        if rescan and best[0] > (self.width * 2) ** 2:
            _, _, _, s = self.closest_point(x, y)
            return self._index_at(s)[0], s
        return best[1], best[2]

    # -- derived race furniture --------------------------------------------
    def _make_gate(self, k):
        s = k * self.length / CHECKPOINTS
        x, y = self.point_at(s)
        angle = self.tangent_at(s)
        reach = self.half_width * GATE_REACH
        nx, ny = -math.sin(angle), math.cos(angle)
        a = (x - nx * reach, y - ny * reach)
        b = (x + nx * reach, y + ny * reach)
        return Gate(a, b, (x, y), angle)

    def gate_arc(self, n):
        """Unwrapped arc length of the ``n``-th gate passed (gate 0 is the line)."""
        return n * self.length / CHECKPOINTS

    def grid_slots(self):
        """Start positions (x, y, heading) behind the line, front row first."""
        slots = []
        for row in range(2):
            s = -(GRID_FIRST_ROW + row * GRID_ROW_GAP)
            for lane in (-1, 1):
                x, y = self.offset_point(s, lane * GRID_LANE * self.half_width)
                slots.append((x, y, self.tangent_at(s)))
        return slots

    def _crate_spots(self):
        return tuple(
            Spot(*self.offset_point(f * self.length, lane * self.half_width))
            for f in CRATE_FRACTIONS
            for lane in CRATE_LANES
        )

    def _hazards(self, entries):
        return tuple(
            Spot(*self.offset_point(f * self.length, lat * self.half_width), r)
            for f, lat, r in entries
        )
