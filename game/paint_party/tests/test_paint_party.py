import random

import pygame
import pytest

from paint_party import paint_party_game
from paint_party.src import game as game_module
from paint_party.src.ai import PaintBot
from paint_party.src.game import clamp_players, read_move
from paint_party.src.logic import (
    Board,
    Party,
    Pickup,
    apply_pickup,
    build_painters,
    side_count,
    winners_by_tiles,
)
from paint_party.src.settings import (
    BASE_STEP_INTERVAL,
    BOMB_RADIUS,
    BOT_HESITATE_FRAMES,
    BOT_STEP_INTERVAL,
    FREEZE_FRAMES,
    GRID_COLS,
    GRID_ROWS,
    MAX_PICKUPS,
    PICKUP_BOMB,
    PICKUP_FREEZE,
    PICKUP_ROLLER,
    ROLLER_FRAMES,
    UNPAINTED,
)
from utils.constants import FOUR_KEY_CONTROLS


def make_party(humans=2, seed=0):
    return Party(painters=build_painters(humans), rng=random.Random(seed))


def move_to(party, side, col, row):
    painter = party.painters[side]
    painter.col, painter.row = col, row
    painter.cooldown = 0


# --- board --------------------------------------------------------------------


def test_painting_and_counts():
    board = Board(4, 3)
    board.paint(0, 0, 0)
    board.paint(1, 0, 1)
    board.paint(1, 0, 0)  # painting over is allowed
    board.paint(9, 9, 0)  # out of bounds is ignored
    assert board.counts(2) == [2, 0]
    assert board.owner(2, 2) == UNPAINTED


def test_paint_area_is_clipped_at_the_edges():
    board = Board(10, 10)
    board.paint_area(0, 0, 2, 1)
    assert board.counts(2) == [0, 9]
    board.paint_area(5, 5, 2, 0)
    assert board.counts(2) == [25, 9]


def test_new_party_paints_start_tiles():
    party = make_party(2)
    assert party.counts() == [1, 1]


# --- movement -----------------------------------------------------------------


def test_step_moves_paints_and_respects_cooldown():
    party = make_party(2)
    start = party.painters[0].col
    party.step({0: (1, 0)})
    painter = party.painters[0]
    assert painter.col == start + 1
    assert party.board.owner(painter.col, painter.row) == 0
    assert painter.cooldown == BASE_STEP_INTERVAL
    party.step({0: (1, 0)})  # still cooling down
    assert painter.col == start + 1
    for _ in range(BASE_STEP_INTERVAL):
        party.step({0: (1, 0)})
    assert painter.col == start + 2


def test_no_diagonals_and_walls_stop_movement():
    party = make_party(2)
    party.step({0: (1, 1)})
    painter = party.painters[0]
    assert (painter.col, painter.row) == (2, 1)
    move_to(party, 0, 0, 0)
    party.step({0: (-1, 0)})
    assert (painter.col, painter.row) == (0, 0)


def test_painters_can_overlap_and_overpaint():
    party = make_party(2)
    move_to(party, 1, 5, 5)
    move_to(party, 0, 4, 5)
    party.painters[1].col = 6
    party.step({0: (1, 0)})
    assert party.board.owner(5, 5) == 0
    move_to(party, 1, 6, 5)
    party.step({1: (-1, 0)})
    assert party.board.owner(5, 5) == 1
    assert (party.painters[0].col, party.painters[0].row) == (5, 5)


def test_intervals_for_roller_freeze_and_bots():
    painters = build_painters(1)
    human, bot = painters[0], painters[1]
    assert human.step_interval() == BASE_STEP_INTERVAL
    assert bot.step_interval() == BOT_STEP_INTERVAL
    human.roller_frames = 10
    assert human.step_interval() < BASE_STEP_INTERVAL
    human.roller_frames = 0
    human.frozen_frames = 10
    assert human.step_interval() > BASE_STEP_INTERVAL


# --- pick-ups ----------------------------------------------------------------------


def test_bomb_paints_a_square():
    party = make_party(2)
    move_to(party, 0, 10, 7)
    apply_pickup(party, party.painters[0], PICKUP_BOMB)
    side = 2 * BOMB_RADIUS + 1
    # the square plus painter 0's own start tile, which lies outside it
    assert party.counts()[0] == side * side + 1
    assert party.board.owner(8, 5) == 0
    assert party.board.owner(12, 9) == 0
    assert party.board.owner(13, 9) == UNPAINTED


def test_roller_and_freeze_effects():
    party = make_party(3)
    apply_pickup(party, party.painters[0], PICKUP_ROLLER)
    assert party.painters[0].roller_frames == ROLLER_FRAMES
    apply_pickup(party, party.painters[0], PICKUP_FREEZE)
    assert party.painters[0].frozen_frames == 0
    assert [p.frozen_frames for p in party.painters[1:]] == [FREEZE_FRAMES] * 2


def test_walking_onto_a_pickup_collects_it():
    party = make_party(2)
    painter = party.painters[0]
    party.pickups.append(Pickup(PICKUP_ROLLER, painter.col + 1, painter.row))
    party.step({0: (1, 0)})
    assert party.pickups == []
    assert painter.roller_frames > 0


def test_pickups_spawn_expire_and_are_capped():
    party = make_party(2, seed=3)
    for _ in range(3000):
        party.frames_left = 10_000
        party.step({})
        assert len(party.pickups) <= MAX_PICKUPS
    party.pickups = [Pickup(PICKUP_BOMB, 5, 5, frames_left=1)]
    party.spawn_timer = 10_000
    party.step({})
    assert party.pickups == []


# --- winners ------------------------------------------------------------------


def test_winner_and_draw():
    assert winners_by_tiles([10, 30, 5]) == (1,)
    assert winners_by_tiles([20, 20, 5]) == (0, 1)


def test_party_finishes_after_round_time():
    party = make_party(2)
    party.frames_left = 2
    party.step({})
    assert not party.finished
    party.step({})
    assert party.finished
    party.step({0: (1, 0)})  # no effect once finished
    assert party.painters[0].col == 1


def test_side_count_and_painters():
    assert [side_count(n) for n in (1, 2, 3)] == [3, 2, 3]
    assert [p.is_bot for p in build_painters(1)] == [False, True, True]


# --- bots ---------------------------------------------------------------------


def test_bot_moves_toward_nearest_unpainted_tile():
    party = Party(painters=build_painters(1), rng=random.Random(0), board=Board())
    bot = party.painters[1]
    party.board.owners = [bot.side] * len(party.board.owners)
    party.board.paint(bot.col - 3, bot.row, UNPAINTED)
    brain = PaintBot(random.Random(1))
    assert brain.choose_target(bot, party) == (bot.col - 3, bot.row)
    moves = {brain._step_toward(bot, (bot.col - 3, bot.row)) for _ in range(5)}
    assert moves == {(-1, 0)}


def test_bot_prefers_nearby_pickup():
    party = make_party(1)
    bot = party.painters[1]
    party.pickups.append(Pickup(PICKUP_BOMB, bot.col, bot.row - 2))
    brain = PaintBot(random.Random(1))
    assert brain.choose_target(bot, party) == (bot.col, bot.row - 2)
    far = Pickup(PICKUP_BOMB, 0, 0)
    party.pickups = [far]
    assert brain.choose_target(bot, party) != (0, 0)


def test_bot_steps_exactly_once_per_interval():
    party = make_party(1)
    bot = party.painters[1]
    moved_on = []
    for frame in range(1, 60):
        col = bot.col
        move = (-1, 0) if bot.ready_next_frame() else (0, 0)
        party.step({bot.side: move})
        if bot.col != col:
            moved_on.append(frame)
    gaps = {b - a for a, b in zip(moved_on, moved_on[1:], strict=False)}
    assert gaps == {BOT_STEP_INTERVAL}


def test_bot_hesitation_is_a_bounded_pause():
    party = make_party(1)
    bot = party.painters[1]
    party.board.owners = [bot.side] * len(party.board.owners)
    party.board.paint(0, 0, UNPAINTED)
    brain = PaintBot(random.Random(0))
    brain.rng.random = lambda: 0.0  # always hesitate when allowed
    assert brain.decide(bot, party) == (0, 0)
    assert brain.pause_frames == BOT_HESITATE_FRAMES - 1


def test_labels_distinguish_bots():
    assert [p.label for p in build_painters(1)] == ["P1", "BOT 1", "BOT 2"]


def test_bots_paint_a_decent_share_and_stay_in_bounds():
    party = make_party(1, seed=5)
    brains = {p.side: PaintBot(random.Random(p.side)) for p in party.painters}
    while not party.finished:
        # Same cadence as PartyDriver; the human (P1) stands still.
        moves = {
            p.side: brains[p.side].decide(p, party)
            for p in party.painters
            if p.is_bot and p.ready_next_frame()
        }
        party.step(moves)
    assert all(
        0 <= p.col < GRID_COLS and 0 <= p.row < GRID_ROWS for p in party.painters
    )
    counts = party.counts()
    assert all(c > 20 for p, c in zip(party.painters, counts, strict=True) if p.is_bot)


def test_two_held_arrows_at_the_edge_slide_along_it():
    party = make_party(1, seed=1)
    painter = party.painters[0]
    painter.col, painter.row = GRID_COLS - 1, 5
    for _ in range(30):
        party.step({painter.side: (1, -1)})
    assert painter.col == GRID_COLS - 1
    assert painter.row < 5


# --- input / entry point ------------------------------------------------------


def test_read_move_and_clamp():
    controls = FOUR_KEY_CONTROLS[1]
    keys = {k: False for k in controls.values()}
    keys[controls["up"]] = True
    assert read_move(keys, controls) == (0, -1)
    keys[controls["down"]] = True
    assert read_move(keys, controls) == (0, 0)
    assert [clamp_players(n) for n in (0, 2, 7)] == [1, 2, 3]


def test_escape_during_play_returns(screen, monkeypatch):
    steps = []
    real_step = Party.step
    monkeypatch.setattr(
        Party, "step", lambda self, moves: (steps.append(1), real_step(self, moves))
    )
    monkeypatch.setattr(game_module, "COUNTDOWN_SECONDS", 0)
    batches = [[]] * 5 + [[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)]]
    monkeypatch.setattr(pygame.event, "get", lambda *a, **k: batches.pop(0))
    paint_party_game(screen, 2)
    assert len(steps) >= 3
    assert batches == []


@pytest.mark.parametrize("num_players", [1, 3])
def test_escape_returns_from_entry_point(screen, post_key, num_players):
    post_key(pygame.K_ESCAPE)
    paint_party_game(screen, num_players)
    assert pygame.display.get_init()
