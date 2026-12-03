"""Small runtime helpers shared by the menu and every minigame."""

import sys
from functools import lru_cache

import pygame

APP_TITLE = "Pygame Arcade"


@lru_cache(maxsize=None)
def get_font(size):
    """Return a cached default font so games don't load fonts every frame."""
    return pygame.font.Font(None, size)


def quit_app():
    """Close the window and terminate the whole application.

    Used for ``pygame.QUIT`` (window close) so closing the window always exits,
    instead of dropping back to the menu. ESC is the "return to menu" key.
    """
    pygame.quit()
    sys.exit()


def wait_with_events(clock, milliseconds, fps=60):
    """Keep the window responsive for ``milliseconds``.

    Returns False if ESC was pressed (caller should go back to the menu).
    """
    start = pygame.time.get_ticks()
    while pygame.time.get_ticks() - start < milliseconds:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_app()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return False
        clock.tick(fps)
    return True
