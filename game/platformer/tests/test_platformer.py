from unittest.mock import patch

import pygame

from platformer import Coin, Game, Invincibility, Platform, Player, PowerUp

CONTROLS = {"left": pygame.K_a, "right": pygame.K_d, "up": pygame.K_w}
RED = (255, 0, 0)
WHITE = (255, 255, 255)


def make_player():
    return Player(100, 100, CONTROLS, RED)


def test_player_initialization():
    player = make_player()
    assert player.rect.topleft == (75, 75)
    assert player.controls == CONTROLS
    assert player.original_color == RED


def test_game_initialization():
    game = Game()
    assert (game.players, game.platforms, game.coins, game.power_ups) == (
        [],
        [],
        [],
        [],
    )


def test_powerup_initialization():
    kind = Invincibility()
    powerup = PowerUp(100, 100, kind)
    assert powerup.rect.topleft == (90, 90)
    assert powerup.powerup_type == kind


def test_coin_initialization():
    coin = Coin(100, 100)
    assert coin.rect.topleft == (90, 90)


def test_platform_initialization():
    platform = Platform(100, 100, 200, 20)
    assert tuple(platform.rect) == (100, 100, 200, 20)


def test_player_color_changes_on_invincibility():
    game = Game(players=[make_player()], power_ups=[PowerUp(100, 100, Invincibility())])
    game.update()
    assert tuple(game.players[0].image.get_at((0, 0)))[:3] == WHITE
    assert game.power_ups == []


def test_score_increases_on_coin_pickup():
    game = Game(players=[make_player()], coins=[Coin(100, 100)])
    game.update()
    assert game.total_score == 1
    assert game.coins == []


def test_every_overlapping_coin_is_collected():
    # Regression: removing from the list while iterating skipped every other coin.
    coins = [Coin(100, 100), Coin(102, 100), Coin(104, 100)]
    game = Game(players=[make_player()], coins=coins)
    game.update()
    assert game.total_score == 3
    assert game.coins == []


def test_player_color_resets_after_powerup_ends():
    with patch("time.time", return_value=0):
        game = Game(
            players=[make_player()], power_ups=[PowerUp(100, 100, Invincibility())]
        )
        game.update()
        assert tuple(game.players[0].image.get_at((0, 0)))[:3] == WHITE

    with patch("time.time", return_value=11):
        game.update()
        assert tuple(game.players[0].image.get_at((0, 0)))[:3] == RED


def test_reset_restores_controls_and_key_state():
    p1 = make_player()
    p2 = Player(
        300,
        100,
        {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "up": pygame.K_UP},
        RED,
    )
    game = Game(players=[p1, p2])
    game.switch_player_controls()
    assert p1.controls != CONTROLS
    game.reset_player_controls()
    assert p1.controls == CONTROLS
    assert set(p1.key_pressed) == set(CONTROLS.values())
