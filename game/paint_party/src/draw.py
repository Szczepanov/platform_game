"""Rendering helpers for Paint Party (no game rules in here)."""

from functools import lru_cache

import pygame

from paint_party.src.settings import (
    GRID_LINE_COLOR,
    GRID_TOP,
    PICKUP_COLORS,
    PICKUP_LABELS,
    TILE,
    TITLE,
    UNPAINTED,
    UNPAINTED_COLOR,
)
from utils.constants import BLACK, FOUR_KEY_CONTROLS, FPS, SCREEN_WIDTH, WHITE
from utils.runtime import get_font

BAR_LEFT = 60
BAR_WIDTH = SCREEN_WIDTH - 2 * BAR_LEFT


@lru_cache(maxsize=256)
def render_text(text, size, color):
    """Cached text surface so the HUD does not re-render identical strings."""
    return get_font(size).render(text, True, color)


def blit_centered(screen, text, size, color, center):
    surface = render_text(text, size, color)
    screen.blit(surface, surface.get_rect(center=center))


def controls_text(side):
    """Key legend for a human side: 'ARROW KEYS' or e.g. 'W A S D'."""
    keys = FOUR_KEY_CONTROLS[side]
    order = ("up", "left", "down", "right")
    names = [pygame.key.name(keys[action]).upper() for action in order]
    if all(len(name) > 1 for name in names):
        return "ARROW KEYS"
    return " ".join(names)


def tile_rect(col, row):
    return pygame.Rect(col * TILE, GRID_TOP + row * TILE, TILE, TILE)


def draw_board(screen, party):
    screen.fill(BLACK)
    board = party.board
    colors = [painter.color for painter in party.painters]
    for row in range(board.rows):
        for col in range(board.cols):
            owner = board.owner(col, row)
            color = UNPAINTED_COLOR if owner == UNPAINTED else colors[owner]
            rect = tile_rect(col, row)
            pygame.draw.rect(screen, color, rect)
            pygame.draw.rect(screen, GRID_LINE_COLOR, rect, 1)
    for pickup in party.pickups:
        draw_pickup(screen, pickup)
    for painter in party.painters:
        draw_painter(screen, painter)


def draw_pickup(screen, pickup):
    rect = tile_rect(pickup.col, pickup.row).inflate(-8, -8)
    blink = pickup.frames_left < 120 and (pickup.frames_left // 8) % 2 == 0
    if blink:
        return
    pygame.draw.rect(screen, PICKUP_COLORS[pickup.kind], rect, border_radius=6)
    pygame.draw.rect(screen, WHITE, rect, 2, border_radius=6)
    blit_centered(screen, PICKUP_LABELS[pickup.kind], 24, BLACK, rect.center)


def draw_painter(screen, painter):
    rect = tile_rect(painter.col, painter.row).inflate(-6, -6)
    pygame.draw.rect(screen, painter.color, rect, border_radius=8)
    outline = (120, 220, 255) if painter.frozen_frames > 0 else WHITE
    pygame.draw.rect(screen, outline, rect, 3, border_radius=8)
    if painter.roller_frames > 0:
        pygame.draw.circle(screen, (60, 220, 90), rect.center, 5)


def draw_share_bar(screen, shares, painters, total, top, left, width, height):
    """Stacked bar of tiles per side out of ``total`` (the rest stays unpainted)."""
    x = left
    pygame.draw.rect(screen, UNPAINTED_COLOR, (left, top, width, height))
    for painter in painters:
        seg = round(width * shares[painter.side] / total)
        pygame.draw.rect(screen, painter.color, (x, top, seg, height))
        x += seg
    pygame.draw.rect(screen, WHITE, (left, top, width, height), 2)


def draw_hud(screen, party):
    counts = party.counts()
    cells = party.board.cols * party.board.rows
    blit_centered(screen, f"{-(-party.frames_left // FPS)}s", 44, WHITE, (40, 22))
    blit_centered(screen, TITLE, 36, WHITE, (SCREEN_WIDTH // 2, 22))
    draw_share_bar(screen, counts, party.painters, cells, 46, BAR_LEFT, BAR_WIDTH, 22)
    slot = SCREEN_WIDTH // (len(party.painters) + 1)
    for i, painter in enumerate(party.painters):
        pct = round(100 * counts[painter.side] / cells)
        text = f"{painter.label} {pct}%"
        blit_centered(screen, text, 28, painter.color, (slot * (i + 1), 82))


def draw_banner(screen, text, color=WHITE, size=96):
    blit_centered(screen, text, size, color, (SCREEN_WIDTH // 2, GRID_TOP + 240))


def draw_controls_panel(screen, humans, painters):
    for side in range(humans):
        line = f"{painters[side].label}: {controls_text(side)} to move and paint"
        y = GRID_TOP + 40 + side * 34
        blit_centered(screen, line, 32, painters[side].color, (SCREEN_WIDTH // 2, y))
    blit_centered(
        screen,
        "B = splash   S = speed   F = freeze the others",
        26,
        WHITE,
        (SCREEN_WIDTH // 2, GRID_TOP + 160),
    )


def draw_results(screen, painters, counts, cells, winners):
    screen.fill(BLACK)
    blit_centered(screen, "TIME'S UP!", 72, WHITE, (SCREEN_WIDTH // 2, 60))
    if len(winners) == 1:
        winner = painters[winners[0]]
        blit_centered(
            screen, f"{winner.label} wins!", 56, winner.color, (SCREEN_WIDTH // 2, 120)
        )
    else:
        blit_centered(screen, "It's a draw!", 56, WHITE, (SCREEN_WIDTH // 2, 120))
    for i, painter in enumerate(painters):
        top = 190 + i * 90
        share = counts[painter.side]
        pygame.draw.rect(screen, UNPAINTED_COLOR, (BAR_LEFT, top, BAR_WIDTH, 50))
        pygame.draw.rect(
            screen, painter.color, (BAR_LEFT, top, BAR_WIDTH * share // cells, 50)
        )
        pygame.draw.rect(screen, WHITE, (BAR_LEFT, top, BAR_WIDTH, 50), 3)
        text = f"{painter.label}  {round(100 * share / cells)}%"
        blit_centered(screen, text, 40, WHITE, (SCREEN_WIDTH // 2, top + 25))
    blit_centered(
        screen, "SPACE: play again     ESC: menu", 36, WHITE, (SCREEN_WIDTH // 2, 540)
    )
