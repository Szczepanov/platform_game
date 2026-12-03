"""All rendering for Turbo Track. Nothing here changes game state."""

import math

import pygame

from turbo_track.src import items
from turbo_track.src.ranking import laps_completed
from turbo_track.src.settings import (
    BALL_RADIUS,
    CRATE_RADIUS,
    GO_BANNER_SECONDS,
    HUD_HEIGHT,
    OIL_RADIUS,
    TITLE,
)
from utils.constants import (
    BLACK,
    FOUR_KEY_CONTROLS,
    PLAYER_COLORS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
)
from utils.runtime import get_font

GRASS = (46, 125, 50)
GRASS_STRIPE = (52, 135, 56)
ROAD = (70, 72, 80)
KERB = (225, 225, 225)
KERB_RED = (200, 50, 50)
MUD = (101, 67, 33)
BOOST = (255, 200, 40)
HUD_BG = (20, 20, 28)
ITEM_COLORS = {
    items.TURBO: (255, 120, 20),
    items.OIL: (150, 150, 170),
    items.BALL: (240, 240, 120),
    items.SHIELD: (80, 200, 255),
}
ORDINALS = ("1st", "2nd", "3rd", "4th")
_track_cache = {}


def blit_centered(surface, text, size, color, center):
    image = get_font(size).render(text, True, color)
    surface.blit(image, image.get_rect(center=center))


def _paint_track(track):
    """Pre-render grass, road, hazards and the start line once per track."""
    surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    surf.fill(GRASS)
    for x in range(0, SCREEN_WIDTH, 80):
        pygame.draw.rect(surf, GRASS_STRIPE, (x, 0, 40, SCREEN_HEIGHT))
    kerb_r, road_r = track.half_width + 5, track.half_width
    for i, (x, y) in enumerate(track.points):
        pygame.draw.circle(surf, KERB if i // 2 % 2 else KERB_RED, (x, y), kerb_r)
    for x, y in track.points:
        pygame.draw.circle(surf, ROAD, (x, y), road_r)
    for spot in track.mud:
        pygame.draw.circle(surf, MUD, (spot.x, spot.y), spot.radius)
    for spot in track.boost:
        _draw_boost_pad(surf, spot)
    _draw_start_line(surf, track)
    return surf


def _draw_boost_pad(surf, spot):
    pygame.draw.circle(surf, (60, 60, 20), (spot.x, spot.y), spot.radius)
    for dx in (-5, 3):
        tip = (spot.x + dx + 6, spot.y)
        pts = [(spot.x + dx, spot.y - 7), tip, (spot.x + dx, spot.y + 7)]
        pygame.draw.lines(surf, BOOST, False, pts, 3)


def _draw_start_line(surf, track):
    gate = track.gates[0]
    ca, sa = math.cos(gate.angle), math.sin(gate.angle)
    nx, ny = -sa, ca
    for i in range(-4, 4):
        for j in range(2):
            cx = (
                gate.centre[0]
                + nx * (i + 0.5) * track.half_width / 4
                + ca * (j - 0.5) * 8
            )
            cy = (
                gate.centre[1]
                + ny * (i + 0.5) * track.half_width / 4
                + sa * (j - 0.5) * 8
            )
            color = WHITE if (i + j) % 2 else BLACK
            pygame.draw.circle(surf, color, (cx, cy), 5)


def draw_track(screen, track):
    if track.name not in _track_cache:
        _track_cache[track.name] = _paint_track(track)
    screen.blit(_track_cache[track.name], (0, 0))


def kart_polygon(kart, scale=1.0):
    angle = kart.heading + kart.spin_angle
    ca, sa = math.cos(angle), math.sin(angle)
    shape = ((15, 0), (9, -8), (-12, -8), (-12, 8), (9, 8))
    return [
        (kart.x + (px * ca - py * sa) * scale, kart.y + (px * sa + py * ca) * scale)
        for px, py in shape
    ]


def draw_kart(screen, kart, time):
    if kart.invuln > 0 and int(time * 12) % 2 == 0 and not kart.spinning:
        return
    angle = kart.heading + kart.spin_angle
    if kart.turbo_timer > 0 or kart.boost_timer > 0:
        fx, fy = kart.x - math.cos(angle) * 20, kart.y - math.sin(angle) * 20
        pygame.draw.circle(screen, (255, 160, 30), (fx, fy), 6)
    pygame.draw.polygon(screen, kart.color, kart_polygon(kart))
    pygame.draw.polygon(screen, BLACK, kart_polygon(kart), 2)
    nose = (kart.x + math.cos(angle) * 6, kart.y + math.sin(angle) * 6)
    pygame.draw.circle(screen, WHITE, nose, 3)
    if kart.shield:
        pygame.draw.circle(screen, ITEM_COLORS[items.SHIELD], (kart.x, kart.y), 19, 3)


def draw_world(screen, race):
    draw_track(screen, race.track)
    for oil in race.oils:
        rect = pygame.Rect(0, 0, OIL_RADIUS * 2, OIL_RADIUS * 1.5)
        rect.center = (oil.x, oil.y)
        pygame.draw.ellipse(screen, (15, 15, 25), rect)
        pygame.draw.ellipse(screen, (90, 60, 140), rect.inflate(-14, -10))
    for crate in race.crates:
        if crate.available:
            _draw_crate(screen, crate)
    for kart in race.karts:
        draw_kart(screen, kart, race.time)
    for ball in race.balls:
        pygame.draw.circle(screen, (250, 250, 120), (ball.x, ball.y), BALL_RADIUS + 1)
        pygame.draw.circle(screen, (200, 80, 20), (ball.x, ball.y), BALL_RADIUS - 1)


def _draw_crate(screen, crate):
    rect = pygame.Rect(0, 0, CRATE_RADIUS * 2, CRATE_RADIUS * 2)
    rect.center = (crate.x, crate.y)
    pygame.draw.rect(screen, (250, 210, 60), rect, border_radius=4)
    pygame.draw.rect(screen, BLACK, rect, 2, border_radius=4)
    blit_centered(screen, "?", 22, BLACK, rect.center)


def draw_hud(screen, race):
    pygame.draw.rect(screen, HUD_BG, (0, 0, SCREEN_WIDTH, HUD_HEIGHT))
    order = race.standings()
    column = SCREEN_WIDTH // len(race.karts)
    for place, kart in enumerate(order):
        x = kart.index * column + 8
        pygame.draw.rect(screen, kart.color, (x, 8, 6, HUD_HEIGHT - 16))
        lap = min(race.laps, laps_completed(kart, race.track, race.laps) + 1)
        top = f"{ORDINALS[place]} {kart.label}"
        bottom = "FINISHED" if kart.finished else f"Lap {lap}/{race.laps}"
        _blit_left(screen, top, 24, kart.color, (x + 12, 4))
        _blit_left(screen, bottom, 20, WHITE, (x + 12, 24))
        _draw_held_item(screen, kart, x + column - 92)


def _blit_left(screen, text, size, color, topleft):
    screen.blit(get_font(size).render(text, True, color), topleft)


def _draw_held_item(screen, kart, x):
    if kart.item is None:
        return
    color = ITEM_COLORS[kart.item]
    pygame.draw.circle(screen, color, (x + 8, HUD_HEIGHT // 2), 8)
    _blit_left(screen, kart.item.upper(), 20, color, (x + 20, HUD_HEIGHT // 2 - 7))


def draw_banner(screen, text, color=WHITE, size=110):
    center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
    blit_centered(screen, text, size, BLACK, (center[0] + 3, center[1] + 3))
    blit_centered(screen, text, size, color, center)


def countdown_text(race):
    """Banner for the 3-2-1-GO start, or None once the race is under way."""
    if race.countdown > 0:
        return str(math.ceil(race.countdown))
    if race.time < GO_BANNER_SECONDS:
        return "GO!"
    return None


def _key_name(player, action):
    return pygame.key.name(FOUR_KEY_CONTROLS[player][action]).upper()


def controls_text(player):
    left, right = _key_name(player, "left"), _key_name(player, "right")
    down, up = _key_name(player, "down"), _key_name(player, "up")
    return f"{left}/{right} steer    {down} brake    {up} use item"


def draw_intro(screen, humans):
    screen.fill(HUD_BG)
    blit_centered(screen, TITLE.upper(), 90, (255, 200, 40), (SCREEN_WIDTH // 2, 70))
    blit_centered(screen, "3 laps. Beat the bots to the flag!", 34, WHITE, (400, 130))
    for player in range(humans):
        line = f"P{player + 1}:  {controls_text(player)}"
        blit_centered(screen, line, 32, PLAYER_COLORS[player], (400, 200 + player * 36))
    info = (
        (items.TURBO, "Turbo: a short speed burst"),
        (items.OIL, "Oil: dropped behind you, spins out a driver"),
        (items.BALL, "Ball: bounces off the edges, spins out a hit"),
        (items.SHIELD, "Shield: blocks the next hit"),
    )
    for i, (item, text) in enumerate(info):
        blit_centered(screen, text, 30, ITEM_COLORS[item], (400, 350 + i * 32))
    blit_centered(
        screen,
        "Kart auto-drives. Grab ? crates. Grass and mud are slow.",
        26,
        WHITE,
        (400, 495),
    )
    blit_centered(screen, "SPACE: start     ESC: menu", 36, WHITE, (400, 550))


def draw_results(screen, race, rows):
    """``rows``: (label, color, time_or_None, progress_text) in finishing order."""
    screen.fill(HUD_BG)
    blit_centered(screen, "RACE RESULTS", 80, WHITE, (SCREEN_WIDTH // 2, 80))
    for i, (label, color, finish, progress) in enumerate(rows):
        result = f"{finish:.1f} s" if finish is not None else progress
        line = f"{ORDINALS[i]}   {label}   {result}"
        blit_centered(screen, line, 46, color, (SCREEN_WIDTH // 2, 190 + i * 65))
    blit_centered(screen, race.track.name, 30, WHITE, (SCREEN_WIDTH // 2, 470))
    blit_centered(screen, "SPACE: race again     ESC: menu", 36, WHITE, (400, 550))
