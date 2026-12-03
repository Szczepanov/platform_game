"""Paint Party game loop: countdown, 60 s round with live bars, results screen."""

import random

import pygame

from paint_party.src import draw
from paint_party.src.ai import PaintBot
from paint_party.src.logic import Party, build_painters, winners_by_tiles
from paint_party.src.settings import COUNTDOWN_SECONDS, TITLE
from utils.constants import FOUR_KEY_CONTROLS, FPS
from utils.runtime import quit_app

MAX_HUMANS = 3
MIN_HUMANS = 1
END_PAUSE_FRAMES = FPS


def clamp_players(num_players):
    return max(MIN_HUMANS, min(MAX_HUMANS, int(num_players)))


def read_move(keys, controls):
    """Held direction as (dx, dy); opposite keys cancel out."""
    dx = int(bool(keys[controls["right"]])) - int(bool(keys[controls["left"]]))
    dy = int(bool(keys[controls["down"]])) - int(bool(keys[controls["up"]]))
    return dx, dy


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


class PartyDriver:
    """Feeds human and bot moves into a Party, then waits briefly at the end."""

    def __init__(self, party, brains):
        self.party = party
        self.brains = brains
        self.pause_left = END_PAUSE_FRAMES

    def __call__(self):
        if self.party.finished:
            self.pause_left -= 1
            return self.pause_left <= 0
        self.party.step(self._collect_moves())
        return False

    def _collect_moves(self):
        keys = pygame.key.get_pressed()
        moves = {}
        for painter in self.party.painters:
            if painter.is_bot:
                if painter.ready_next_frame():
                    moves[painter.side] = self.brains[painter.side].decide(
                        painter, self.party
                    )
            else:
                moves[painter.side] = read_move(keys, FOUR_KEY_CONTROLS[painter.side])
        return moves


def _countdown(screen, clock, party, humans):
    counter = FrameCounter(COUNTDOWN_SECONDS * FPS)

    def draw_frame(surface):
        draw.draw_board(surface, party)
        draw.draw_hud(surface, party)
        draw.draw_controls_panel(surface, humans, party.painters)
        draw.draw_banner(surface, str(max(1, counter.remaining // FPS + 1)))

    return run_phase(screen, clock, counter, draw_frame)


def _play(screen, clock, party):
    driver = PartyDriver(party, {p.side: PaintBot() for p in party.painters})

    def draw_frame(surface):
        draw.draw_board(surface, party)
        draw.draw_hud(surface, party)
        if party.finished:
            draw.draw_banner(surface, "TIME!")

    return run_phase(screen, clock, driver, draw_frame)


def play_match(screen, clock, humans):
    """Play one countdown + round + results. True means play again."""
    party = Party(painters=build_painters(humans), rng=random.Random())
    if not _countdown(screen, clock, party, humans):
        return False
    if not _play(screen, clock, party):
        return False
    counts = party.counts()
    winners = winners_by_tiles(counts)
    cells = party.board.cols * party.board.rows

    def draw_frame(surface):
        draw.draw_results(surface, party.painters, counts, cells, winners)

    return run_phase(screen, clock, lambda: False, draw_frame, accept_space=True)


def paint_party_game(screen, num_players=2):
    """Entry point used by the menu. ESC returns; window close quits the app."""
    humans = clamp_players(num_players)
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()
    while play_match(screen, clock, humans):
        pass
