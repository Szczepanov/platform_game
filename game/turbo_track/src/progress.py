"""Arc-length race progress: how far along the lap a kart really has driven."""

import math

from turbo_track.src.settings import ARC_CREEP, ARC_MAX_STEP


def _wrap(delta, length):
    """Shortest signed difference on a loop of ``length``."""
    return (delta + length / 2) % length - length / 2


def init_progress(kart, track):
    """Start tracking ``kart`` from where it stands (behind the line is negative)."""
    _, _, _, s = track.closest_point(kart.x, kart.y)
    kart.arc_s = s
    kart.seg = track.index_at(s)
    kart.arc = _wrap(s, track.length)


def update_progress(kart, track):
    """Advance the kart's unwrapped arc position by its latest movement.

    The projection follows a per-kart segment hint, so a kart on the grass keeps
    its credit however far from the road it goes. A sudden big change of arc (a
    cut or teleport to a distant section) is not believed until the kart has
    really driven at least that far since the last trusted position.
    """
    kart.driven += min(math.dist(kart.prev, (kart.x, kart.y)), ARC_CREEP)
    _, s = track.project(kart.x, kart.y, kart.seg, rescan=False)
    delta = _wrap(s - kart.arc_s, track.length)
    if abs(delta) > ARC_MAX_STEP and abs(delta) > kart.driven:
        return
    kart.driven = 0.0
    kart.arc += delta
    kart.arc_s = s
    kart.seg = track.index_at(s)
