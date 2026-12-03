"""Blob Volley: side-view volleyball for 1-3 humans (bots fill the rest)."""

import pygame

from blob_volley.src.ai import bot_input
from blob_volley.src.config import (
    FIXED_DT,
    INTRO_SECONDS,
    LEFT,
    POINT_PAUSE_SECONDS,
    READY_SECONDS,
)
from blob_volley.src.physics import BlobInput
from blob_volley.src.render import (
    draw_controls_panel,
    draw_frame,
    draw_results,
)
from blob_volley.src.rules import add_point, match_winner, next_server
from blob_volley.src.world import (
    clamp_players,
    create_blobs,
    new_world,
    step_world,
    team_names,
)
from utils.constants import FOUR_KEY_CONTROLS, FPS
from utils.runtime import quit_app

CAPTION = "Blob Volley"


def read_keydowns():
    """Return the keys pressed this frame; closing the window quits the app."""
    pressed = []
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            quit_app()
        if event.type == pygame.KEYDOWN:
            pressed.append(event.key)
    return pressed


def read_human_input(keys, controls):
    move = float(bool(keys[controls["right"]])) - float(bool(keys[controls["left"]]))
    return BlobInput(move=move, jump=bool(keys[controls["up"]]))


def gather_inputs(world, keys):
    return tuple(
        bot_input(blob, world.ball)
        if blob.human is None
        else read_human_input(keys, FOUR_KEY_CONTROLS[blob.human])
        for blob in world.blobs
    )


def run_intro(screen, clock, blobs):
    """Show who plays where and the keys. Returns False if ESC was pressed."""
    remaining = INTRO_SECONDS
    while remaining > 0:
        clock.tick(FPS)
        pressed = read_keydowns()
        if pygame.K_ESCAPE in pressed:
            return False
        if pygame.K_SPACE in pressed:
            return True
        remaining -= FIXED_DT
        draw_controls_panel(screen, blobs, remaining)
        pygame.display.flip()
    return True


def point_banner(event, names):
    suffix = "  (too many touches)" if event.reason == "touches" else ""
    return f"Point: {names[event.winner]}{suffix}"


def play_point(screen, clock, num_players, scores, server):
    """Play one rally. Returns its PointEvent, or None if ESC was pressed."""
    world = new_world(num_players, server)
    names = team_names(world.blobs)
    elapsed = 0.0
    event = None
    pause = 0.0
    while event is None or pause < POINT_PAUSE_SECONDS:
        clock.tick(FPS)
        if pygame.K_ESCAPE in read_keydowns():
            return None
        banner = None
        if event is not None:
            pause += FIXED_DT
            banner = point_banner(event, names)
        elif elapsed < READY_SECONDS:
            elapsed += FIXED_DT
            banner = "Ready..."
        else:
            world, event = step_world(
                world, gather_inputs(world, pygame.key.get_pressed()), FIXED_DT
            )
        draw_frame(screen, world, scores, banner)
        pygame.display.flip()
    return event


def run_match(screen, clock, num_players):
    """Play to the end. Returns final scores, or None if ESC was pressed."""
    scores = (0, 0)
    server = LEFT
    while match_winner(scores) is None:
        event = play_point(screen, clock, num_players, scores, server)
        if event is None:
            return None
        scores = add_point(scores, event.winner)
        server = next_server(event.winner)
    return scores


def run_results(screen, clock, blobs, scores):
    """Return True to replay, False to go back to the menu."""
    winner = match_winner(scores)
    while True:
        clock.tick(FPS)
        pressed = read_keydowns()
        if pygame.K_ESCAPE in pressed:
            return False
        if pygame.K_SPACE in pressed:
            return True
        draw_results(screen, blobs, scores, winner)
        pygame.display.flip()


def blob_volley_game(screen, num_players=2):
    num_players = clamp_players(num_players)
    clock = pygame.time.Clock()
    pygame.display.set_caption(CAPTION)
    blobs = create_blobs(num_players)
    replay = True
    while replay:
        if not run_intro(screen, clock, blobs):
            return
        scores = run_match(screen, clock, num_players)
        if scores is None:
            return
        replay = run_results(screen, clock, blobs, scores)
