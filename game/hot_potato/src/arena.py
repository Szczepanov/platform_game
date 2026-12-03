"""Arena geometry: walls, obstacles and circle push-out. Pure functions."""

import math
from dataclasses import dataclass

from hot_potato.src.config import (
    ARENA_BOTTOM,
    ARENA_LEFT,
    ARENA_RIGHT,
    ARENA_TOP,
)


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h


OBSTACLES = (
    Box(360, 280, 80, 100),  # centre block
    Box(170, 190, 110, 24),
    Box(520, 190, 110, 24),
    Box(170, 450, 110, 24),
    Box(520, 450, 110, 24),
)
SPAWNS = ((110.0, 330.0), (690.0, 330.0), (400.0, 520.0))


def push_out_of_box(x, y, radius, box):
    """Move a circle so it no longer overlaps ``box``."""
    nearest_x = min(max(x, box.x), box.right)
    nearest_y = min(max(y, box.y), box.bottom)
    dx, dy = x - nearest_x, y - nearest_y
    dist = math.hypot(dx, dy)
    if dist >= radius:
        return x, y
    if dist > 1e-6:
        scale = radius / dist
        return nearest_x + dx * scale, nearest_y + dy * scale
    # Centre is inside the box: leave through the closest face.
    exits = (
        (x - box.x, -1, 0),
        (box.right - x, 1, 0),
        (y - box.y, 0, -1),
        (box.bottom - y, 0, 1),
    )
    depth, nx, ny = min(exits)
    return x + nx * (depth + radius), y + ny * (depth + radius)


def clamp_to_arena(x, y, radius):
    return (
        min(max(x, ARENA_LEFT + radius), ARENA_RIGHT - radius),
        min(max(y, ARENA_TOP + radius), ARENA_BOTTOM - radius),
    )


def resolve_static(x, y, radius, obstacles=OBSTACLES):
    """Keep a circle inside the arena and out of every obstacle."""
    x, y = clamp_to_arena(x, y, radius)
    for box in obstacles:
        x, y = push_out_of_box(x, y, radius, box)
    return clamp_to_arena(x, y, radius)


def is_blocked(x, y, radius, obstacles=OBSTACLES):
    """True if a circle at (x, y) would not fit there."""
    return resolve_static(x, y, radius, obstacles) != (x, y)
