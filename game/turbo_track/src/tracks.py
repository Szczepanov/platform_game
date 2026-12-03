"""The three hand-designed layouts and the random picker.

Control polygons are smoothed into the centreline; the first edge listed is the
start/finish straight. All coordinates keep the 80 px road fully on screen.
"""

from functools import lru_cache

from turbo_track.src.track import Track, TrackSpec

OVAL = TrackSpec(
    name="Sunny Oval",
    control=(
        (160, 500),
        (640, 500),
        (735, 440),
        (735, 200),
        (640, 110),
        (160, 110),
        (65, 200),
        (65, 440),
    ),
    start_edge=0,
    mud=((0.3, 0.45, 15), (0.78, -0.45, 15)),
    boost=((0.12, 0.0, 14), (0.55, 0.0, 14)),
)

KIDNEY = TrackSpec(
    name="Kidney Bay",
    control=(
        (190, 520),
        (580, 520),
        (720, 470),
        (745, 340),
        (700, 190),
        (610, 105),
        (520, 120),
        (440, 200),
        (360, 120),
        (270, 105),
        (120, 140),
        (60, 280),
        (70, 430),
        (110, 500),
    ),
    start_edge=0,
    mud=((0.35, -0.4, 15), (0.8, 0.4, 15)),
    boost=((0.2, 0.0, 14), (0.62, 0.0, 14)),
)

TWISTY = TrackSpec(
    name="Twisty Gorge",
    control=(
        (140, 530),
        (640, 530),
        (740, 520),
        (740, 400),
        (640, 400),
        (310, 400),
        (230, 395),
        (230, 275),
        (310, 270),
        (640, 270),
        (740, 265),
        (740, 150),
        (640, 140),
        (160, 140),
        (65, 150),
        (65, 290),
        (65, 430),
        (65, 520),
    ),
    start_edge=0,
    mud=((0.3, 0.4, 15), (0.52, -0.4, 15), (0.88, 0.4, 15)),
    boost=((0.12, 0.0, 14), (0.42, 0.0, 14), (0.68, 0.0, 14)),
)

SPECS = (OVAL, KIDNEY, TWISTY)


@lru_cache(maxsize=None)
def build_track(index):
    """Build (and cache) the track for ``SPECS[index]``."""
    return Track(SPECS[index])


def all_tracks():
    return tuple(build_track(i) for i in range(len(SPECS)))


def pick_track(rng, last=None):
    """Random track, avoiding an immediate repeat of ``last`` (an index)."""
    choices = [i for i in range(len(SPECS)) if i != last] or list(range(len(SPECS)))
    return rng.choice(choices)
