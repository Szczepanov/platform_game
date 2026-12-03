"""Bounce Tanks game loop: countdown, rounds, scoreboard and results screen."""

import random

import pygame

from bounce_tanks.src import draw
from bounce_tanks.src.ai import BotBrain
from bounce_tanks.src.logic import (
    Round,
    TankInput,
    award_round,
    build_tanks,
    match_outcome,
    side_count,
)
from bounce_tanks.src.maps import layout_walls, pick_layout
from bounce_tanks.src.settings import (
    COUNTDOWN_SECONDS,
    ROUND_END_PAUSE,
    ROUND_FRAMES,
    TITLE,
)
from utils.constants import FOUR_KEY_CONTROLS, FPS
from utils.runtime import quit_app

MAX_HUMANS = 3
MIN_HUMANS = 1


def clamp_players(num_players):
    return max(MIN_HUMANS, min(MAX_HUMANS, int(num_players)))


def read_human_input(keys, controls):
    """Pressed keys -> TankInput: left/right turn, up drives, down fires."""
    turn = int(bool(keys[controls["right"]])) - int(bool(keys[controls["left"]]))
    return TankInput(
        turn=turn, drive=bool(keys[controls["up"]]), fire=bool(keys[controls["down"]])
    )


def run_phase(screen, clock, step, draw_frame, accept_space=False):
    """Run frames until ``step()`` returns True.

    Returns True when the phase finished (or SPACE was accepted) and False if ESC
    was pressed. Window close exits the whole app.
    """
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_app()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if accept_space and event.key == pygame.K_SPACE:
                    return True
        if step():
            return True
        draw_frame(screen)
        pygame.display.flip()
        clock.tick(FPS)


class FrameCounter:
    """step() callable that finishes after a fixed number of frames."""

    def __init__(self, frames):
        self.remaining = frames

    def __call__(self):
        self.remaining -= 1
        return self.remaining < 0


class RoundDriver:
    """Feeds human and bot inputs into a Round and waits out the end pause."""

    def __init__(self, rnd, humans, brains):
        self.rnd = rnd
        self.humans = humans
        self.brains = brains
        self.result = None
        self.pause_left = ROUND_END_PAUSE

    def __call__(self):
        if self.result is None:
            self.rnd.step(self._collect_inputs())
            self.result = self.rnd.result()
            return False
        self.rnd.step({})
        self.pause_left -= 1
        return self.pause_left <= 0

    def _collect_inputs(self):
        keys = pygame.key.get_pressed()
        inputs = {}
        for tank in self.rnd.tanks:
            if tank.is_bot:
                brain = self.brains[tank.side]
                inputs[tank.side] = brain.decide(tank, self.rnd.tanks, self.rnd.walls)
            else:
                inputs[tank.side] = read_human_input(keys, FOUR_KEY_CONTROLS[tank.side])
        return inputs


def _countdown(screen, clock, rnd, humans, scores, round_number):
    frames = COUNTDOWN_SECONDS * FPS
    counter = FrameCounter(frames)

    def draw_frame(surface):
        draw.draw_field(surface, rnd)
        draw.draw_hud(surface, rnd.tanks, scores, round_number, ROUND_FRAMES)
        draw.draw_controls_panel(surface, humans, rnd.tanks)
        number = max(1, counter.remaining // FPS + 1)
        draw.draw_banner(surface, str(number))

    return run_phase(screen, clock, counter, draw_frame)


def _play_round(screen, clock, rnd, humans, scores, round_number):
    """Play one round. Returns (keep_going, winner_side_or_None)."""
    driver = RoundDriver(rnd, humans, {t.side: BotBrain() for t in rnd.tanks})

    def draw_frame(surface):
        draw.draw_field(surface, rnd)
        draw.draw_hud(surface, rnd.tanks, scores, round_number, rnd.frames_left)
        if driver.result is not None:
            winner = driver.result.winner
            if winner is None:
                draw.draw_banner(surface, "Draw!")
            else:
                tank = rnd.tanks[winner]
                draw.draw_banner(
                    surface, f"{tank.label} wins the round!", tank.color, 56
                )

    keep_going = run_phase(screen, clock, driver, draw_frame)
    winner = driver.result.winner if driver.result else None
    return keep_going, winner


def play_match(screen, clock, humans):
    """Play a whole match. Returns True to play again, False to leave the game."""
    scores = (0,) * side_count(humans)
    rounds_played = 0
    layout = None
    tanks = build_tanks(humans)
    while True:
        layout = pick_layout(random, layout)
        rnd = Round(tanks=build_tanks(humans), walls=layout_walls(layout))
        number = rounds_played + 1
        if not _countdown(screen, clock, rnd, humans, scores, number):
            return False
        keep_going, winner = _play_round(screen, clock, rnd, humans, scores, number)
        if not keep_going:
            return False
        scores = award_round(scores, winner)
        rounds_played += 1
        winners = match_outcome(scores, rounds_played)
        if winners is not None:
            break

    def draw_frame(surface):
        draw.draw_results(surface, tanks, scores, winners)

    return run_phase(screen, clock, lambda: False, draw_frame, accept_space=True)


def bounce_tanks_game(screen, num_players=2):
    """Entry point used by the menu. ESC returns; window close quits the app."""
    humans = clamp_players(num_players)
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()
    while play_match(screen, clock, humans):
        pass
