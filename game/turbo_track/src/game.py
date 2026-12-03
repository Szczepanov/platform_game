"""Turbo Track game loop: controls intro, countdown, race, results and replay."""

import random

import pygame

from turbo_track.src import draw
from turbo_track.src.ai import BotBrain
from turbo_track.src.kart import Controls
from turbo_track.src.race import Race
from turbo_track.src.ranking import result_rows
from turbo_track.src.settings import END_PAUSE_SECONDS, TITLE
from turbo_track.src.tracks import build_track, pick_track
from utils.constants import FOUR_KEY_CONTROLS, FPS
from utils.runtime import quit_app

MAX_HUMANS = 3
MIN_HUMANS = 1


def clamp_players(num_players):
    return max(MIN_HUMANS, min(MAX_HUMANS, int(num_players)))


def read_events():
    """Drain the event queue. Returns (escape, space, pressed_keys)."""
    escape = space = False
    pressed = set()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            quit_app()
        if event.type == pygame.KEYDOWN:
            escape = escape or event.key == pygame.K_ESCAPE
            space = space or event.key == pygame.K_SPACE
            pressed.add(event.key)
    return escape, space, pressed


def human_controls(keys, layout, use_pressed):
    steer = int(bool(keys[layout["right"]])) - int(bool(keys[layout["left"]]))
    return Controls(steer=steer, brake=bool(keys[layout["down"]]), use_item=use_pressed)


def collect_inputs(race, brains, keys, pressed):
    """Humans from the keyboard; bots (and finished karts) on autopilot."""
    inputs = {}
    for kart in race.karts:
        if kart.is_bot or kart.finished:
            rivals = [k for k in race.karts if k is not kart]
            inputs[kart.index] = brains[kart.index].decide(kart, rivals)
        else:
            layout = FOUR_KEY_CONTROLS[kart.index]
            inputs[kart.index] = human_controls(keys, layout, layout["up"] in pressed)
    return inputs


def run_screen(screen, clock, draw_frame):
    """Show a static screen. Returns True on SPACE, False on ESC."""
    while True:
        escape, space, _ = read_events()
        if escape:
            return False
        if space:
            return True
        draw_frame(screen)
        pygame.display.flip()
        clock.tick(FPS)


def play_race(screen, clock, race):
    """Run one race to its end pause. Returns False if ESC was pressed."""
    brains = {k.index: BotBrain(race.track, random) for k in race.karts}
    pause = END_PAUSE_SECONDS * FPS
    while pause > 0:
        escape, _, pressed = read_events()
        if escape:
            return False
        race.step(collect_inputs(race, brains, pygame.key.get_pressed(), pressed))
        draw.draw_world(screen, race)
        draw.draw_hud(screen, race)
        _draw_banner(screen, race)
        pygame.display.flip()
        clock.tick(FPS)
        pause -= 1 if race.over else 0
    return True


def _draw_banner(screen, race):
    if race.over:
        draw.draw_banner(screen, "FINISH!", size=100)
        return
    text = draw.countdown_text(race)
    if text:
        draw.draw_banner(screen, text)


def show_results(screen, clock, race):
    """Finish-order screen. Returns True to race again, False for the menu."""
    rows = result_rows(race)
    return run_screen(screen, clock, lambda s: draw.draw_results(s, race, rows))


def run_session(screen, clock, humans):
    """Intro, then races until ESC. SPACE on the results screen replays."""
    if not run_screen(screen, clock, lambda s: draw.draw_intro(s, humans)):
        return
    last = None
    while True:
        last = pick_track(random, last)
        race = Race(build_track(last), humans, random)
        if not play_race(screen, clock, race):
            return
        if not show_results(screen, clock, race):
            return


def turbo_track_game(screen, num_players=2):
    """Entry point used by the menu. ESC returns; window close quits the app."""
    pygame.display.set_caption(TITLE)
    run_session(screen, pygame.time.Clock(), clamp_players(num_players))
