"""Pure Paint Party rules: board ownership, painters, pick-ups, winners.

Collision rule: painters never block or hurt each other. They may share a tile and
walk through one another; whoever steps onto a tile paints it last.
"""

from dataclasses import dataclass, field

from paint_party.src.settings import (
    BASE_STEP_INTERVAL,
    BOMB_RADIUS,
    BOT_STEP_INTERVAL,
    FREEZE_FRAMES,
    FROZEN_INTERVAL_FACTOR,
    GRID_COLS,
    GRID_ROWS,
    MAX_PICKUPS,
    PICKUP_BOMB,
    PICKUP_FREEZE,
    PICKUP_KINDS,
    PICKUP_LIFETIME,
    PICKUP_ROLLER,
    PICKUP_SPAWN_FRAMES,
    ROLLER_FRAMES,
    ROLLER_INTERVAL_FACTOR,
    ROUND_FRAMES,
    SOLO_BOT_COUNT,
    START_TILES,
    UNPAINTED,
)
from utils.constants import PLAYER_COLORS


def side_count(humans):
    """Humans plus bots so there are always at least two sides."""
    return humans + SOLO_BOT_COUNT if humans < 2 else humans


class Board:
    """Tile ownership grid. Values are side indices or UNPAINTED."""

    def __init__(self, cols=GRID_COLS, rows=GRID_ROWS):
        self.cols = cols
        self.rows = rows
        self.owners = [UNPAINTED] * (cols * rows)

    def in_bounds(self, col, row):
        return 0 <= col < self.cols and 0 <= row < self.rows

    def owner(self, col, row):
        return self.owners[row * self.cols + col]

    def paint(self, col, row, side):
        if self.in_bounds(col, row):
            self.owners[row * self.cols + col] = side

    def paint_area(self, col, row, radius, side):
        """Paint a (2*radius+1) square centred on a tile; edges are clipped."""
        for r in range(row - radius, row + radius + 1):
            for c in range(col - radius, col + radius + 1):
                self.paint(c, r, side)

    def counts(self, sides):
        """Tiles owned per side (list indexed by side)."""
        totals = [0] * sides
        for owner in self.owners:
            if owner != UNPAINTED:
                totals[owner] += 1
        return totals


@dataclass
class Painter:
    side: int
    col: int
    row: int
    color: tuple
    label: str
    is_bot: bool = False
    cooldown: int = 0
    roller_frames: int = 0
    frozen_frames: int = 0

    def step_interval(self):
        """Frames between steps, shortened by a roller and doubled when frozen."""
        interval = BOT_STEP_INTERVAL if self.is_bot else BASE_STEP_INTERVAL
        if self.roller_frames > 0:
            interval *= ROLLER_INTERVAL_FACTOR
        if self.frozen_frames > 0:
            interval *= FROZEN_INTERVAL_FACTOR
        return max(1, round(interval))

    def can_move(self):
        return self.cooldown <= 0

    def ready_next_frame(self):
        """True if a move attempted in the next ``Party.step`` will be allowed.

        ``Party.step`` ticks the cooldown before trying to move, so a controller
        that decides *before* the step (the bots) must check this, not can_move.
        """
        return self.cooldown <= 1


@dataclass
class Pickup:
    kind: str
    col: int
    row: int
    frames_left: int = PICKUP_LIFETIME


def build_painters(humans):
    painters = []
    for side in range(side_count(humans)):
        col, row = START_TILES[side]
        is_bot = side >= humans
        label = f"BOT {side - humans + 1}" if is_bot else f"P{side + 1}"
        painters.append(Painter(side, col, row, PLAYER_COLORS[side], label, is_bot))
    return painters


def winners_by_tiles(counts):
    """Sides with the most tiles. More than one means a draw."""
    best = max(counts)
    return tuple(side for side, n in enumerate(counts) if n == best)


@dataclass
class Party:
    """One timed round. Call ``step`` once per frame."""

    painters: list
    rng: object
    board: Board = field(default_factory=Board)
    pickups: list = field(default_factory=list)
    frames_left: int = ROUND_FRAMES
    spawn_timer: int = 0

    def __post_init__(self):
        self.spawn_timer = self.rng.randint(*PICKUP_SPAWN_FRAMES)
        for painter in self.painters:
            self.board.paint(painter.col, painter.row, painter.side)

    def counts(self):
        return self.board.counts(len(self.painters))

    @property
    def finished(self):
        return self.frames_left <= 0

    def step(self, moves):
        """Advance a frame. ``moves`` maps side -> (dx, dy) with each in -1, 0, 1."""
        if self.finished:
            return
        for painter in self.painters:
            self._tick_painter(painter)
            dx, dy = moves.get(painter.side, (0, 0))
            self._try_move(painter, dx, dy)
        self._update_pickups()
        self.frames_left -= 1

    def _tick_painter(self, painter):
        painter.cooldown = max(0, painter.cooldown - 1)
        painter.roller_frames = max(0, painter.roller_frames - 1)
        painter.frozen_frames = max(0, painter.frozen_frames - 1)

    def _try_move(self, painter, dx, dy):
        if (dx, dy) == (0, 0) or not painter.can_move():
            return
        # No diagonals: try horizontal first, then vertical (so holding two
        # arrows against an edge still slides along it).
        for step_dx, step_dy in ((dx, 0), (0, dy)):
            col, row = painter.col + step_dx, painter.row + step_dy
            if (step_dx, step_dy) != (0, 0) and self.board.in_bounds(col, row):
                break
        else:
            return
        painter.col, painter.row = col, row
        painter.cooldown = painter.step_interval()
        self.board.paint(col, row, painter.side)
        self._collect_pickup(painter)

    def _collect_pickup(self, painter):
        for pickup in self.pickups:
            if (pickup.col, pickup.row) == (painter.col, painter.row):
                self.pickups.remove(pickup)
                apply_pickup(self, painter, pickup.kind)
                return

    def _update_pickups(self):
        for pickup in self.pickups:
            pickup.frames_left -= 1
        self.pickups = [p for p in self.pickups if p.frames_left > 0]
        self.spawn_timer -= 1
        if self.spawn_timer <= 0:
            self.spawn_timer = self.rng.randint(*PICKUP_SPAWN_FRAMES)
            self._spawn_pickup()

    def _spawn_pickup(self):
        if len(self.pickups) >= MAX_PICKUPS:
            return
        taken = {(p.col, p.row) for p in self.pickups}
        taken.update((p.col, p.row) for p in self.painters)
        col = self.rng.randrange(self.board.cols)
        row = self.rng.randrange(self.board.rows)
        if (col, row) not in taken:
            kind = self.rng.choice(PICKUP_KINDS)
            self.pickups.append(Pickup(kind, col, row))


def apply_pickup(party, painter, kind):
    """Apply a pick-up's effect for ``painter``."""
    if kind == PICKUP_BOMB:
        party.board.paint_area(painter.col, painter.row, BOMB_RADIUS, painter.side)
    elif kind == PICKUP_ROLLER:
        painter.roller_frames = ROLLER_FRAMES
    elif kind == PICKUP_FREEZE:
        for other in party.painters:
            if other.side != painter.side:
                other.frozen_frames = FREEZE_FRAMES
