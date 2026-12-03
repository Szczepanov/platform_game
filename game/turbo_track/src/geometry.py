"""Pure 2D helpers: segments, angles, curve smoothing and resampling."""

import math


def seg_closest(px, py, ax, ay, bx, by):
    """Return (closest_x, closest_y, t) for point P against segment A-B."""
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    t = 0.0 if length_sq == 0 else ((px - ax) * dx + (py - ay) * dy) / length_sq
    t = max(0.0, min(1.0, t))
    return ax + dx * t, ay + dy * t, t


def seg_dist_sq(px, py, ax, ay, bx, by):
    cx, cy, _ = seg_closest(px, py, ax, ay, bx, by)
    return (px - cx) ** 2 + (py - cy) ** 2


def _side(ax, ay, bx, by, px, py):
    return (bx - ax) * (py - ay) - (by - ay) * (px - ax)


def segments_cross(p1, p2, q1, q2):
    """True when segment p1-p2 properly crosses segment q1-q2."""
    d1 = _side(*q1, *q2, *p1)
    d2 = _side(*q1, *q2, *p2)
    d3 = _side(*p1, *p2, *q1)
    d4 = _side(*p1, *p2, *q2)
    return d1 * d2 < 0 and d3 * d4 < 0


def angle_diff(from_angle, to_angle):
    """Signed shortest rotation from one angle to another, in (-pi, pi]."""
    diff = (to_angle - from_angle + math.pi) % math.tau - math.pi
    return math.pi if diff == -math.pi else diff


def chaikin_closed(points, passes):
    """Smooth a closed polygon by corner cutting (a quadratic B-spline)."""
    pts = list(points)
    for _ in range(passes):
        cut = []
        for i, (ax, ay) in enumerate(pts):
            bx, by = pts[(i + 1) % len(pts)]
            cut.append((0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by))
            cut.append((0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by))
        pts = cut
    return pts


def resample_closed(points, spacing):
    """Return evenly spaced points (about ``spacing`` apart) along a closed polyline."""
    n = len(points)
    lengths = [math.dist(points[i], points[(i + 1) % n]) for i in range(n)]
    total = sum(lengths)
    count = max(3, round(total / spacing))
    step = total / count
    out = []
    seg, walked = 0, 0.0
    for k in range(count):
        target = k * step
        while walked + lengths[seg] < target:
            walked += lengths[seg]
            seg += 1
        t = (target - walked) / lengths[seg] if lengths[seg] else 0.0
        ax, ay = points[seg]
        bx, by = points[(seg + 1) % n]
        out.append((ax + (bx - ax) * t, ay + (by - ay) * t))
    return out


def circumradius(a, b, c):
    """Radius of the circle through three points (inf when collinear)."""
    ab, bc, ca = math.dist(a, b), math.dist(b, c), math.dist(c, a)
    area2 = abs(_side(*a, *b, *c))
    return math.inf if area2 < 1e-9 else ab * bc * ca / (2 * area2)
