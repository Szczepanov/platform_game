"""Computer painter: heads for pick-ups nearby, else the nearest tile not its colour."""

import random

from paint_party.src.settings import (
    BOT_HESITATE_CHANCE,
    BOT_HESITATE_FRAMES,
    BOT_NOISE,
    BOT_PICKUP_RANGE,
    UNPAINTED,
)


def manhattan(col, row, other_col, other_row):
    return abs(col - other_col) + abs(row - other_row)


class PaintBot:
    """Decision maker returning a (dx, dy) move; call only when the painter can step."""

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.pause_frames = 0

    def choose_target(self, painter, party):
        """Return the (col, row) tile this bot wants to reach, or None."""
        pickup = self._nearest_pickup(painter, party)
        if pickup is not None:
            return pickup
        return self._nearest_foreign_tile(painter, party.board)

    def decide(self, painter, party):
        if self.pause_frames > 0:
            self.pause_frames -= 1
            return (0, 0)
        if self.rng.random() < BOT_HESITATE_CHANCE:
            self.pause_frames = BOT_HESITATE_FRAMES - 1
            return (0, 0)
        target = self.choose_target(painter, party)
        if target is None:
            return (0, 0)
        return self._step_toward(painter, target)

    def _nearest_pickup(self, painter, party):
        best = None
        best_dist = BOT_PICKUP_RANGE + 1
        for pickup in party.pickups:
            dist = manhattan(painter.col, painter.row, pickup.col, pickup.row)
            if dist < best_dist:
                best, best_dist = (pickup.col, pickup.row), dist
        return best

    def _nearest_foreign_tile(self, painter, board):
        best = None
        best_score = None
        for index, owner in enumerate(board.owners):
            col, row = index % board.cols, index // board.cols
            if owner == painter.side or (col, row) == (painter.col, painter.row):
                continue
            score = manhattan(painter.col, painter.row, col, row)
            if owner != UNPAINTED:
                score += 0.5  # slight preference for empty tiles over stealing
            score += self.rng.random() * BOT_NOISE
            if best_score is None or score < best_score:
                best, best_score = (col, row), score
        return best

    def _step_toward(self, painter, target):
        dx, dy = target[0] - painter.col, target[1] - painter.row
        step_h = ((dx > 0) - (dx < 0), 0)
        step_v = (0, (dy > 0) - (dy < 0))
        if dx == 0:
            return step_v
        if dy == 0:
            return step_h
        if abs(dx) == abs(dy):
            return step_h if self.rng.random() < 0.5 else step_v
        return step_h if abs(dx) > abs(dy) else step_v
