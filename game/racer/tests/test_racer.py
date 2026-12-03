import random

import pygame
import pytest

import racer.racer as racer_module
from racer.racer import Player, RacerGame
from utils.constants import FINISH_LINE_X, generate_racer_key_sets


def test_key_sets_are_disjoint_and_equal_sized():
    sets = generate_racer_key_sets(3, random.Random(1))
    assert len(sets) == 3
    assert len({len(s) for s in sets}) == 1
    flat = [k for s in sets for k in s]
    assert len(flat) == len(set(flat))


def test_key_sets_differ_between_races():
    a = generate_racer_key_sets(3, random.Random(1))
    b = generate_racer_key_sets(3, random.Random(2))
    assert a != b


def test_each_race_gets_a_new_key_layout(screen):
    # Regression: the layout used to be shuffled once per process.
    layouts = {tuple(p.keys for p in RacerGame(screen, 3).players) for _ in range(5)}
    assert len(layouts) > 1


def test_simultaneous_finish_is_reported_as_a_tie(screen):
    game = RacerGame(screen, 3)
    game.players[0].pos = game.players[2].pos = FINISH_LINE_X
    assert game.find_winners() == [1, 3]


def test_key_sets_reject_zero():
    with pytest.raises(ValueError):
        generate_racer_key_sets(0)


def test_player_cycles_through_keys():
    player = Player(0, 0, (0, 0, 0), (1, 2))
    assert player.is_correct_key(1)
    player.move(10)
    assert (player.pos, player.get_next_key()) == (10, 2)
    player.move(10)
    assert player.get_next_key() == 1


def test_player_count_is_clamped(screen):
    assert len(RacerGame(screen, 5).players) == 3
    assert len(RacerGame(screen, 0).players) == 1


def test_winning_a_race_returns_to_a_live_display(screen, monkeypatch):
    # Regression: run() used to call pygame.quit() after a win, so the menu
    # crashed drawing on a dead display.
    monkeypatch.setattr(racer_module, "WINNER_DISPLAY_TIME", 0)
    game = RacerGame(screen, 2)
    while game.players[0].pos < FINISH_LINE_X:
        game.handle_key(game.players[0].get_next_key())
    game.run()
    assert pygame.display.get_init()
    pygame.display.get_surface().fill((0, 0, 0))
