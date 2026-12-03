import math
import random

import pygame
import pytest

from turbo_track import turbo_track_game
from turbo_track.src import game as game_module
from turbo_track.src import items
from turbo_track.src.ai import BotBrain
from turbo_track.src.game import clamp_players, collect_inputs, human_controls
from turbo_track.src.geometry import (
    angle_diff,
    chaikin_closed,
    circumradius,
    resample_closed,
    segments_cross,
)
from turbo_track.src.kart import IDLE, Controls, Surface, hit_kart, step_kart
from turbo_track.src.race import Race, build_karts, push_apart
from turbo_track.src.ranking import laps_completed, result_rows, standings
from turbo_track.src.settings import (
    BALL_GRACE,
    BALL_MAX_BOUNCES,
    CHECKPOINTS,
    COUNTDOWN_SECONDS,
    CRATE_RESPAWN,
    CRUISE_SPEED,
    FIXED_DT,
    GRASS_SPEED,
    GRID_SIZE,
    INVULN_AFTER_SPIN,
    KART_RADIUS,
    OIL_GRACE,
    PLAY_BOTTOM,
    PLAY_LEFT,
    PLAY_RIGHT,
    PLAY_TOP,
    RACE_TIME_CAP,
    SPIN_SPEED,
    SPIN_TIME,
    TURBO_SPEED,
    TURBO_TIME,
)
from turbo_track.src.tracks import SPECS, all_tracks, build_track, pick_track
from utils.constants import FOUR_KEY_CONTROLS, PLAYER_COLORS

TRACK_IDS = range(len(SPECS))
ESC = pygame.K_ESCAPE


def make_race(index=0, humans=0, seed=1, **kw):
    kw.setdefault("countdown", 0)
    return Race(build_track(index), humans, random.Random(seed), **kw)


def place(kart, x, y, heading=0.0, speed=0.0):
    kart.x, kart.y, kart.heading, kart.speed = x, y, heading, speed
    kart.prev = (x, y)


def park_others(race, keep):
    """Move every kart except ``keep`` to the oval's far top straight."""
    for i, kart in enumerate(k for k in race.karts if k.index not in keep):
        place(kart, 200 + i * 130, 110, 0.0)


def drive_arc(race, kart, s_from, s_to, lateral=0.0, step=3.0):
    """Move ``kart`` along the road, ``lateral`` px off the centreline, in steps."""
    track = race.track
    count = max(1, int(abs(s_to - s_from) / step))
    for i in range(count + 1):
        kart.prev = (kart.x, kart.y)
        kart.x, kart.y = track.offset_point(
            s_from + (s_to - s_from) * i / count, lateral
        )
        race.update_gates()


def drive_through_gate(race, kart, n):
    """Honestly drive from where the kart is to just past gate number ``n``."""
    drive_arc(race, kart, kart.arc, race.track.gate_arc(n) + 4)


def run_laps_in_order(race, kart, laps):
    drive_through_gate(race, kart, CHECKPOINTS * laps)


def sim_bots(race, seed=1, limit=None, idle=()):
    rng = random.Random(seed)
    brains = {k.index: BotBrain(race.track, rng) for k in race.karts}
    steps = int((limit or race.time_cap + 5) / FIXED_DT)
    for _ in range(steps):
        if race.over:
            break
        inputs = {
            k.index: brains[k.index].decide(k, [o for o in race.karts if o is not k])
            for k in race.karts
            if k.index not in idle
        }
        race.step(inputs)


# --- geometry -------------------------------------------------------------


def test_angle_diff_wraps_and_segments_cross():
    assert angle_diff(math.radians(350), math.radians(10)) == pytest.approx(
        math.radians(20)
    )
    assert segments_cross((0, 0), (2, 2), (0, 2), (2, 0))
    assert not segments_cross((0, 0), (1, 1), (0, 2), (2, 0))


def test_chaikin_and_resample_keep_a_closed_loop():
    square = [(0, 0), (100, 0), (100, 100), (0, 100)]
    smooth = resample_closed(chaikin_closed(square, 3), 10)
    gaps = [math.dist(smooth[i - 1], smooth[i]) for i in range(len(smooth))]
    assert max(gaps) < 12
    assert circumradius((0, 0), (1, 0), (2, 0)) == math.inf


# --- tracks -----------------------------------------------------------------


@pytest.mark.parametrize("index", TRACK_IDS)
def test_track_is_a_closed_loop_fully_on_screen(index):
    track = build_track(index)
    hw = track.half_width
    for x, y in track.points:
        assert PLAY_LEFT + hw <= x <= PLAY_RIGHT - hw
        assert PLAY_TOP + hw <= y <= PLAY_BOTTOM - hw
    closing = math.dist(track.points[-1], track.points[0])
    assert closing < 2 * max(math.dist(track.points[0], track.points[1]), 1)
    assert track.length == pytest.approx(track.cum[-1])
    for x, y in track.points:
        assert track.on_track(x, y)
    assert not track.on_track(0, PLAY_TOP + 1)


@pytest.mark.parametrize("index", TRACK_IDS)
def test_track_turns_are_drivable_and_never_touch_themselves(index):
    track = build_track(index)
    n, pts = track.count, track.points
    radii = [circumradius(pts[i - 1], pts[i], pts[(i + 1) % n]) for i in range(n)]
    assert min(radii) >= 35
    for i in range(n):
        for j in range(i + 1, n):
            arc = min(
                track.cum[j] - track.cum[i], track.length - track.cum[j] + track.cum[i]
            )
            if arc > 4 * track.width:
                assert math.dist(pts[i], pts[j]) > 1.4 * track.width


@pytest.mark.parametrize("index", TRACK_IDS)
def test_start_grid_is_on_track_and_aligned(index):
    track = build_track(index)
    slots = track.grid_slots()
    assert len(slots) == GRID_SIZE
    for x, y, heading in slots:
        assert track.on_track(x, y)
        assert angle_diff(heading, track.tangent_at(0)) == pytest.approx(0, abs=0.05)
    for i, a in enumerate(slots):
        for b in slots[i + 1 :]:
            assert math.dist(a[:2], b[:2]) > 2 * KART_RADIUS + 4
    # the grid sits behind the start line (gate 0), not past it
    gate = track.gates[0]
    for x, y, _ in slots:
        ahead = (x - gate.centre[0]) * math.cos(gate.angle) + (
            y - gate.centre[1]
        ) * math.sin(gate.angle)
        assert ahead < 0


@pytest.mark.parametrize("index", TRACK_IDS)
def test_checkpoints_are_ordered_along_the_lap(index):
    track = build_track(index)
    assert len(track.gates) == CHECKPOINTS
    arcs = [track.closest_point(*g.centre)[3] for g in track.gates]
    assert arcs[0] == pytest.approx(0, abs=1) or arcs[0] == pytest.approx(
        track.length, abs=1
    )
    assert arcs[1:] == sorted(arcs[1:])
    assert all(0 < a < track.length for a in arcs[1:])


@pytest.mark.parametrize("index", TRACK_IDS)
def test_crates_and_hazards_sit_on_the_road(index):
    track = build_track(index)
    assert track.crates
    for spot in (*track.crates, *track.mud, *track.boost):
        assert track.on_track(spot.x, spot.y)
    assert track.mud and track.boost


def test_there_are_three_layouts_and_picker_avoids_repeats():
    assert len(all_tracks()) == 3
    rng = random.Random(0)
    picks = {pick_track(rng, 1) for _ in range(40)}
    assert picks == {0, 2}
    assert {pick_track(rng) for _ in range(60)} == {0, 1, 2}


# --- checkpoints and laps -------------------------------------------------


def test_laps_count_when_every_checkpoint_is_passed_in_order():
    race = make_race()
    kart = race.karts[0]
    drive_through_gate(race, kart, 0)
    assert kart.gates_done == 1
    assert laps_completed(kart, race.track, race.laps) == 0
    drive_through_gate(race, kart, CHECKPOINTS - 1)
    assert kart.gates_done == CHECKPOINTS
    assert laps_completed(kart, race.track, race.laps) == 0
    drive_through_gate(race, kart, CHECKPOINTS)
    assert laps_completed(kart, race.track, race.laps) == 1
    assert not kart.finished


def test_skipping_checkpoints_gives_no_lap_credit():
    race = make_race()
    kart = race.karts[0]
    track = race.track
    drive_through_gate(race, kart, 0)
    # appear beside gate 2 and drive a little: gate 1 was never passed
    drive_arc(race, kart, track.gate_arc(2) - 20, track.gate_arc(2) + 60)
    assert kart.gates_done == 1
    assert kart.arc < track.gate_arc(1)
    assert laps_completed(kart, race.track, race.laps) == 0


def test_gates_must_be_crossed_in_order_from_the_start():
    race = make_race()
    kart = race.karts[0]
    track = race.track
    drive_arc(race, kart, track.gate_arc(3) - 20, track.gate_arc(3) + 20)
    assert kart.gates_done == 0
    drive_through_gate(race, kart, 0)
    drive_arc(race, kart, track.gate_arc(2) - 20, track.gate_arc(2) + 20)
    assert kart.gates_done == 1
    drive_through_gate(race, kart, 1)
    assert kart.gates_done == 2


def test_driving_a_gate_backwards_does_not_count():
    race = make_race()
    kart = race.karts[0]
    drive_arc(race, kart, -20, -60)
    assert kart.gates_done == 0
    drive_through_gate(race, kart, 0)
    assert kart.gates_done == 1
    drive_arc(race, kart, kart.arc, -30)  # back over the line, then forward again
    drive_arc(race, kart, -30, 4)
    assert kart.gates_done == 1
    assert laps_completed(kart, race.track, race.laps) == 0


def test_finishing_all_laps_records_time_once():
    race = make_race(laps=3)
    kart = race.karts[0]
    race.time = 42.0
    run_laps_in_order(race, kart, 3)
    assert kart.finished and kart.finish_time == 42.0
    race.time = 50.0
    drive_arc(race, kart, kart.arc, kart.arc + 200)
    assert kart.finish_time == 42.0
    assert laps_completed(kart, race.track, race.laps) == 3


# --- surfaces and physics --------------------------------------------------


def test_cruise_speed_on_road_and_strong_slowdown_on_grass():
    road, grass = make_race().karts[:2]
    for _ in range(120):
        step_kart(road, IDLE, Surface(on_track=True), FIXED_DT)
        step_kart(grass, IDLE, Surface(on_track=False), FIXED_DT)
    assert road.speed == pytest.approx(CRUISE_SPEED)
    assert grass.speed == pytest.approx(GRASS_SPEED)
    assert grass.speed < road.speed / 2


def test_race_detects_off_track_and_slows_the_kart():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 400, 300, 0.0, CRUISE_SPEED)  # inside the oval, on grass
    for _ in range(60):
        race.step({})
    assert not kart.on_track
    assert kart.speed == pytest.approx(GRASS_SPEED)


def test_mud_slows_and_boost_strip_speeds_up():
    race = make_race()
    mud, boost = race.track.mud[0], race.track.boost[0]
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, mud.x, mud.y, 0.0, CRUISE_SPEED)
    race.step({})
    assert race._surface(kart).mud
    for _ in range(40):
        step_kart(kart, IDLE, Surface(mud=True), FIXED_DT)
    assert kart.speed < CRUISE_SPEED * 0.6
    place(kart, boost.x, boost.y, 0.0, CRUISE_SPEED)
    race.step({})
    for _ in range(30):
        step_kart(kart, IDLE, Surface(), FIXED_DT)
    assert kart.speed > CRUISE_SPEED * 1.3


def test_steering_and_brake():
    kart = make_race().karts[0]
    place(kart, 300, 500, 0.0, CRUISE_SPEED)
    step_kart(kart, Controls(steer=1), Surface(), FIXED_DT)
    assert kart.heading > 0
    step_kart(kart, Controls(steer=-1), Surface(), FIXED_DT)
    step_kart(kart, Controls(steer=-1), Surface(), FIXED_DT)
    assert kart.heading < 0
    for _ in range(60):
        step_kart(kart, Controls(brake=True), Surface(), FIXED_DT)
    assert kart.speed < CRUISE_SPEED * 0.6


def test_karts_are_kept_on_screen():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 5, 300, math.pi, CRUISE_SPEED)
    for _ in range(60):
        race.step({})
    assert kart.x >= PLAY_LEFT + KART_RADIUS - 1e-6


def test_overlapping_karts_are_pushed_apart():
    a, b = make_race().karts[:2]
    place(a, 300, 500)
    place(b, 305, 500)
    push_apart(a, b)
    assert math.dist((a.x, a.y), (b.x, b.y)) == pytest.approx(2 * KART_RADIUS)
    assert a.x < b.x
    place(a, 300, 500)
    place(b, 300, 500)  # exactly stacked must not blow up
    push_apart(a, b)
    assert math.dist((a.x, a.y), (b.x, b.y)) == pytest.approx(2 * KART_RADIUS)


# --- items -----------------------------------------------------------------


def test_turbo_gives_a_timed_speed_burst():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 250, 500, 0.0, CRUISE_SPEED)
    kart.item = items.TURBO
    race.step({0: Controls(use_item=True)})
    assert kart.item is None and kart.turbo_timer > 0
    for _ in range(int(0.7 / FIXED_DT)):
        race.step({0: IDLE})
    assert kart.speed == pytest.approx(TURBO_SPEED)
    for _ in range(int((TURBO_TIME + 0.5) / FIXED_DT)):
        race.step({0: Controls(steer=0)})
    assert kart.turbo_timer == 0
    assert kart.speed < TURBO_SPEED


def test_item_is_only_used_on_the_press_edge():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 250, 500)
    kart.item = items.OIL
    race.step({0: IDLE})
    assert kart.item == items.OIL and not race.oils
    race.step({0: Controls(use_item=True)})
    assert kart.item is None and len(race.oils) == 1
    race.step({0: Controls(use_item=True)})  # nothing held: nothing happens
    assert len(race.oils) == 1


def test_oil_spins_out_a_driver_and_is_consumed():
    race = make_race()
    dropper, victim = race.karts[:2]
    park_others(race, {0, 1})
    place(dropper, 300, 500, 0.0, CRUISE_SPEED)
    dropper.item = items.OIL
    race.step({0: Controls(use_item=True)})
    oil = race.oils[0]
    assert oil.x < dropper.x
    place(victim, oil.x, oil.y, 0.0, CRUISE_SPEED)
    angle = victim.spin_angle
    race.step({1: IDLE})
    assert victim.spinning and victim.spin_timer > 0
    assert not race.oils
    for _ in range(10):
        race.step({1: IDLE})
    assert victim.spin_angle > angle + 1
    assert victim.speed < CRUISE_SPEED * 0.5
    assert victim.speed >= SPIN_SPEED - 1e-6


def test_oil_ignores_its_dropper_only_during_the_grace_period():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 300, 500)
    oil = items.Oil(300, 500, owner=0)
    race.oils.append(oil)
    race.step({})
    assert not kart.spinning and race.oils
    oil.age = OIL_GRACE + 0.1
    race.step({})
    assert kart.spinning and not race.oils


def test_ball_bounces_twice_then_disappears():
    track = build_track(0)
    ball = items.Ball(385, 500, 0.0, 300.0, owner=0)
    seen = []
    for _ in range(600):
        items.step_ball(ball, track, FIXED_DT)
        seen.append((ball.bounces, ball.alive))
        if not ball.alive:
            break
    assert (BALL_MAX_BOUNCES, True) in seen
    assert not ball.alive and ball.bounces == BALL_MAX_BOUNCES + 1
    assert all(abs(v) > 0 for v in (ball.vx, ball.vy))


def test_ball_reflects_off_the_edge_and_has_a_lifetime():
    track = build_track(0)
    ball = items.Ball(385, 535, 0.0, 300.0, owner=0)
    items.step_ball(ball, track, FIXED_DT)
    items.step_ball(ball, track, FIXED_DT)
    assert ball.bounces == 1 and ball.vy < 0
    slow = items.Ball(385, 500, 1.0, 0.0, owner=0)
    for _ in range(300):
        items.step_ball(slow, track, FIXED_DT)
    assert not slow.alive


def test_fired_ball_hits_a_kart_ahead_and_spins_it_out():
    race = make_race()
    shooter, target = race.karts[:2]
    park_others(race, {0, 1})
    place(shooter, 220, 500, 0.0)
    place(target, 420, 500, 0.0)
    shooter.item = items.BALL
    race.step({0: Controls(use_item=True)})
    assert len(race.balls) == 1
    for _ in range(90):
        race.step({})
        if target.spinning:
            break
    assert target.spinning
    assert not race.balls
    assert not shooter.spinning


def test_shooter_is_immune_to_its_own_ball_briefly():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 300, 500)
    ball = items.Ball(300, 500, 100.0, 0.0, owner=0)
    assert not items.ball_touches(ball, kart)
    ball.age = BALL_GRACE + 0.1
    assert items.ball_touches(ball, kart)


def test_shield_blocks_exactly_one_hit():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 300, 500)
    kart.shield = True
    race.oils.append(items.Oil(300, 500, owner=3, age=5))
    race.step({})
    assert not kart.spinning and not kart.shield and not race.oils
    kart.invuln = 0.0
    race.balls.append(items.Ball(300, 500, 10.0, 0.0, owner=3, age=1))
    race.step({})
    assert kart.spinning and not race.balls


def test_shield_item_makes_a_shield():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 300, 500)
    kart.item = items.SHIELD
    race.step({0: Controls(use_item=True)})
    assert kart.shield and kart.item is None


def test_spin_out_grants_invulnerability_against_chain_stuns():
    kart = make_race().karts[0]
    assert hit_kart(kart) == "spin"
    assert kart.invuln == pytest.approx(SPIN_TIME + INVULN_AFTER_SPIN)
    assert hit_kart(kart) == "ignored"
    kart.spin_timer = 0.0
    assert hit_kart(kart) == "ignored"  # still protected after the spin ends
    kart.invuln = 0.0
    assert hit_kart(kart) == "spin"


def test_invulnerable_kart_does_not_consume_oil():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 300, 500)
    kart.invuln = 1.0
    race.oils.append(items.Oil(300, 500, owner=3, age=5))
    race.step({})
    assert len(race.oils) == 1 and not kart.spinning


def test_spinning_kart_cannot_steer_or_use_items():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    place(kart, 300, 500, 0.0, CRUISE_SPEED)
    hit_kart(kart)
    kart.item = items.TURBO
    heading = kart.heading
    race.step({0: Controls(steer=1, use_item=True)})
    assert kart.heading == heading and kart.item == items.TURBO


def test_crates_respawn_and_a_kart_holds_one_item():
    race = make_race()
    kart = race.karts[0]
    park_others(race, {0})
    crate = race.crates[0]
    place(kart, crate.x, crate.y)
    race.step({})
    assert kart.item in items.ITEM_NAMES
    assert not crate.available
    held = kart.item
    other = race.crates[1]
    place(kart, other.x, other.y)
    race.step({})
    assert kart.item == held and other.available
    for _ in range(int((CRATE_RESPAWN + 0.5) / FIXED_DT)):
        race.step({})
    assert crate.available


# --- catch-up and ranking ---------------------------------------------------


def test_catch_up_weights_favour_trailing_karts_for_attack_and_boost_items():
    lead, last = items.item_weights(0, 4), items.item_weights(3, 4)
    for name in (items.TURBO, items.BALL, items.SHIELD):
        assert last[name] > lead[name]
    assert lead[items.OIL] > last[items.OIL]
    assert items.item_weights(0, 1) == lead


def test_rolled_items_follow_the_weights():
    rng = random.Random(7)

    def counts(rank):
        rolls = [items.roll_item(rank, 4, rng) for _ in range(4000)]
        return {n: rolls.count(n) for n in items.ITEM_NAMES}

    leader, back = counts(0), counts(3)
    assert back[items.TURBO] > leader[items.TURBO]
    assert back[items.BALL] > leader[items.BALL]
    assert leader[items.OIL] > back[items.OIL]
    assert all(v > 0 for v in leader.values())


def test_unfinished_karts_are_ranked_by_progress():
    race = make_race()
    a, b, c, d = race.karts
    track = race.track
    a.gates_done, b.gates_done, c.gates_done, d.gates_done = 5, 5, 9, 2
    a.arc, b.arc = track.gate_arc(5) - 80, track.gate_arc(5) - 20
    c.arc, d.arc = track.gate_arc(9), track.gate_arc(2)
    order = standings(race.karts, track)
    assert [k.index for k in order] == [2, 1, 0, 3]


def test_finished_karts_rank_ahead_in_finishing_order():
    race = make_race()
    a, b, c, d = race.karts
    c.gates_done, d.gates_done = 20, 24
    a.finish_time, b.finish_time = 60.0, 55.0
    assert [k.index for k in standings(race.karts, race.track)] == [1, 0, 3, 2]


def test_result_rows_show_times_for_finishers_and_progress_for_others():
    race = make_race()
    race.karts[0].finish_time = 61.5
    rows = result_rows(race)
    assert rows[0][0] == race.karts[0].label and rows[0][2] == 61.5
    assert rows[1][2] is None and "laps" in rows[1][3]


# --- race flow --------------------------------------------------------------


def test_build_karts_labels_colours_and_grid():
    race = make_race(humans=2)
    labels = [k.label for k in race.karts]
    assert labels == ["P1", "P2", "BOT 1", "BOT 2"]
    assert [k.is_bot for k in race.karts] == [False, False, True, True]
    assert [k.color for k in race.karts[:2]] == list(PLAYER_COLORS[:2])
    bot_colors = {k.color for k in race.karts[2:]}
    assert len(bot_colors) == 2 and not bot_colors & set(PLAYER_COLORS)
    for kart in race.karts:
        assert race.track.on_track(kart.x, kart.y)
    assert len(build_karts(race.track, 3, random.Random(1))) == GRID_SIZE


def test_countdown_freezes_the_race_then_releases_it():
    race = make_race(countdown=COUNTDOWN_SECONDS)
    start = [(k.x, k.y) for k in race.karts]
    for _ in range(int(COUNTDOWN_SECONDS / FIXED_DT) - 5):
        race.step({})
    assert [(k.x, k.y) for k in race.karts] == start and race.time == 0
    for _ in range(20):
        race.step({})
    assert race.time > 0 and race.karts[0].speed > 0


def test_race_ends_when_all_humans_finish_even_if_bots_have_not():
    race = make_race(humans=1)
    run_laps_in_order(race, race.karts[0], race.laps)
    race.step({})
    assert race.over
    assert not any(k.finished for k in race.karts[1:])


def test_race_with_two_humans_waits_for_both():
    race = make_race(humans=2)
    run_laps_in_order(race, race.karts[0], race.laps)
    race.step({})
    assert not race.over
    run_laps_in_order(race, race.karts[1], race.laps)
    race.step({})
    assert race.over


def test_race_ends_at_the_time_cap():
    race = make_race(humans=1, time_cap=0.5)
    for _ in range(int(0.6 / FIXED_DT)):
        race.step({})
    assert race.over
    before = race.time
    race.step({})
    assert race.time == before


@pytest.mark.parametrize("index", TRACK_IDS)
def test_bots_alone_finish_three_laps_within_the_time_cap(index):
    race = make_race(index, humans=0, seed=index + 3)
    sim_bots(race, seed=index)
    assert race.over
    assert all(k.finished for k in race.karts)
    assert max(k.finish_time for k in race.karts) < RACE_TIME_CAP
    assert 28 <= min(k.finish_time for k in race.karts)  # not absurdly fast
    assert all(k.gates_done == race.gates_needed for k in race.karts)


def test_bots_finish_with_a_human_idling():
    race = make_race(humans=1, seed=5, time_cap=100)
    sim_bots(race, idle=(0,))
    assert race.over and not race.karts[0].finished  # ended by the cap
    bots = race.karts[1:]
    assert all(k.finished and k.finish_time < race.time_cap for k in bots)


# --- bots -------------------------------------------------------------------


def test_bot_steers_toward_the_line_and_does_not_leave_the_road_at_start():
    race = make_race()
    kart = race.karts[0]
    brain = BotBrain(race.track, random.Random(2))
    place(kart, 300, 530, 0.0, CRUISE_SPEED)  # low on the straight: should steer up
    controls = brain.decide(kart, [])
    assert controls.steer == -1


def test_bot_uses_shield_at_once_and_holds_attack_items_until_useful():
    race = make_race()
    kart, other = race.karts[:2]
    brain = BotBrain(race.track, random.Random(2))
    brain.rng = random.Random(0)
    place(kart, 300, 500, 0.0, CRUISE_SPEED)
    place(other, 300, 110, 0.0)  # far away
    kart.item = items.SHIELD
    assert brain._wants_item(kart, 0.0, [other])
    kart.item = items.BALL
    assert not brain._wants_item(kart, 0.0, [other])
    kart.item = items.OIL
    assert not brain._wants_item(kart, 0.0, [other])
    place(other, 450, 500, 0.0)  # ahead in line
    kart.item = items.BALL
    assert brain._wants_item(kart, 0.0, [other])
    place(other, 270, 500, 0.0)  # just behind
    kart.item = items.OIL
    assert brain._wants_item(kart, 0.0, [other])
    kart.item = items.SHIELD
    kart.shield = True
    assert not brain._wants_item(kart, 0.0, [other])


def test_bot_waits_for_a_straight_before_turbo():
    race = make_race()
    kart = race.karts[0]
    brain = BotBrain(race.track, random.Random(2))
    place(kart, 300, 500, 0.0, CRUISE_SPEED)
    kart.item = items.TURBO
    assert brain._wants_item(kart, 0.0, [])
    corner_s = race.track.length * 0.22
    assert not brain._wants_item(kart, corner_s, [])


def test_bot_brakes_when_too_fast_for_a_corner():
    race = make_race(2)  # the twisty track has hairpins
    kart = race.karts[0]
    brain = BotBrain(race.track, random.Random(2))
    track = race.track
    corner_s = max(
        range(0, int(track.length), 10), key=lambda s: track.turn_between(s, 100)
    )
    x, y = track.point_at(corner_s)
    place(kart, x, y, track.tangent_at(corner_s), TURBO_SPEED)
    assert brain._too_fast_for_corner(kart, corner_s)
    kart.speed = 20
    assert not brain._too_fast_for_corner(kart, corner_s)
    assert not brain._too_fast_for_corner(kart, 100.0)  # a straight


# --- input mapping and entry point -----------------------------------------


class Keys(dict):
    def __missing__(self, key):
        return False


def test_human_controls_map_the_four_keys():
    layout = FOUR_KEY_CONTROLS[1]
    keys = Keys({layout["left"]: True, layout["down"]: True})
    assert human_controls(keys, layout, False) == Controls(steer=-1, brake=True)
    keys = Keys({layout["right"]: True})
    assert human_controls(keys, layout, True) == Controls(steer=1, use_item=True)


def test_collect_inputs_gives_humans_keyboard_and_bots_autopilot():
    race = make_race(humans=1)
    brains = {k.index: BotBrain(race.track, random.Random(1)) for k in race.karts}
    layout = FOUR_KEY_CONTROLS[0]
    inputs = collect_inputs(race, brains, Keys({layout["left"]: True}), {layout["up"]})
    assert inputs[0] == Controls(steer=-1, use_item=True)
    assert set(inputs) == {0, 1, 2, 3}
    assert all(isinstance(inputs[i], Controls) for i in (1, 2, 3))


def test_clamp_players():
    assert [clamp_players(n) for n in (0, 1, 3, 9)] == [1, 1, 3, 3]


@pytest.mark.parametrize("num_players", [1, 2, 3])
def test_escape_returns_from_entry_point(screen, post_key, num_players):
    post_key(ESC)
    turbo_track_game(screen, num_players)
    assert pygame.display.get_init()


def feed_events(monkeypatch, script):
    monkeypatch.setattr(pygame.event, "get", lambda *a, **k: script())


def key(code):
    return [pygame.event.Event(pygame.KEYDOWN, key=code)]


def test_escape_during_the_race_returns(screen, monkeypatch):
    calls = []

    def script():
        calls.append(1)
        if len(calls) == 1:
            return key(pygame.K_SPACE)
        return key(ESC) if len(calls) > 80 else []

    feed_events(monkeypatch, script)
    turbo_track_game(screen, 2)
    assert len(calls) == 81


def test_space_on_results_replays_in_a_loop_and_escape_leaves(screen, monkeypatch):
    built = []

    def make(*args, **kwargs):
        race = Race(*args, countdown=0, time_cap=0.01, **kwargs)
        built.append(race)
        return race

    def script():
        if not built:
            return key(pygame.K_SPACE)
        if built[-1].over:
            return key(ESC) if len(built) >= 3 else key(pygame.K_SPACE)
        return []

    monkeypatch.setattr(game_module, "Race", make)
    monkeypatch.setattr(game_module, "END_PAUSE_SECONDS", 0.05)
    feed_events(monkeypatch, script)
    turbo_track_game(screen, 1)
    assert len(built) == 3
    assert len({id(r) for r in built}) == 3


def test_escape_on_the_results_screen_returns_false(screen, post_key):
    race = make_race(humans=1)
    race.over = True
    clock = pygame.time.Clock()
    post_key(ESC)
    assert game_module.show_results(screen, clock, race) is False


def test_results_and_intro_and_world_render_without_error(screen):
    from turbo_track.src import draw

    for track_index in TRACK_IDS:
        race = make_race(track_index, humans=3, countdown=COUNTDOWN_SECONDS)
        race.karts[0].shield = True
        race.karts[1].item = items.BALL
        race.oils.append(items.Oil(300, 500, 0))
        race.balls.append(items.Ball(320, 500, 1, 0, 0))
        hit_kart(race.karts[2])
        draw.draw_world(screen, race)
        draw.draw_hud(screen, race)
        assert draw.countdown_text(race) == "3"
        draw.draw_results(screen, race, result_rows(race))
    draw.draw_intro(screen, 3)
    assert "LEFT" in draw.controls_text(0)
