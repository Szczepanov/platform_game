"""Arc-length progress, ghost finishers, ranking by arc and the speed retune."""

import math
import random

import pytest

from turbo_track.src import items
from turbo_track.src.geometry import circumradius
from turbo_track.src.kart import Controls
from turbo_track.src.progress import init_progress
from turbo_track.src.race import Race
from turbo_track.src.ranking import standings
from turbo_track.src.settings import (
    ARC_MAX_STEP,
    BALL_RADIUS,
    BALL_SPEED,
    CHECKPOINTS,
    CRUISE_SPEED,
    FIXED_DT,
    KART_RADIUS,
    PLAY_BOTTOM,
    PLAY_RIGHT,
    PLAY_TOP,
    TURBO_SPEED,
    TURN_RATE,
)
from turbo_track.src.tracks import SPECS, build_track

TRACK_IDS = range(len(SPECS))


def make_race(index=0, humans=0, seed=1, **kw):
    kw.setdefault("countdown", 0)
    return Race(build_track(index), humans, random.Random(seed), **kw)


def drive_arc(race, kart, s_from, s_to, lateral=0.0, step=3.0):
    track = race.track
    count = max(1, int(abs(s_to - s_from) / step))
    for i in range(count + 1):
        kart.prev = (kart.x, kart.y)
        kart.x, kart.y = track.offset_point(
            s_from + (s_to - s_from) * i / count, lateral
        )
        race.update_gates()


def drive_through_gate(race, kart, n, lateral=0.0):
    drive_arc(race, kart, kart.arc, race.track.gate_arc(n) + 4, lateral)


def finish(race, kart):
    drive_through_gate(race, kart, CHECKPOINTS * race.laps)
    assert kart.finished


# --- fix 1: arc progress -----------------------------------------------------


def roomy_side(track, s, wide):
    """+1 or -1: the side of the road at arc ``s`` with room for a ``wide`` swerve."""
    for sign in (1, -1):
        x, y = track.offset_point(s, sign * wide)
        if 12 <= x <= PLAY_RIGHT - 12 and PLAY_TOP + 12 <= y <= PLAY_BOTTOM - 12:
            return sign
    return 0


@pytest.mark.parametrize("index", TRACK_IDS)
@pytest.mark.parametrize("wide", (70, 100))
def test_running_wide_on_the_grass_past_every_checkpoint_still_counts(index, wide):
    race = make_race(index)
    kart = race.karts[0]
    track = race.track
    drive_through_gate(race, kart, 0)  # honest start
    swerves = {n: roomy_side(track, track.gate_arc(n), wide) for n in range(9)}
    s, end = kart.arc, track.gate_arc(CHECKPOINTS + 1) + 4
    wide_gates = 0
    while s < end:
        s += 3.0
        n = round(s / (track.length / CHECKPOINTS))
        near = max(0.0, 1.0 - abs(s - track.gate_arc(n)) / 40.0)
        lateral = swerves.get(n, 0) * wide * near
        wide_gates += abs(lateral) >= wide - 1
        kart.prev = (kart.x, kart.y)
        kart.x, kart.y = track.offset_point(s, lateral)
        race.update_gates()
    assert wide_gates >= 2  # the swerve really passed gates beyond the old reach
    assert kart.gates_done == CHECKPOINTS + 2


def test_a_jump_to_a_parallel_section_gives_no_credit():
    race = make_race(2)  # Twisty Gorge: straights run side by side
    kart = race.karts[0]
    track = race.track
    drive_through_gate(race, kart, 0)
    before = kart.arc
    x, y = track.point_at(before)
    far = [
        s
        for s in range(0, int(track.length), 6)
        if math.dist(track.point_at(s), (x, y)) < 160
        and abs((s - before + track.length / 2) % track.length - track.length / 2) > 250
    ]
    assert far, "Twisty Gorge has sections close to each other"
    other = min(far, key=lambda s: math.dist(track.point_at(s), (x, y)))
    gap = abs((other - before + track.length / 2) % track.length - track.length / 2)
    kart.prev = (kart.x, kart.y)
    kart.x, kart.y = track.point_at(other)
    race.update_gates()
    assert abs(kart.arc - before) <= ARC_MAX_STEP
    drive_arc(race, kart, other, other + 200)  # keeps driving on the other section
    assert abs(kart.arc - before) < gap
    assert kart.gates_done == 1


def test_a_teleport_ahead_is_ignored():
    race = make_race()
    kart = race.karts[0]
    drive_through_gate(race, kart, 0)
    before = kart.arc
    kart.prev = (kart.x, kart.y)
    kart.x, kart.y = race.track.point_at(before + race.track.length / 3)
    race.update_gates()
    assert kart.arc == before and kart.gates_done == 1


def test_finish_time_ties_break_by_progress_past_the_line():
    race = make_race()
    a, b = race.karts[:2]
    race.time = 30.0
    finish(race, a)
    drive_arc(race, b, b.arc, race.track.length * race.laps - 30)
    race.time = 30.0  # same frame
    drive_arc(race, b, b.arc, race.track.length * race.laps + 20)
    assert a.finish_time == b.finish_time == 30.0
    assert b.arc > a.arc
    assert standings(race.karts, race.track)[0] is b


# --- fix 2: finished karts are ghosts ------------------------------------------


def test_finished_karts_cannot_use_items_or_take_crates_and_lose_their_item():
    race = make_race()
    kart = race.karts[0]
    kart.item = items.BALL
    finish(race, kart)
    assert kart.item is None
    kart.item = items.OIL
    race._drive(kart, Controls(use_item=True), FIXED_DT)
    assert kart.item == items.OIL and not race.oils
    kart.item = None
    crate = race.crates[0]
    kart.x, kart.y = crate.x, crate.y
    race._update_pickups(FIXED_DT)
    assert kart.item is None and crate.available


def test_finished_karts_do_not_bump_racers():
    race = make_race()
    ghost, racer = race.karts[:2]
    finish(race, ghost)
    for k in race.karts[2:]:
        k.x, k.y = 500 + 90 * k.index, 300
    ghost.x, ghost.y, racer.x, racer.y = 300.0, 300.0, 305.0, 300.0
    race._collide_karts()
    assert (racer.x, racer.y) == (305.0, 300.0)
    assert (ghost.x, ghost.y) == (300.0, 300.0)


# --- fix 3: ranking by arc --------------------------------------------------------


def test_rank_uses_arc_progress_not_straight_line_to_the_next_gate():
    track = build_track(2)
    race = make_race(2)
    a, b = race.karts[:2]
    n = 4
    g = track.gate_arc(n)
    next_gate = track.gates[(n + 1) % CHECKPOINTS].centre
    pairs = [
        (s1, s2)
        for s1 in range(0, 200, 4)
        for s2 in range(s1 + 20, 200, 4)
        if math.dist(track.point_at(g + s2), next_gate)
        > math.dist(track.point_at(g + s1), next_gate) + 5
    ]
    assert pairs, "Twisty Gorge has a hairpin where straight-line order is wrong"
    s1, s2 = pairs[0]
    for kart, s in ((a, s1), (b, s2)):
        kart.x, kart.y = track.point_at(g + s)
        init_progress(kart, track)
        kart.gates_done = n + 1
    assert standings(race.karts, track)[0] is b  # further along, though further away


# --- fix 4: retune safety -------------------------------------------------------


@pytest.mark.parametrize("index", TRACK_IDS)
def test_cruise_turning_circle_fits_the_tightest_corner(index):
    track = build_track(index)
    n, p = track.count, track.points
    tightest = min(circumradius(p[i - 1], p[i], p[(i + 1) % n]) for i in range(n))
    assert CRUISE_SPEED / TURN_RATE < tightest


def test_ball_and_kart_steps_cannot_tunnel():
    ball_step = BALL_SPEED * FIXED_DT
    kart_step = TURBO_SPEED * FIXED_DT
    assert ball_step + kart_step < 2 * (KART_RADIUS + BALL_RADIUS)  # head-on closing
    assert ball_step < build_track(0).half_width  # can't hop over the road edge
