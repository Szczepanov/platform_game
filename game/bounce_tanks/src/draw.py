"""Rendering helpers for Bounce Tanks (no game rules in here)."""

from functools import lru_cache

import pygame

from bounce_tanks.src.logic import heading
from bounce_tanks.src.settings import (
    ARENA,
    ARENA_COLOR,
    BARREL_LENGTH,
    DEAD_COLOR,
    HUD_HEIGHT,
    SHELL_COLOR,
    SHELL_RADIUS,
    TANK_RADIUS,
    TITLE,
    WALL_COLOR,
    WALL_EDGE_COLOR,
    WINS_TO_TAKE_MATCH,
)
from utils.constants import BLACK, FOUR_KEY_CONTROLS, FPS, SCREEN_WIDTH, WHITE
from utils.runtime import get_font

BACKGROUND = BLACK


@lru_cache(maxsize=256)
def render_text(text, size, color):
    """Cached text surface so the HUD does not re-render identical strings."""
    return get_font(size).render(text, True, color)


def blit_centered(screen, text, size, color, center):
    surface = render_text(text, size, color)
    screen.blit(surface, surface.get_rect(center=center))


def controls_text(side):
    """Short key legend for a human side, e.g. 'LEFT/RIGHT turn  UP drive ...'."""
    keys = FOUR_KEY_CONTROLS[side]
    name = {action: pygame.key.name(key).upper() for action, key in keys.items()}
    turn = f"{name['left']}/{name['right']} turn"
    return f"{turn}   {name['up']} drive   {name['down']} fire"


def draw_tank(screen, tank):
    center = (int(tank.x), int(tank.y))
    color = tank.color if tank.alive else DEAD_COLOR
    pygame.draw.circle(screen, color, center, TANK_RADIUS)
    pygame.draw.circle(screen, WHITE if tank.alive else BLACK, center, TANK_RADIUS, 2)
    dx, dy = heading(tank.angle)
    tip = (int(tank.x + dx * BARREL_LENGTH), int(tank.y + dy * BARREL_LENGTH))
    pygame.draw.line(screen, color, center, tip, 7)
    if not tank.alive:
        pygame.draw.line(
            screen,
            WHITE,
            (center[0] - 9, center[1] - 9),
            (center[0] + 9, center[1] + 9),
            3,
        )
        pygame.draw.line(
            screen,
            WHITE,
            (center[0] - 9, center[1] + 9),
            (center[0] + 9, center[1] - 9),
            3,
        )


def draw_field(screen, rnd):
    """Arena floor, walls, tanks and shells."""
    screen.fill(BACKGROUND)
    pygame.draw.rect(screen, ARENA_COLOR, ARENA)
    for wall in rnd.walls:
        pygame.draw.rect(screen, WALL_COLOR, wall)
        pygame.draw.rect(screen, WALL_EDGE_COLOR, wall, 2)
    for tank in rnd.tanks:
        draw_tank(screen, tank)
    for shell in rnd.shells:
        pygame.draw.circle(
            screen, SHELL_COLOR, (int(shell.x), int(shell.y)), SHELL_RADIUS
        )
    pygame.draw.rect(screen, WALL_EDGE_COLOR, ARENA, 3)


def draw_hud(screen, tanks, scores, round_number, frames_left):
    """Scoreboard strip: a coloured score per tank, round number and timer."""
    slot = SCREEN_WIDTH // (len(tanks) + 1)
    for i, tank in enumerate(tanks):
        text = f"{tank.label}  {scores[tank.side]}"
        blit_centered(screen, text, 40, tank.color, (slot * (i + 1), 18))
    seconds = -(-frames_left // FPS)  # round up
    info = f"Round {round_number}   First to {WINS_TO_TAKE_MATCH}   {seconds}s"
    blit_centered(screen, info, 24, WHITE, (SCREEN_WIDTH // 2, HUD_HEIGHT - 14))


def draw_banner(screen, text, color=WHITE, size=72):
    blit_centered(screen, text, size, color, ARENA.center)


def draw_controls_panel(screen, humans, tanks):
    """Per-human key legend in each player's colour (shown during the countdown)."""
    blit_centered(screen, TITLE, 48, WHITE, (SCREEN_WIDTH // 2, ARENA.top + 40))
    for side in range(humans):
        line = f"{tanks[side].label}: {controls_text(side)}"
        y = ARENA.bottom - 110 + side * 30
        blit_centered(screen, line, 30, tanks[side].color, (SCREEN_WIDTH // 2, y))


def draw_results(screen, tanks, scores, winners):
    screen.fill(BACKGROUND)
    blit_centered(screen, "MATCH OVER", 80, WHITE, (SCREEN_WIDTH // 2, 90))
    if len(winners) == 1:
        winner = tanks[winners[0]]
        blit_centered(
            screen, f"{winner.label} wins!", 64, winner.color, (SCREEN_WIDTH // 2, 170)
        )
    else:
        blit_centered(screen, "It's a draw!", 64, WHITE, (SCREEN_WIDTH // 2, 170))
    for i, tank in enumerate(tanks):
        line = f"{tank.label}: {scores[tank.side]} round wins"
        blit_centered(screen, line, 44, tank.color, (SCREEN_WIDTH // 2, 260 + i * 55))
    blit_centered(
        screen, "SPACE: play again     ESC: menu", 36, WHITE, (SCREEN_WIDTH // 2, 520)
    )
