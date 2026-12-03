"""Shared pytest setup: run pygame headless so tests never open a window."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402  (must be imported after the SDL env vars are set)
import pytest  # noqa: E402

from utils.constants import SCREEN_HEIGHT, SCREEN_WIDTH  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def pygame_display():
    pygame.init()
    surface = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    yield surface
    pygame.quit()


@pytest.fixture
def screen(pygame_display):
    pygame.event.clear()
    return pygame_display


@pytest.fixture
def post_key():
    def _post(key):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))

    return _post
