"""Drawing helpers for Hot Potato Bomb. Text surfaces are cached."""

import math
from functools import lru_cache

import pygame

from hot_potato.src.arena import OBSTACLES
from hot_potato.src.config import (
    ARENA_BOTTOM,
    ARENA_LEFT,
    ARENA_RIGHT,
    ARENA_TOP,
    MATCH_POPS,
    PLAYER_RADIUS,
)
from hot_potato.src.rules import is_draw, match_winners
from utils.constants import (
    BLACK,
    FOUR_KEY_CONTROLS,
    ORANGE,
    PLAYER_COLORS,
    RED,
    SCREEN_WIDTH,
    WHITE,
    YELLOW,
)
from utils.runtime import get_font

FLOOR = (52, 58, 78)
WALL = (30, 32, 44)
BLOCK = (120, 124, 146)
PANEL = (20, 24, 40)
CENTER_X = SCREEN_WIDTH // 2
BOMB_RADIUS = 11
EXPLOSION_COLORS = (RED, ORANGE, YELLOW)


@lru_cache(maxsize=512)
def _text_surface(text, size, color):
    return get_font(size).render(text, True, color)


def draw_text(screen, text, size, color, center):
    surface = _text_surface(text, size, color)
    screen.blit(surface, surface.get_rect(center=center))


def draw_arena(screen):
    screen.fill(WALL)
    width, height = ARENA_RIGHT - ARENA_LEFT, ARENA_BOTTOM - ARENA_TOP
    pygame.draw.rect(screen, FLOOR, (ARENA_LEFT, ARENA_TOP, width, height))
    for box in OBSTACLES:
        rect = (box.x, box.y, box.w, box.h)
        pygame.draw.rect(screen, BLOCK, rect, border_radius=6)
        pygame.draw.rect(screen, BLACK, rect, 2, border_radius=6)


def draw_racer(screen, racer, immune):
    center = (int(racer.x), int(racer.y))
    pygame.draw.circle(screen, racer.color, center, PLAYER_RADIUS)
    pygame.draw.circle(screen, BLACK, center, PLAYER_RADIUS, 2)
    if immune:
        pygame.draw.circle(screen, WHITE, center, PLAYER_RADIUS + 5, 2)
    draw_text(screen, racer.label, 20, BLACK, center)


def draw_bomb(screen, racer, rnd, flashing):
    cx, cy = int(racer.x), int(racer.y - PLAYER_RADIUS - 18)
    body = RED if flashing else BLACK
    pygame.draw.circle(screen, body, (cx, cy), BOMB_RADIUS)
    pygame.draw.circle(screen, WHITE, (cx, cy), BOMB_RADIUS, 2)
    spark = YELLOW if flashing else ORANGE
    pygame.draw.line(screen, WHITE, (cx + 6, cy - 8), (cx + 11, cy - 14), 2)
    pygame.draw.circle(screen, spark, (cx + 12, cy - 15), 3)


def draw_explosion(screen, position, progress):
    """``progress`` runs 0..1; rings grow and the effect fades out."""
    cx, cy = int(position[0]), int(position[1])
    for i, color in enumerate(EXPLOSION_COLORS):
        radius = int((20 + 80 * progress) * (1 - i * 0.28))
        thickness = max(1, int(14 * (1 - progress)))
        pygame.draw.circle(screen, color, (cx, cy), radius, thickness)
    for k in range(8):
        angle = k * math.pi / 4 + progress
        inner, outer = 25 + 90 * progress, 45 + 120 * progress
        start = (cx + math.cos(angle) * inner, cy + math.sin(angle) * inner)
        end = (cx + math.cos(angle) * outer, cy + math.sin(angle) * outer)
        pygame.draw.line(screen, YELLOW, start, end, 3)


def draw_scoreboard(screen, racers, points, pop_number):
    for i, racer in enumerate(racers):
        center = (SCREEN_WIDTH * (2 * i + 1) // 6, 34)
        draw_text(screen, f"{racer.label}: {points[i]}", 44, racer.color, center)
    shown = min(pop_number, MATCH_POPS)
    draw_text(screen, f"Pop {shown} of {MATCH_POPS}", 24, WHITE, (CENTER_X, 72))


def draw_banner(screen, text):
    center_y = ARENA_TOP + (ARENA_BOTTOM - ARENA_TOP) // 2 - 130
    draw_text(screen, text, 64, BLACK, (CENTER_X + 2, center_y + 2))
    draw_text(screen, text, 64, WHITE, (CENTER_X, center_y))


def draw_frame(screen, rnd, points, pop_number, banner=None, explosion=None):
    """``explosion`` is ``(position, progress)`` while a bomb is popping."""
    draw_arena(screen)
    for i, racer in enumerate(rnd.racers):
        immune = i == rnd.immune and rnd.immune_left > 0
        draw_racer(screen, racer, immune)
    if explosion is None:
        flashing = rnd.flash_phase % 1.0 < 0.5
        draw_bomb(screen, rnd.racers[rnd.holder], rnd, flashing)
    else:
        draw_explosion(screen, *explosion)
    draw_scoreboard(screen, rnd.racers, points, pop_number)
    if banner:
        draw_banner(screen, banner)


def key_label(key):
    return pygame.key.name(key).upper()


def draw_controls_panel(screen, racers, seconds_left):
    screen.fill(PANEL)
    draw_text(screen, "HOT POTATO BOMB", 72, ORANGE, (CENTER_X, 70))
    draw_text(
        screen,
        "Bump someone to pass the bomb. Don't hold it when it pops!",
        28,
        WHITE,
        (CENTER_X, 125),
    )
    draw_text(
        screen,
        "Everyone else scores a point when it pops. 5 pops per match.",
        26,
        WHITE,
        (CENTER_X, 155),
    )
    y = 225
    for racer in (r for r in racers if r.human is not None):
        keys = FOUR_KEY_CONTROLS[racer.human]
        names = " ".join(key_label(keys[d]) for d in ("up", "left", "down", "right"))
        line = f"{racer.label}   {names}   (up, left, down, right)"
        draw_text(screen, line, 34, PLAYER_COLORS[racer.human], (CENTER_X, y))
        y += 46
    bots = sum(1 for r in racers if r.human is None)
    if bots:
        draw_text(screen, f"{bots} bot(s) join in", 30, WHITE, (CENTER_X, y + 15))
    draw_text(
        screen, f"SPACE to start ({int(seconds_left) + 1})", 32, YELLOW, (CENTER_X, 520)
    )
    draw_text(screen, "ESC = back to menu", 24, WHITE, (CENTER_X, 560))


def draw_results(screen, racers, points):
    screen.fill(PANEL)
    winners = match_winners(points)
    draw_text(screen, "MATCH OVER", 64, YELLOW, (CENTER_X, 110))
    if is_draw(points):
        names = " & ".join(racers[i].label for i in winners)
        draw_text(screen, f"It's a draw: {names}", 60, WHITE, (CENTER_X, 220))
    else:
        racer = racers[winners[0]]
        draw_text(screen, f"{racer.label} wins!", 80, racer.color, (CENTER_X, 220))
    for i, racer in enumerate(racers):
        text = f"{racer.label}: {points[i]}"
        draw_text(screen, text, 44, racer.color, (CENTER_X, 320 + 50 * i))
    draw_text(screen, "SPACE = play again     ESC = menu", 34, WHITE, (CENTER_X, 520))
