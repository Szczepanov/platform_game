"""Hot Potato Bomb: top-down tag with a ticking bomb for 1-3 humans."""

import random

import pygame

from hot_potato.src.ai import bot_direction
from hot_potato.src.config import (
    EXPLOSION_SECONDS,
    FIXED_DT,
    INTRO_SECONDS,
    READY_SECONDS,
)
from hot_potato.src.render import (
    draw_controls_panel,
    draw_frame,
    draw_results,
)
from hot_potato.src.round_state import (
    clamp_players,
    create_racers,
    new_round,
    pick_fuse,
    pick_holder,
    step_round,
)
from hot_potato.src.rules import apply_pop, match_finished
from utils.constants import FOUR_KEY_CONTROLS, FPS
from utils.runtime import quit_app

CAPTION = "Hot Potato Bomb"


def read_keydowns():
    """Return the keys pressed this frame; closing the window quits the app."""
    pressed = []
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            quit_app()
        if event.type == pygame.KEYDOWN:
            pressed.append(event.key)
    return pressed


def read_human_direction(keys, controls):
    dx = int(bool(keys[controls["right"]])) - int(bool(keys[controls["left"]]))
    dy = int(bool(keys[controls["down"]])) - int(bool(keys[controls["up"]]))
    return float(dx), float(dy)


def gather_directions(rnd, keys):
    return tuple(
        bot_direction(rnd, i)
        if racer.human is None
        else read_human_direction(keys, FOUR_KEY_CONTROLS[racer.human])
        for i, racer in enumerate(rnd.racers)
    )


def run_intro(screen, clock, racers):
    """Show the controls. Returns False if ESC was pressed."""
    remaining = INTRO_SECONDS
    while remaining > 0:
        clock.tick(FPS)
        pressed = read_keydowns()
        if pygame.K_ESCAPE in pressed:
            return False
        if pygame.K_SPACE in pressed:
            return True
        remaining -= FIXED_DT
        draw_controls_panel(screen, racers, remaining)
        pygame.display.flip()
    return True


def show_phase(screen, clock, seconds, draw):
    """Run a timed, non-interactive phase. Returns False on ESC."""
    elapsed = 0.0
    while elapsed < seconds:
        clock.tick(FPS)
        if pygame.K_ESCAPE in read_keydowns():
            return False
        draw(elapsed / seconds)
        pygame.display.flip()
        elapsed += FIXED_DT
    return True


def play_round(screen, clock, rnd, points, pop_number):
    """Play until the bomb pops. Returns the loser's index, or None on ESC."""
    ready = show_phase(
        screen,
        clock,
        READY_SECONDS,
        lambda _: draw_frame(screen, rnd, points, pop_number, "Get ready!"),
    )
    if not ready:
        return None
    popped = False
    while not popped:
        clock.tick(FPS)
        if pygame.K_ESCAPE in read_keydowns():
            return None
        directions = gather_directions(rnd, pygame.key.get_pressed())
        rnd, popped = step_round(rnd, directions, FIXED_DT)
        draw_frame(screen, rnd, points, pop_number)
        pygame.display.flip()
    holder = rnd.racers[rnd.holder]
    blast = show_phase(
        screen,
        clock,
        EXPLOSION_SECONDS,
        lambda progress: draw_frame(
            screen,
            rnd,
            points,
            pop_number,
            "BOOM!",
            explosion=((holder.x, holder.y), progress),
        ),
    )
    return rnd.holder if blast else None


def run_match(screen, clock, racers, rng):
    """Play every pop. Returns final points, or None if ESC was pressed."""
    points = (0,) * len(racers)
    pops = 0
    holder = pick_holder(rng, len(racers))
    while not match_finished(pops):
        rnd = new_round(racers, holder, pick_fuse(rng))
        loser = play_round(screen, clock, rnd, points, pops + 1)
        if loser is None:
            return None
        points = apply_pop(points, loser)
        pops += 1
        holder = pick_holder(rng, len(racers), exclude=loser)
    return points


def run_results(screen, clock, racers, points):
    """Return True to replay, False to go back to the menu."""
    while True:
        clock.tick(FPS)
        pressed = read_keydowns()
        if pygame.K_ESCAPE in pressed:
            return False
        if pygame.K_SPACE in pressed:
            return True
        draw_results(screen, racers, points)
        pygame.display.flip()


def hot_potato_game(screen, num_players=2):
    num_players = clamp_players(num_players)
    clock = pygame.time.Clock()
    pygame.display.set_caption(CAPTION)
    racers = create_racers(num_players)
    rng = random.Random()
    replay = True
    while replay:
        if not run_intro(screen, clock, racers):
            return
        points = run_match(screen, clock, racers, rng)
        if points is None:
            return
        replay = run_results(screen, clock, racers, points)
