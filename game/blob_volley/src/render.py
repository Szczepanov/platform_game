"""Drawing helpers for Blob Volley. Text surfaces are cached, not rebuilt."""

from functools import lru_cache

import pygame

from blob_volley.src.config import (
    BALL_RADIUS,
    GROUND_Y,
    LEFT,
    MAX_TOUCHES,
    NET_LEFT,
    NET_TOP,
    NET_WIDTH,
    RIGHT,
    SCORE_CAP,
    TARGET_SCORE,
    WIN_BY,
)
from blob_volley.src.world import team_color, team_names
from utils.constants import (
    BLACK,
    FOUR_KEY_CONTROLS,
    PLAYER_COLORS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
    YELLOW,
)
from utils.runtime import get_font

SKY = (135, 206, 235)
SAND = (238, 214, 140)
NET_COLOR = (245, 245, 245)
PANEL = (20, 24, 40)
CENTER_X = SCREEN_WIDTH // 2


@lru_cache(maxsize=512)
def _text_surface(text, size, color):
    return get_font(size).render(text, True, color)


def draw_text(screen, text, size, color, center=None, topleft=None):
    surface = _text_surface(text, size, color)
    rect = surface.get_rect()
    if center is not None:
        rect.center = center
    elif topleft is not None:
        rect.topleft = topleft
    screen.blit(surface, rect)


def draw_court(screen):
    screen.fill(SKY)
    pygame.draw.rect(screen, SAND, (0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT))
    net = (NET_LEFT, NET_TOP, NET_WIDTH, GROUND_Y - NET_TOP)
    pygame.draw.rect(screen, NET_COLOR, net)
    pygame.draw.rect(screen, BLACK, net, 2)


def draw_blob(screen, blob, ball):
    center = (int(blob.x), int(blob.y))
    r = int(blob.radius)
    pygame.draw.circle(
        screen, blob.color, center, r, draw_top_left=True, draw_top_right=True
    )
    pygame.draw.circle(
        screen, BLACK, center, r, 2, draw_top_left=True, draw_top_right=True
    )
    eye_dir = 1 if ball.x >= blob.x else -1
    eye = (int(blob.x + eye_dir * r * 0.35), int(blob.y - r * 0.55))
    pygame.draw.circle(screen, WHITE, eye, int(r * 0.2))
    pygame.draw.circle(screen, BLACK, (eye[0] + eye_dir * 3, eye[1]), int(r * 0.09))
    draw_text(screen, blob.label, 22, BLACK, center=(center[0], center[1] - r // 4))


def draw_ball(screen, ball):
    center = (int(ball.x), int(ball.y))
    pygame.draw.circle(screen, YELLOW, center, BALL_RADIUS)
    pygame.draw.circle(screen, BLACK, center, BALL_RADIUS, 2)
    if ball.y < -BALL_RADIUS:  # off the top: show a pointer so it is not lost
        draw_text(screen, "^", 28, BLACK, center=(center[0], 14))


def draw_touch_pips(screen, touches):
    for side in (LEFT, RIGHT):
        base_x = 20 if side == LEFT else SCREEN_WIDTH - 20 - 18 * MAX_TOUCHES
        for i in range(MAX_TOUCHES):
            filled = i < touches[side]
            rect = (base_x + i * 18, 52, 12, 12)
            pygame.draw.rect(screen, BLACK if filled else WHITE, rect)
            pygame.draw.rect(screen, BLACK, rect, 1)


def draw_scoreboard(screen, blobs, scores):
    names = team_names(blobs)
    for side, anchor_x in ((LEFT, SCREEN_WIDTH // 4), (RIGHT, SCREEN_WIDTH * 3 // 4)):
        color = team_color(blobs, side)
        draw_text(screen, names[side], 28, color, center=(anchor_x, 18))
        draw_text(screen, str(scores[side]), 56, color, center=(anchor_x, 52))
    draw_text(screen, ":", 56, BLACK, center=(CENTER_X, 50))


def draw_banner(screen, text, color=WHITE):
    draw_text(screen, text, 64, BLACK, center=(CENTER_X + 2, SCREEN_HEIGHT // 3 + 2))
    draw_text(screen, text, 64, color, center=(CENTER_X, SCREEN_HEIGHT // 3))


def draw_frame(screen, world, scores, banner=None):
    draw_court(screen)
    for blob in world.blobs:
        draw_blob(screen, blob, world.ball)
    draw_ball(screen, world.ball)
    draw_scoreboard(screen, world.blobs, scores)
    draw_touch_pips(screen, world.touches)
    if banner:
        draw_banner(screen, banner)


def key_label(key):
    return pygame.key.name(key).upper()


def draw_controls_panel(screen, blobs, seconds_left):
    screen.fill(PANEL)
    draw_text(screen, "BLOB VOLLEY", 72, YELLOW, center=(CENTER_X, 70))
    draw_text(
        screen,
        f"Ball on the floor = point. First to {TARGET_SCORE}!",
        30,
        WHITE,
        (CENTER_X, 120),
    )
    limit = (
        f"Win by {WIN_BY} (or first to {SCORE_CAP}). "
        f"At most {MAX_TOUCHES} hits per side."
    )
    draw_text(screen, limit, 26, WHITE, (CENTER_X, 150))
    names = team_names(blobs)
    y = 215
    for blob in (b for b in blobs if b.human is not None):
        keys = FOUR_KEY_CONTROLS[blob.human]
        line = (
            f"{blob.label}   {key_label(keys['left'])} / {key_label(keys['right'])}"
            f" move     {key_label(keys['up'])} jump"
        )
        draw_text(screen, line, 36, PLAYER_COLORS[blob.human], center=(CENTER_X, y))
        y += 48
    draw_text(
        screen, f"{names[LEFT]}   vs   {names[RIGHT]}", 40, WHITE, (CENTER_X, y + 20)
    )
    draw_text(
        screen, f"SPACE to start ({int(seconds_left) + 1})", 32, YELLOW, (CENTER_X, 520)
    )
    draw_text(screen, "ESC = back to menu", 24, WHITE, (CENTER_X, 560))


def draw_results(screen, blobs, scores, winner):
    screen.fill(PANEL)
    names = team_names(blobs)
    color = team_color(blobs, winner)
    draw_text(screen, "MATCH OVER", 64, YELLOW, center=(CENTER_X, 120))
    draw_text(screen, f"{names[winner]} wins!", 80, color, center=(CENTER_X, 240))
    final = f"{names[LEFT]}  {scores[LEFT]} : {scores[RIGHT]}  {names[RIGHT]}"
    draw_text(screen, final, 44, WHITE, center=(CENTER_X, 350))
    draw_text(screen, "SPACE = play again     ESC = menu", 34, WHITE, (CENTER_X, 480))
