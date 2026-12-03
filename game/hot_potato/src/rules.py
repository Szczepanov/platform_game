"""Pure match rules: pops give every *other* player a point."""

from hot_potato.src.config import MATCH_POPS


def apply_pop(points, loser):
    """Everyone except the bomb holder at the pop scores a point."""
    return tuple(p if i == loser else p + 1 for i, p in enumerate(points))


def match_finished(pops):
    return pops >= MATCH_POPS


def match_winners(points):
    """Indices sharing the top score. More than one means a draw."""
    top = max(points)
    return tuple(i for i, p in enumerate(points) if p == top)


def is_draw(points):
    return len(match_winners(points)) > 1
