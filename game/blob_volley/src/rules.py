"""Pure scoring and touch-limit rules for Blob Volley."""

from blob_volley.src.config import (
    MAX_TOUCHES,
    SCORE_CAP,
    TARGET_SCORE,
    WIN_BY,
)


def other_side(side):
    return 1 - side


def add_point(scores, side):
    """Return new ``(left, right)`` scores with a point for ``side``."""
    return tuple(s + 1 if i == side else s for i, s in enumerate(scores))


def match_winner(scores):
    """Return the winning side, or None while the match is still running.

    First to ``TARGET_SCORE`` winning by ``WIN_BY``; the ``SCORE_CAP`` ends
    the match outright so long deuces cannot go on forever.
    """
    for side in (0, 1):
        mine, theirs = scores[side], scores[other_side(side)]
        if mine >= SCORE_CAP:
            return side
        if mine >= TARGET_SCORE and mine - theirs >= WIN_BY:
            return side
    return None


def next_server(point_winner):
    """The side that lost the point serves next."""
    return other_side(point_winner)


def register_touch(touches, side):
    """Count a touch for ``side`` and reset the other side's streak."""
    return tuple(t + 1 if i == side else 0 for i, t in enumerate(touches))


def is_fault(touches, side):
    return touches[side] > MAX_TOUCHES
