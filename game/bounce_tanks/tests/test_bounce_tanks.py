import random

import pygame
import pytest

from bounce_tanks import bounce_tanks_game
from bounce_tanks.src import game as game_module
from bounce_tanks.src.ai import BotBrain, angle_difference, has_line_of_sight
from bounce_tanks.src.game import clamp_players, read_human_input
from bounce_tanks.src.logic import (
    Round,
    Shell,
    Tank,
    TankInput,
    angle_to_centre,
    award_round,
    build_tanks,
    circle_blocked,
    fire_shell,
    match_outcome,
    move_shell,
    move_tank,
    shell_hits_tank,
    side_count,
)
from bounce_tanks.src.maps import LAYOUTS, layout_walls, pick_layout
from bounce_tanks.src.settings import (
    ARENA,
    FIRE_COOLDOWN,
    MAX_BOUNCES,
    MAX_SHELLS_PER_TANK,
    SPAWN_POINTS,
    TANK_RADIUS,
    WINS_TO_TAKE_MATCH,
)
from utils.constants import FOUR_KEY_CONTROLS

NO_WALLS = []


def make_tank(side=0, x=400, y=300, angle=0.0, **kwargs):
    return Tank(side, x, y, angle, (1, 2, 3), f"T{side}", **kwargs)


# --- layouts -----------------------------------------------------------------


@pytest.mark.parametrize("index", range(len(LAYOUTS)))
def test_layout_keeps_spawn_points_clear_and_inside_arena(index):
    walls = layout_walls(index)
    assert all(ARENA.contains(wall) for wall in walls)
    for x, y in SPAWN_POINTS:
        assert not circle_blocked(x, y, TANK_RADIUS + 20, walls)


def test_pick_layout_avoids_repeat():
    rng = random.Random(1)
    assert all(pick_layout(rng, 2) != 2 for _ in range(50))


# --- shells ------------------------------------------------------------------


def test_shell_reflects_off_wall():
    wall = pygame.Rect(300, 200, 20, 200)
    shell = Shell(x=294.0, y=300.0, vx=5.0, vy=0.0, owner=0)
    bounced = move_shell(shell, [wall])
    assert bounced.vx == -5.0
    assert bounced.vy == 0.0
    assert bounced.bounces == 1


def test_shell_reflects_off_arena_edge_vertically():
    shell = Shell(x=400.0, y=ARENA.top + 5.0, vx=0.0, vy=-5.0, owner=0)
    bounced = move_shell(shell, NO_WALLS)
    assert (bounced.vx, bounced.vy, bounced.bounces) == (0.0, 5.0, 1)


def test_shell_dies_on_hit_beyond_max_bounces():
    shell = Shell(
        x=ARENA.right - 5.0, y=300.0, vx=5.0, vy=0.0, owner=0, bounces=MAX_BOUNCES
    )
    assert move_shell(shell, NO_WALLS) is None


def test_shell_survives_exactly_max_bounces():
    shell = Shell(x=ARENA.right - 5.0, y=300.0, vx=5.0, vy=0.0, owner=0)
    seen = 0
    while shell is not None:
        seen = shell.bounces
        shell = move_shell(shell, NO_WALLS)
    assert seen == MAX_BOUNCES


def test_corner_hit_counts_as_one_bounce():
    # Moving diagonally into the arena's bottom-right corner blocks both axes.
    shell = Shell(x=ARENA.right - 5.0, y=ARENA.bottom - 5.0, vx=5.0, vy=5.0, owner=0)
    bounced = move_shell(shell, NO_WALLS)
    assert (bounced.vx, bounced.vy, bounced.bounces) == (-5.0, -5.0, 1)


def test_cannot_fire_when_wall_is_just_past_the_barrel():
    wall = pygame.Rect(429, 200, 30, 200)
    tank = make_tank(x=400, y=300, angle=0.0)
    assert fire_shell(tank, [], [wall]) is None
    assert tank.cooldown == 0


def test_firing_near_a_wall_never_kills_the_owner_instantly():
    wall = pygame.Rect(429, 200, 30, 200)
    tank = make_tank(x=400, y=300, angle=0.0)
    other = make_tank(1, x=100, y=500)
    rnd = Round(tanks=[tank, other], walls=[wall])
    for _ in range(5):
        rnd.step({0: TankInput(fire=True)})
    assert tank.alive
    assert rnd.shells == []


def test_round_clears_shells_once_decided():
    shooter = make_tank(0, x=200, y=300, angle=0.0)
    victim = make_tank(1, x=500, y=300, angle=180.0)
    bystander = make_tank(2, x=600, y=500)
    rnd = Round(tanks=[shooter, victim, bystander], walls=[])
    rnd.shells.append(Shell(480.0, 300.0, 5.0, 0.0, owner=0))
    rnd.step({})
    assert not victim.alive and bystander.alive
    bystander.alive = False
    rnd.step({})
    assert rnd.result().winner == 0
    assert rnd.shells == []


@pytest.mark.parametrize("humans", [1, 2, 3])
def test_spawns_face_the_centre(humans):
    for seed in range(10):
        for tank in build_tanks(humans, random.Random(seed)):
            expected = angle_to_centre(tank.x, tank.y)
            assert abs(angle_difference(tank.angle, expected)) < 1.0
            assert ARENA.collidepoint(tank.x, tank.y)


def test_spawn_assignment_varies_and_never_overlaps():
    layouts = set()
    for seed in range(30):
        tanks = build_tanks(3, random.Random(seed))
        spots = [(t.x, t.y) for t in tanks]
        assert len(set(spots)) == 3
        layouts.add(tuple(spots))
    assert len(layouts) > 3


# --- hits --------------------------------------------------------------------


def test_own_fresh_shell_is_harmless_but_bounced_one_is_not():
    tank = make_tank(0)
    fresh = Shell(tank.x, tank.y, 0.0, 0.0, owner=0)
    bounced = Shell(tank.x, tank.y, 0.0, 0.0, owner=0, bounces=1)
    assert not shell_hits_tank(fresh, tank)
    assert shell_hits_tank(bounced, tank)


def test_enemy_shell_knocks_tank_out_in_round():
    shooter = make_tank(0, x=200, y=300, angle=0.0)
    victim = make_tank(1, x=500, y=300, angle=180.0)
    rnd = Round(tanks=[shooter, victim], walls=[])
    for _ in range(120):
        rnd.step({0: TankInput(fire=True)})
        if not victim.alive:
            break
    assert not victim.alive
    assert shooter.alive
    assert rnd.result().winner == 0


def test_mutual_knockout_is_a_draw_and_timeout_is_a_draw():
    a, b = make_tank(0), make_tank(1, x=600)
    a.alive = b.alive = False
    assert Round(tanks=[a, b], walls=[]).result().winner is None
    c, d = make_tank(0), make_tank(1, x=600)
    rnd = Round(tanks=[c, d], walls=[], frames_left=1)
    assert rnd.result() is None
    rnd.step({})
    assert rnd.result().winner is None


# --- firing and movement -----------------------------------------------------


def test_fire_limits_and_cooldown():
    tank = make_tank()
    shells = []
    first = fire_shell(tank, shells, NO_WALLS)
    assert first is not None
    assert tank.cooldown == FIRE_COOLDOWN
    assert fire_shell(tank, shells, NO_WALLS) is None  # cooldown
    tank.cooldown = 0
    shells = [Shell(0, 0, 1, 0, owner=0)] * MAX_SHELLS_PER_TANK
    assert fire_shell(tank, shells, NO_WALLS) is None  # too many in flight
    shells = [Shell(0, 0, 1, 0, owner=1)] * MAX_SHELLS_PER_TANK
    assert fire_shell(tank, shells, NO_WALLS) is not None  # others' shells don't count


def test_cannot_fire_into_adjacent_wall():
    wall = pygame.Rect(420, 250, 30, 100)
    tank = make_tank(x=400, y=300, angle=0.0)
    assert fire_shell(tank, [], [wall]) is None
    assert tank.cooldown == 0


def test_tank_stopped_by_wall_and_turns():
    wall = pygame.Rect(430, 200, 30, 200)
    tank = make_tank(x=400, y=300, angle=0.0)
    for _ in range(60):
        move_tank(tank, TankInput(drive=True), [wall])
    assert tank.x + TANK_RADIUS <= wall.left
    move_tank(tank, TankInput(turn=1), [wall])
    assert tank.angle == pytest.approx(3.5)


# --- match -------------------------------------------------------------------


def test_award_round_and_match_outcome():
    assert award_round((1, 2), 0) == (2, 2)
    assert award_round((1, 2), None) == (1, 2)
    assert match_outcome((WINS_TO_TAKE_MATCH - 1, 2), 8) is None
    assert match_outcome((WINS_TO_TAKE_MATCH, 2), 8) == (0,)


def test_match_cap_leader_wins_or_draws():
    assert match_outcome((3, 4, 1), 12) == (1,)
    assert match_outcome((4, 4, 1), 12) == (0, 1)


def test_side_count_and_build_tanks():
    assert [side_count(n) for n in (1, 2, 3)] == [3, 2, 3]
    tanks = build_tanks(1)
    assert [t.is_bot for t in tanks] == [False, True, True]
    assert [t.label for t in build_tanks(2)] == ["P1", "P2"]
    assert [t.label for t in tanks] == ["P1", "BOT 1", "BOT 2"]


# --- bots --------------------------------------------------------------------


def test_angle_difference_wraps():
    assert angle_difference(10, 350) == 20
    assert angle_difference(350, 10) == -20


def test_line_of_sight_blocked_by_wall():
    wall = pygame.Rect(300, 200, 20, 200)
    assert not has_line_of_sight((100, 300), (500, 300), [wall])
    assert has_line_of_sight((100, 100), (500, 100), [wall])


def test_bot_turns_toward_enemy_and_inputs_are_valid():
    bot = make_tank(1, x=400, y=300, angle=0.0, is_bot=True)
    enemy = make_tank(0, x=400, y=500)  # straight below: needs a clockwise turn
    decision = BotBrain(random.Random(0)).decide(bot, [enemy, bot], [])
    assert decision.turn == 1
    assert not decision.drive  # not lined up yet


def test_bot_fires_when_aligned_and_clear_and_holds_fire_behind_wall():
    bot = make_tank(1, x=100, y=300, angle=0.0, is_bot=True)
    enemy = make_tank(0, x=600, y=300)
    shots = sum(
        BotBrain(random.Random(seed)).decide(bot, [bot, enemy], []).fire
        for seed in range(200)
    )
    assert shots > 0
    wall = pygame.Rect(350, 200, 20, 200)
    # Evade logic may kick in near walls, but the wall is far away; no clear shot.
    assert not any(
        BotBrain(random.Random(seed)).decide(bot, [bot, enemy], [wall]).fire
        for seed in range(200)
    )


def test_blocked_bot_eventually_changes_its_goal_to_a_waypoint():
    wall = pygame.Rect(430, 200, 30, 200)
    bot = make_tank(1, x=400, y=300, angle=0.0, is_bot=True)
    enemy = make_tank(0, x=700, y=300)
    brain = BotBrain(random.Random(2))
    assert brain.waypoint is None
    for _ in range(600):  # the tank never moves: it is jammed against the wall
        brain.decide(bot, [bot, enemy], [wall])
        if brain.waypoint is not None:
            break
    assert brain.waypoint is not None
    assert ARENA.collidepoint(brain.waypoint)


def test_bot_with_no_enemies_idles_and_valid_values_over_a_round():
    bot = make_tank(0, is_bot=True)
    assert BotBrain().decide(bot, [bot], []) == TankInput()
    tanks = build_tanks(1)
    rnd = Round(tanks=tanks, walls=layout_walls(1))
    brains = {t.side: BotBrain(random.Random(t.side)) for t in tanks}
    for _ in range(300):
        inputs = {t.side: brains[t.side].decide(t, tanks, rnd.walls) for t in tanks}
        assert all(i.turn in (-1, 0, 1) for i in inputs.values())
        rnd.step(inputs)
    assert all(ARENA.collidepoint(t.x, t.y) for t in tanks)


@pytest.mark.parametrize("layout", range(len(LAYOUTS)))
def test_bot_duels_always_finish_and_some_have_a_winner(layout):
    wins = 0
    for seed in range(5):
        tanks = build_tanks(2)
        tanks[1].is_bot = True
        rnd = Round(tanks=tanks, walls=layout_walls(layout))
        brains = {t.side: BotBrain(random.Random(seed + t.side)) for t in tanks}
        while rnd.result() is None:
            rnd.step(
                {t.side: brains[t.side].decide(t, tanks, rnd.walls) for t in tanks}
            )
        wins += rnd.result().winner is not None
    assert wins >= 3


# --- input / entry point -------------------------------------------------------


def test_read_human_input_maps_keys():
    controls = FOUR_KEY_CONTROLS[0]
    pressed = {controls["left"]: True, controls["right"]: False}
    keys = {k: pressed.get(k, False) for k in controls.values()}
    keys[controls["down"]] = True
    assert read_human_input(keys, controls) == TankInput(
        turn=-1, drive=False, fire=True
    )


def test_clamp_players():
    assert [clamp_players(n) for n in (0, 1, 3, 9)] == [1, 1, 3, 3]


def test_escape_during_play_returns(screen, monkeypatch):
    steps = []
    real_step = Round.step
    monkeypatch.setattr(
        Round, "step", lambda self, inputs: (steps.append(1), real_step(self, inputs))
    )
    monkeypatch.setattr(game_module, "COUNTDOWN_SECONDS", 0)
    batches = [[]] * 5 + [[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)]]
    monkeypatch.setattr(pygame.event, "get", lambda *a, **k: batches.pop(0))
    bounce_tanks_game(screen, 2)
    assert len(steps) >= 3
    assert batches == []


@pytest.mark.parametrize("num_players", [1, 3])
def test_escape_returns_from_entry_point(screen, post_key, num_players):
    post_key(pygame.K_ESCAPE)
    bounce_tanks_game(screen, num_players)
    assert pygame.display.get_init()
