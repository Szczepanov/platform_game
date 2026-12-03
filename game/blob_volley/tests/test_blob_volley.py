import math
from dataclasses import replace

import pygame
import pytest

from blob_volley import blob_volley_game
from blob_volley.src import blob_volley as game
from blob_volley.src.ai import bot_input, predict_landing_x
from blob_volley.src.config import (
    BALL_RADIUS,
    BLOB_RADIUS,
    FIXED_DT,
    GROUND_Y,
    LEFT,
    MAX_TOUCHES,
    NET_LEFT,
    NET_RIGHT,
    NET_TOP,
    NET_X,
    RIGHT,
    SOLO_SCALE,
)
from blob_volley.src.physics import (
    Ball,
    Blob,
    BlobInput,
    collide_ball_blob,
    collide_ball_net,
    step_blob,
)
from blob_volley.src.rules import (
    add_point,
    is_fault,
    match_winner,
    next_server,
    register_touch,
)
from blob_volley.src.world import (
    PointEvent,
    World,
    create_blobs,
    new_world,
    step_world,
    team_names,
)


def blob_at(x, side=LEFT, radius=BLOB_RADIUS, **kw):
    return Blob(x, GROUND_Y, radius, side, **kw)


def test_ball_falling_on_still_blob_bounces_straight_up():
    blob = blob_at(200)
    ball = Ball(200, GROUND_Y - BLOB_RADIUS - BALL_RADIUS + 2, 0, 400)
    new, touched = collide_ball_blob(ball, blob)
    assert touched
    assert new.vx == pytest.approx(0)
    assert new.vy < 0
    assert new.y == pytest.approx(GROUND_Y - BLOB_RADIUS - BALL_RADIUS)


def test_hit_reflects_along_normal():
    blob = blob_at(200)
    reach = BLOB_RADIUS + BALL_RADIUS
    # Ball on the dome 45 degrees towards the net, falling straight down.
    offset = reach * math.sqrt(0.5)
    ball = Ball(200 + offset - 1, GROUND_Y - offset + 1, 0, 600)
    new, touched = collide_ball_blob(ball, blob)
    assert touched
    assert new.vx > 300  # sent towards the net
    assert new.vy < 100  # and no longer falling fast


def test_moving_blob_adds_velocity_to_the_ball():
    ball = Ball(230, GROUND_Y - BLOB_RADIUS - BALL_RADIUS + 12, 0, 300)
    still, _ = collide_ball_blob(ball, blob_at(200))
    fast, _ = collide_ball_blob(ball, blob_at(200, vx=320))
    assert fast.vx > still.vx


def test_ball_moving_away_is_pushed_out_but_not_a_touch():
    blob = blob_at(200)
    ball = Ball(200, GROUND_Y - BLOB_RADIUS - 5, 0, -500)
    new, touched = collide_ball_blob(ball, blob)
    assert not touched
    assert new.vy == -500
    assert new.y == pytest.approx(GROUND_Y - BLOB_RADIUS - BALL_RADIUS)


def test_ball_far_from_blob_is_untouched():
    ball = Ball(600, 100, 1, 2)
    assert collide_ball_blob(ball, blob_at(200)) == (ball, False)


def test_net_side_hit_reflects_horizontally():
    ball = Ball(NET_LEFT - BALL_RADIUS + 3, NET_TOP + 60, 400, 0)
    new = collide_ball_net(ball)
    assert new.vx < 0
    assert new.x <= NET_LEFT - BALL_RADIUS + 1e-6


def test_net_top_hit_bounces_up_and_rolls_off():
    ball = Ball(NET_X, NET_TOP - BALL_RADIUS + 3, 0, 300)
    new = collide_ball_net(ball)
    assert new.vy < 0
    assert new.vx != 0  # never balances on the net


def test_ball_clear_of_net_is_untouched():
    ball = Ball(NET_RIGHT + 100, NET_TOP, 5, 5)
    assert collide_ball_net(ball) is ball


def test_blob_stays_on_its_side_of_the_net():
    blob = blob_at(NET_LEFT - BLOB_RADIUS - 1)
    for _ in range(30):
        blob = step_blob(blob, BlobInput(move=1.0), FIXED_DT)
    assert blob.x == pytest.approx(NET_LEFT - BLOB_RADIUS)
    right = blob_at(NET_RIGHT + BLOB_RADIUS + 1, side=RIGHT)
    for _ in range(30):
        right = step_blob(right, BlobInput(move=-1.0), FIXED_DT)
    assert right.x == pytest.approx(NET_RIGHT + BLOB_RADIUS)


def test_blob_jumps_only_from_the_ground_and_lands():
    blob = step_blob(blob_at(100), BlobInput(jump=True), FIXED_DT)
    assert blob.y < GROUND_Y
    air = step_blob(blob, BlobInput(jump=True), FIXED_DT)
    assert air.vy > blob.vy  # no double jump, gravity keeps pulling
    for _ in range(120):
        blob = step_blob(blob, BlobInput(), FIXED_DT)
    assert blob.y == GROUND_Y


def test_scoring_and_serve():
    assert add_point((0, 0), RIGHT) == (0, 1)
    assert next_server(LEFT) == RIGHT


@pytest.mark.parametrize(
    "scores,winner",
    [
        ((4, 0), None),
        ((5, 3), LEFT),
        ((5, 4), None),
        ((4, 5), None),
        ((6, 4), LEFT),
        ((6, 6), None),
        ((7, 7), None),
        ((8, 7), LEFT),
        ((7, 8), RIGHT),
        ((8, 6), LEFT),
    ],
)
def test_win_by_two_with_cap(scores, winner):
    assert match_winner(scores) == winner


def test_touch_counting_and_fault():
    touches = (0, 0)
    for _ in range(MAX_TOUCHES):
        touches = register_touch(touches, LEFT)
    assert not is_fault(touches, LEFT)
    assert is_fault(register_touch(touches, LEFT), LEFT)
    assert register_touch(touches, RIGHT) == (0, 1)


def test_team_assignment():
    one = create_blobs(1)
    assert [(b.side, b.human) for b in one] == [(LEFT, 0), (RIGHT, None)]
    assert team_names(one) == ("P1", "BOT")
    two = create_blobs(2)
    assert [(b.side, b.human) for b in two] == [(LEFT, 0), (RIGHT, 1)]
    assert create_blobs(99) == create_blobs(3)


def test_three_players_make_a_bigger_solo_blob():
    p1, p2, p3 = create_blobs(3)
    assert (p1.side, p2.side, p3.side) == (LEFT, LEFT, RIGHT)
    assert p1.radius == p2.radius == BLOB_RADIUS
    assert p3.radius == pytest.approx(BLOB_RADIUS * SOLO_SCALE)
    assert p3.radius / p1.radius == pytest.approx(1.25)
    assert team_names((p1, p2, p3)) == ("P1 + P2", "P3")
    assert p1.x < p2.x < NET_LEFT


def test_ball_landing_on_floor_scores_for_other_side():
    world = new_world(2, LEFT)
    world = World(world.blobs, Ball(40, GROUND_Y - BALL_RADIUS - 1, 0, 200))
    idle = (BlobInput(), BlobInput())
    _, event = step_world(world, idle, FIXED_DT)
    assert event == PointEvent(RIGHT, "floor")


def test_fourth_touch_is_a_fault():
    world = new_world(2, LEFT)
    blob = world.blobs[0]
    ball = Ball(blob.x, blob.y - blob.radius - BALL_RADIUS + 3, 0, 300)
    world = World(world.blobs, ball, touches=(MAX_TOUCHES, 0))
    _, event = step_world(world, (BlobInput(), BlobInput()), FIXED_DT)
    assert event == PointEvent(RIGHT, "touches")


def test_bot_runs_towards_landing_point():
    bot = blob_at(700, side=RIGHT)
    ball = Ball(520, 200, 0, 0)
    landing = predict_landing_x(ball, bot.radius)
    assert landing is not None and landing < 700
    assert bot_input(bot, ball).move < 0
    far = blob_at(450, side=RIGHT)
    ball_right = Ball(760, 200, 0, 0)
    assert bot_input(far, ball_right).move > 0


def test_bot_goes_home_when_ball_lands_on_other_side():
    bot = blob_at(700, side=RIGHT)
    ball = Ball(150, 200, 0, 0)
    assert bot_input(bot, ball).move < 0  # heads for its home spot


def test_bot_jumps_when_ball_is_close_above():
    bot = blob_at(600, side=RIGHT)
    ball = Ball(600, GROUND_Y - BLOB_RADIUS - 70, 0, 200)
    assert bot_input(bot, ball).jump
    high = Ball(600, 50, 0, 200)
    assert not bot_input(bot, high).jump


@pytest.mark.parametrize("num_players", [1, 3])
def test_entry_returns_on_escape(screen, post_key, num_players):
    post_key(pygame.K_ESCAPE)
    blob_volley_game(screen, num_players)
    assert pygame.display.get_init()


def test_escape_during_play_returns_after_real_steps(screen, post_key, monkeypatch):
    steps = []
    real_step = game.step_world

    def counting_step(world, inputs, dt):
        steps.append(1)
        if len(steps) == 5:
            post_key(pygame.K_ESCAPE)
        return real_step(world, inputs, dt)

    monkeypatch.setattr(game, "run_intro", lambda *args: True)
    monkeypatch.setattr(game, "step_world", counting_step)
    blob_volley_game(screen, 2)
    assert 5 <= len(steps) < 20  # reached the rally loop, then ESC ended it


def test_replay_loops_until_escape_on_results(monkeypatch, screen):
    matches = []
    answers = iter([True, True, False])
    monkeypatch.setattr(game, "run_intro", lambda *args: True)
    monkeypatch.setattr(game, "run_match", lambda *args: matches.append(1) or (5, 2))
    monkeypatch.setattr(game, "run_results", lambda *args: next(answers))
    blob_volley_game(screen, 1)
    assert len(matches) == 3


def test_results_screen_space_replays_and_escape_returns(screen, post_key):
    clock = pygame.time.Clock()
    blobs = create_blobs(2)
    post_key(pygame.K_SPACE)
    assert game.run_results(screen, clock, blobs, (5, 2)) is True
    post_key(pygame.K_ESCAPE)
    assert game.run_results(screen, clock, blobs, (5, 2)) is False


@pytest.mark.parametrize("num_players", [1, 2, 3])
@pytest.mark.parametrize("server", [LEFT, RIGHT])
def test_serve_drops_within_reach_of_a_serving_blob(num_players, server):
    world = new_world(num_players, server)
    serving = [b for b in world.blobs if b.side == server]
    assert min(abs(world.ball.x - b.x) for b in serving) <= BLOB_RADIUS
    assert world.ball.x < NET_LEFT if server == LEFT else world.ball.x > NET_RIGHT


def test_two_teammates_touching_in_one_frame_count_once():
    world = new_world(3, LEFT)
    p1, p2, p3 = world.blobs
    p1, p2 = replace(p1, x=150), replace(p2, x=240)
    ball = Ball(195, GROUND_Y - BLOB_RADIUS - BALL_RADIUS + 20, 0, 300)
    first, hit_1 = collide_ball_blob(ball, p1)
    _, hit_2 = collide_ball_blob(first, p2)
    assert hit_1 and hit_2  # both blobs really connect within one frame
    crowded = World((p1, p2, p3), ball)
    stepped, _ = step_world(crowded, (BlobInput(),) * 3, FIXED_DT)
    assert stepped.touches == (1, 0)


def test_every_screen_draws_headless(screen):
    from blob_volley.src.render import (
        draw_controls_panel,
        draw_frame,
        draw_results,
    )

    world = new_world(3, LEFT)
    draw_controls_panel(screen, world.blobs, 4.0)
    draw_frame(screen, world, (2, 3), "Ready...")
    draw_results(screen, world.blobs, (7, 3), LEFT)


def test_blob_at_the_net_cannot_push_ball_through_it():
    # A right-side blob jumping to block at the net, ball dropping beside it.
    world = new_world(2, LEFT)
    blocker = replace(world.blobs[1], x=452, y=470, vy=-680)
    world = World((world.blobs[0], blocker), Ball(424, 432, 0, 700))
    inputs = (BlobInput(), BlobInput(move=-1.0, jump=True))
    for _ in range(3):
        world, _ = step_world(world, inputs, FIXED_DT)
        assert world.ball.x > NET_X


def test_ball_bouncing_back_into_same_blob_is_one_touch():
    world = new_world(2, LEFT)
    blob = world.blobs[0]
    touching = Ball(blob.x, blob.y - blob.radius - BALL_RADIUS + 3, 0, 300)
    world, _ = step_world(
        World(world.blobs, touching), (BlobInput(), BlobInput()), FIXED_DT
    )
    assert world.touches == (1, 0)
    # The ball comes straight back off a wall/net into the same blob.
    world = replace(world, ball=touching)
    world, _ = step_world(world, (BlobInput(), BlobInput()), FIXED_DT)
    assert world.touches == (1, 0)
