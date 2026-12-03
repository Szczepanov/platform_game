import math
import random

import pygame
import pytest

from hot_potato import hot_potato_game
from hot_potato.src import hot_potato as game
from hot_potato.src.ai import bot_direction, steer_clear
from hot_potato.src.arena import OBSTACLES, Box, is_blocked, push_out_of_box
from hot_potato.src.config import (
    ARENA_LEFT,
    BASE_SPEED,
    FIXED_DT,
    FUSE_MAX,
    FUSE_MIN,
    HOLDER_SPEED_BONUS,
    MATCH_POPS,
    PASS_HOLD_DELAY,
    PASS_IMMUNITY,
    PLAYER_RADIUS,
)
from hot_potato.src.round_state import (
    Racer,
    Round,
    create_racers,
    find_pass_target,
    flash_rate,
    move_racer,
    new_round,
    pick_fuse,
    pick_holder,
    separate_racers,
    step_round,
)
from hot_potato.src.rules import apply_pop, is_draw, match_finished, match_winners

STILL = ((0.0, 0.0),) * 3


def make_round(positions, holder=0, fuse=10.0, **kw):
    racers = tuple(Racer(x, y, (1, 1, 1), i) for i, (x, y) in enumerate(positions))
    return Round(racers, holder, fuse, fuse, **kw)


def touching_round(holder=0, **kw):
    gap = 2 * PLAYER_RADIUS
    return make_round([(300, 500), (300 + gap, 500), (300, 500 - gap)], holder, **kw)


def test_bomb_passes_on_contact():
    rnd, popped = step_round(touching_round(holder=0), STILL, FIXED_DT)
    assert not popped
    assert rnd.holder != 0
    assert rnd.immune == 0
    assert rnd.immune_left == pytest.approx(PASS_IMMUNITY)


def test_no_pass_without_contact():
    rnd = make_round([(100, 300), (600, 300), (400, 520)])
    rnd, _ = step_round(rnd, STILL, FIXED_DT)
    assert rnd.holder == 0
    assert rnd.immune is None


def test_pass_immunity_blocks_immediate_bounce_back_then_expires():
    # Only racers 0 and 1 are touching; the third is far away.
    gap = 2 * PLAYER_RADIUS
    rnd = make_round([(300, 500), (300 + gap, 500), (700, 150)], holder=0)
    rnd, _ = step_round(rnd, STILL, FIXED_DT)
    assert rnd.holder == 1 and rnd.immune == 0
    # Push the former holder (0) straight back into the new holder.
    rnd = Round(
        racers=make_round([(300, 500), (300 + gap, 500), (700, 150)]).racers,
        holder=1,
        fuse_left=rnd.fuse_left,
        fuse_total=rnd.fuse_total,
        immune=0,
        immune_left=rnd.immune_left,
    )
    rnd, _ = step_round(rnd, STILL, FIXED_DT)
    assert rnd.holder == 1  # still immune: no bounce back
    expired = Round(
        rnd.racers, 1, rnd.fuse_left, rnd.fuse_total, immune=0, immune_left=0.0
    )
    expired, _ = step_round(expired, STILL, FIXED_DT)
    assert expired.holder == 0


def test_pass_skips_immune_former_holder_and_goes_to_third_player():
    gap = 2 * PLAYER_RADIUS
    rnd = make_round([(300, 500), (300 + gap, 500), (300 + gap, 500 - gap)], holder=1)
    rnd = Round(rnd.racers, 1, 10.0, 10.0, immune=0, immune_left=PASS_IMMUNITY)
    rnd, _ = step_round(rnd, STILL, FIXED_DT)
    assert rnd.holder == 2
    assert rnd.immune == 1


def test_fuse_pops_and_ticks_down():
    rnd = make_round([(100, 300), (600, 300), (400, 520)], fuse=FIXED_DT * 2)
    rnd, popped = step_round(rnd, STILL, FIXED_DT)
    assert not popped
    rnd, popped = step_round(rnd, STILL, FIXED_DT)
    assert popped


def test_flash_rate_ramps_with_time_and_hides_the_fuse():
    rates = [flash_rate(t) for t in (0.0, 2.0, 4.0, 6.0, FUSE_MIN)]
    assert rates == sorted(rates)
    assert rates[-1] > rates[0]
    # Past the shortest fuse the flashing no longer changes.
    assert flash_rate(FUSE_MIN) == flash_rate(FUSE_MAX)


def test_random_fuse_and_holder_choices():
    rng = random.Random(1)
    assert all(FUSE_MIN <= pick_fuse(rng) <= FUSE_MAX for _ in range(50))
    assert {pick_holder(rng, 3, exclude=1) for _ in range(60)} == {0, 2}


def test_pop_gives_everyone_else_a_point():
    assert apply_pop((0, 0, 0), 1) == (1, 0, 1)
    assert apply_pop((2, 3, 1), 0) == (2, 4, 2)


def test_match_end_winner_and_draw():
    assert not match_finished(MATCH_POPS - 1)
    assert match_finished(MATCH_POPS)
    assert match_winners((4, 6, 3)) == (1,)
    assert not is_draw((4, 6, 3))
    assert match_winners((5, 5, 2)) == (0, 1)
    assert is_draw((5, 5, 2))
    assert is_draw((3, 3, 3))


def test_holder_is_slightly_faster():
    racer = Racer(400, 330, (1, 1, 1))
    plain, boosted = racer, racer
    for _ in range(30):
        plain = move_racer(plain, (1, 0), False, FIXED_DT)
        boosted = move_racer(boosted, (1, 0), True, FIXED_DT)
    assert plain.vx == pytest.approx(BASE_SPEED)
    assert boosted.vx == pytest.approx(BASE_SPEED * HOLDER_SPEED_BONUS)
    assert boosted.x > plain.x


def test_movement_is_smooth_and_diagonals_are_not_faster():
    racer = move_racer(Racer(400, 330, (1, 1, 1)), (1, 0), False, FIXED_DT)
    assert 0 < racer.vx < BASE_SPEED
    diag = Racer(400, 330, (1, 1, 1))
    for _ in range(60):
        diag = move_racer(diag, (1, 1), False, FIXED_DT)
    assert (diag.vx**2 + diag.vy**2) ** 0.5 == pytest.approx(BASE_SPEED)


def test_racers_cannot_walk_through_walls_or_obstacles():
    racer = Racer(ARENA_LEFT + PLAYER_RADIUS + 1, 330, (1, 1, 1))
    for _ in range(60):
        racer = move_racer(racer, (-1, 0), False, FIXED_DT)
    assert racer.x == ARENA_LEFT + PLAYER_RADIUS
    box = OBSTACLES[0]
    x, y = push_out_of_box(box.x + 3, box.y + box.h / 2, PLAYER_RADIUS, box)
    assert not is_blocked(x, y, PLAYER_RADIUS)
    assert x < box.x
    assert push_out_of_box(0, 0, 5, Box(100, 100, 10, 10)) == (0, 0)


def test_player_counts_always_give_three_bodies():
    for humans, bots in ((1, 2), (2, 1), (3, 0)):
        racers = create_racers(humans)
        assert len(racers) == 3
        assert sum(r.human is None for r in racers) == bots
    assert create_racers(0) == create_racers(1)
    assert create_racers(9) == create_racers(3)


def test_holder_bot_chases_nearest():
    rnd = make_round([(200, 330), (300, 330), (400, 520)], holder=0)
    dx, dy = bot_direction(rnd, 0)
    assert dx > 0.5 and abs(dy) < 0.3  # towards racer 1, the nearest


def test_chaser_ignores_pass_immune_target_when_another_is_available():
    rnd = make_round(
        [(200, 330), (300, 330), (200, 500)], holder=0, immune=1, immune_left=0.4
    )
    dx, dy = bot_direction(rnd, 0)
    assert dy > 0.5  # heads for racer 2 instead of the immune racer 1


def test_runner_bot_flees_from_holder():
    rnd = make_round([(600, 330), (400, 480), (300, 520)], holder=0)
    dx, dy = bot_direction(rnd, 1)
    assert dx < 0  # away from the holder at x=600


def test_fleeing_bot_does_not_run_into_the_wall():
    # Holder to the right pushes the runner towards the left wall.
    rnd = make_round([(150, 330), (ARENA_LEFT + 25, 330), (500, 520)], holder=0)
    dx, dy = bot_direction(rnd, 1)
    assert abs(dy) > 0.3  # slides along the wall instead of pushing into it


def test_steering_goes_around_an_obstacle():
    box = OBSTACLES[0]
    x, y = box.x - 40, box.y + box.h / 2
    dx, dy = steer_clear(x, y, (1.0, 0.0))
    assert (dx, dy) != (1.0, 0.0)
    assert steer_clear(x, y, (0.0, 0.0)) == (0.0, 0.0)


def test_new_round_hides_nothing_but_starts_full():
    rnd = new_round(create_racers(2), 1, 9.0)
    assert (rnd.holder, rnd.fuse_left, rnd.fuse_total) == (1, 9.0, 9.0)


@pytest.mark.parametrize("num_players", [1, 3])
def test_entry_returns_on_escape(screen, post_key, num_players):
    post_key(pygame.K_ESCAPE)
    hot_potato_game(screen, num_players)
    assert pygame.display.get_init()


def test_escape_during_a_round_returns_after_real_steps(screen, post_key, monkeypatch):
    steps = []
    real_step = game.step_round

    def counting_step(rnd, directions, dt):
        steps.append(1)
        if len(steps) == 5:
            post_key(pygame.K_ESCAPE)
        return real_step(rnd, directions, dt)

    monkeypatch.setattr(game, "run_intro", lambda *args: True)
    monkeypatch.setattr(game, "step_round", counting_step)
    hot_potato_game(screen, 2)
    assert 5 <= len(steps) < 20


def test_replay_loops_until_escape_on_results(monkeypatch, screen):
    matches = []
    answers = iter([True, False])
    monkeypatch.setattr(game, "run_intro", lambda *args: True)
    monkeypatch.setattr(game, "run_match", lambda *args: matches.append(1) or (2, 1, 1))
    monkeypatch.setattr(game, "run_results", lambda *args: next(answers))
    hot_potato_game(screen, 3)
    assert len(matches) == 2


def test_results_screen_space_replays_and_escape_returns(screen, post_key):
    clock = pygame.time.Clock()
    racers = create_racers(2)
    post_key(pygame.K_SPACE)
    assert game.run_results(screen, clock, racers, (3, 1, 1)) is True
    post_key(pygame.K_ESCAPE)
    assert game.run_results(screen, clock, racers, (3, 1, 1)) is False


def test_three_touching_racers_do_not_pass_every_frame():
    gap = 2 * PLAYER_RADIUS
    # Equilateral triangle, everyone touching everyone, nobody moving.
    rnd = make_round(
        [(300, 500), (300 + gap, 500), (300 + gap / 2, 500 - gap * 0.866)],
        fuse=1000.0,
    )
    frames = int(10 / FIXED_DT)
    change_frames = []
    for frame in range(frames):
        before = rnd.holder
        rnd, _ = step_round(rnd, STILL, FIXED_DT)
        if rnd.holder != before:
            change_frames.append(frame)
    min_gap = int(PASS_HOLD_DELAY / FIXED_DT) - 1
    assert change_frames
    assert all(
        b - a >= min_gap for a, b in zip(change_frames, change_frames[1:], strict=False)
    )
    assert len(change_frames) <= int(10 / PASS_HOLD_DELAY) + 1


def test_new_holder_cannot_pass_during_hold_delay():
    gap = 2 * PLAYER_RADIUS
    rnd = make_round([(300, 500), (300 + gap, 500), (700, 150)], holder=0)
    rnd, _ = step_round(rnd, STILL, FIXED_DT)
    assert rnd.holder == 1 and rnd.hold_left > 0
    assert find_pass_target(rnd) is None


def test_pop_in_the_same_frame_as_a_pass_ignores_the_pass():
    rnd = touching_round(holder=0, fuse=FIXED_DT / 2)
    rnd, popped = step_round(rnd, STILL, FIXED_DT)
    assert popped
    assert rnd.holder == 0  # the bomb was not handed over at the last instant


def test_overlapping_racers_at_a_wall_end_up_separated_and_inside():
    x = ARENA_LEFT + PLAYER_RADIUS
    racers = (Racer(x, 300, (1, 1, 1), 0), Racer(x + 12, 310, (1, 1, 1), 1))
    first, second = separate_racers(racers)
    assert min(first.x, second.x) >= ARENA_LEFT + PLAYER_RADIUS - 1e-6
    assert math.hypot(first.x - second.x, first.y - second.y) >= 2 * PLAYER_RADIUS - 2.0


def test_every_screen_draws_headless(screen):
    from hot_potato.src.render import (
        draw_controls_panel,
        draw_frame,
        draw_results,
    )

    racers = create_racers(2)
    rnd = new_round(racers, 0, 10.0)
    draw_controls_panel(screen, racers, 5.0)
    draw_frame(screen, rnd, (0, 0, 0), 1, "Get ready!")
    draw_frame(screen, rnd, (1, 2, 0), 2, "BOOM!", explosion=((100.0, 100.0), 0.5))
    draw_results(screen, racers, (3, 1, 1))
    draw_results(screen, racers, (3, 3, 1))
