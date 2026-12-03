import pygame
import pytest

from main_menu import (
    GAMES,
    OPTIONS_START_Y,
    QUIT_LABEL,
    launch_game,
    menu_labels,
    menu_layout,
)
from utils.constants import SCREEN_HEIGHT
from utils.runtime import APP_TITLE


def test_every_menu_entry_has_a_callable_game():
    assert GAMES
    assert all(callable(fn) for _, fn in GAMES)


def test_labels_are_unique_and_end_with_quit():
    labels = menu_labels()
    assert labels[-1] == QUIT_LABEL
    assert len(labels) == len(set(labels))


def test_launch_game_restores_caption_and_drops_stale_events(screen, post_key):
    def fake_game(surface, num_players):
        pygame.display.set_caption("Some Game")
        post_key(pygame.K_DOWN)

    launch_game(screen, fake_game, 2)
    assert pygame.display.get_caption()[0] == APP_TITLE
    assert pygame.event.get(pygame.KEYDOWN) == []


@pytest.mark.parametrize("label,game_fn", GAMES, ids=[label for label, _ in GAMES])
@pytest.mark.parametrize("num_players", [1, 3])
def test_each_game_returns_to_menu_on_escape(
    screen, post_key, label, game_fn, num_players
):
    post_key(pygame.K_ESCAPE)
    game_fn(screen, num_players)  # must return, not exit or hang
    assert pygame.display.get_init()


@pytest.mark.parametrize("count", [7, 11, 16])
def test_menu_options_fit_on_screen(count):
    spacing, font_size = menu_layout(count)
    last_option_bottom = OPTIONS_START_Y + (count - 1) * spacing + font_size * 0.75
    assert last_option_bottom <= SCREEN_HEIGHT
    assert font_size >= 20
