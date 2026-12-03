"""Pure Bounce Tanks rules: movement, shell bouncing, hits, rounds and the match."""

import math
import random
from dataclasses import dataclass, field, replace

from bounce_tanks.src.settings import (
    ARENA,
    FIRE_COOLDOWN,
    MAX_BOUNCES,
    MAX_ROUNDS,
    MAX_SHELLS_PER_TANK,
    MUZZLE_DISTANCE,
    ROUND_FRAMES,
    SHELL_RADIUS,
    SHELL_SPEED,
    SOLO_BOT_COUNT,
    SPAWN_POINTS,
    TANK_RADIUS,
    TANK_SPEED,
    TANK_TURN_SPEED,
    WINS_TO_TAKE_MATCH,
)
from utils.constants import PLAYER_COLORS


@dataclass(frozen=True)
class TankInput:
    """What one tank wants to do this frame. ``turn`` is -1, 0 or 1."""

    turn: int = 0
    drive: bool = False
    fire: bool = False


@dataclass
class Tank:
    side: int
    x: float
    y: float
    angle: float
    color: tuple
    label: str
    is_bot: bool = False
    alive: bool = True
    cooldown: int = 0


@dataclass(frozen=True)
class Shell:
    x: float
    y: float
    vx: float
    vy: float
    owner: int
    bounces: int = 0


def heading(angle):
    """Unit vector for an angle in degrees."""
    rad = math.radians(angle)
    return math.cos(rad), math.sin(rad)


def circle_blocked(x, y, radius, walls, arena=ARENA):
    """True if a circle leaves the arena or overlaps any wall rectangle."""
    if (
        x - radius < arena.left
        or x + radius > arena.right
        or y - radius < arena.top
        or y + radius > arena.bottom
    ):
        return True
    for wall in walls:
        nearest_x = min(max(x, wall.left), wall.right)
        nearest_y = min(max(y, wall.top), wall.bottom)
        if (x - nearest_x) ** 2 + (y - nearest_y) ** 2 < radius * radius:
            return True
    return False


def side_count(humans):
    """Total sides: humans plus bots so there are always at least two."""
    return humans + SOLO_BOT_COUNT if humans < 2 else humans


def angle_to_centre(x, y, arena=ARENA):
    """Angle in degrees from a point toward the arena centre."""
    cx, cy = arena.center
    return math.degrees(math.atan2(cy - y, cx - x)) % 360


def build_tanks(humans, rng=None):
    """Create one tank per side on randomly assigned spawn corners.

    Humans come first, then bots (labelled BOT 1, BOT 2, ...). Every tank faces
    the arena centre.
    """
    rng = rng or random
    sides = side_count(humans)
    spots = rng.sample(SPAWN_POINTS, sides)
    tanks = []
    for side, (x, y) in enumerate(spots):
        angle = angle_to_centre(x, y)
        is_bot = side >= humans
        label = f"BOT {side - humans + 1}" if is_bot else f"P{side + 1}"
        tanks.append(Tank(side, x, y, angle, PLAYER_COLORS[side], label, is_bot))
    return tanks


def move_tank(tank, tank_input, walls, arena=ARENA):
    """Turn and drive one tank in place; walls and edges stop it (per axis)."""
    tank.angle = (tank.angle + tank_input.turn * TANK_TURN_SPEED) % 360
    if not tank_input.drive:
        return
    dx, dy = heading(tank.angle)
    new_x = tank.x + dx * TANK_SPEED
    if not circle_blocked(new_x, tank.y, TANK_RADIUS, walls, arena):
        tank.x = new_x
    new_y = tank.y + dy * TANK_SPEED
    if not circle_blocked(tank.x, new_y, TANK_RADIUS, walls, arena):
        tank.y = new_y


def fire_shell(tank, shells, walls, arena=ARENA):
    """Try to fire. Returns a new Shell, or None (cooldown/limit/muzzle blocked)."""
    if not tank.alive or tank.cooldown > 0:
        return None
    if sum(1 for shell in shells if shell.owner == tank.side) >= MAX_SHELLS_PER_TANK:
        return None
    dx, dy = heading(tank.angle)
    # Refuse to fire into a wall right past the barrel: the shell would bounce
    # straight back into its owner.
    for extra in (0, SHELL_SPEED, 2 * SHELL_SPEED):
        reach = MUZZLE_DISTANCE + extra
        if circle_blocked(
            tank.x + dx * reach, tank.y + dy * reach, SHELL_RADIUS, walls, arena
        ):
            return None
    x = tank.x + dx * MUZZLE_DISTANCE
    y = tank.y + dy * MUZZLE_DISTANCE
    tank.cooldown = FIRE_COOLDOWN
    return Shell(x, y, dx * SHELL_SPEED, dy * SHELL_SPEED, tank.side)


def move_shell(shell, walls, arena=ARENA):
    """Advance a shell one frame, reflecting off walls and edges.

    A frame counts as one bounce even when both axes are blocked (a corner).
    Returns the new shell, or None once it hits something more than MAX_BOUNCES times.
    """
    x, y, vx, vy, bounces = shell.x, shell.y, shell.vx, shell.vy, shell.bounces
    bounced = False
    new_x = x + vx
    if circle_blocked(new_x, y, SHELL_RADIUS, walls, arena):
        vx = -vx
        bounced = True
    else:
        x = new_x
    new_y = y + vy
    if circle_blocked(x, new_y, SHELL_RADIUS, walls, arena):
        vy = -vy
        bounced = True
    else:
        y = new_y
    bounces += int(bounced)
    if bounces > MAX_BOUNCES:
        return None
    return replace(shell, x=x, y=y, vx=vx, vy=vy, bounces=bounces)


def shell_hits_tank(shell, tank):
    """A live tank is hit by any shell, except by its own fresh (un-bounced) shell."""
    if not tank.alive or (shell.owner == tank.side and shell.bounces == 0):
        return False
    reach = TANK_RADIUS + SHELL_RADIUS
    return (shell.x - tank.x) ** 2 + (shell.y - tank.y) ** 2 < reach * reach


@dataclass
class Round:
    """One round on one layout. Call ``step`` once per frame."""

    tanks: list
    walls: list
    arena: object = field(default_factory=lambda: ARENA)
    frames_left: int = ROUND_FRAMES
    shells: list = field(default_factory=list)

    def step(self, inputs):
        """Advance one frame. ``inputs`` maps tank side -> TankInput (may be empty)."""
        for tank in self.tanks:
            self._step_tank(tank, inputs.get(tank.side, TankInput()))
        self._step_shells()
        self.frames_left = max(0, self.frames_left - 1)
        if self.result() is not None:
            self.shells = []  # the round is decided; nothing else may die

    def _step_tank(self, tank, tank_input):
        if not tank.alive:
            return
        tank.cooldown = max(0, tank.cooldown - 1)
        move_tank(tank, tank_input, self.walls, self.arena)
        if tank_input.fire:
            shell = fire_shell(tank, self.shells, self.walls, self.arena)
            if shell is not None:
                self.shells.append(shell)

    def _step_shells(self):
        survivors = []
        for shell in self.shells:
            moved = move_shell(shell, self.walls, self.arena)
            if moved is None:
                continue
            victim = next((t for t in self.tanks if shell_hits_tank(moved, t)), None)
            if victim is None:
                survivors.append(moved)
            else:
                victim.alive = False
        self.shells = survivors

    def result(self):
        """Return None while running, else a RoundResult."""
        alive = [tank.side for tank in self.tanks if tank.alive]
        if len(alive) == 1:
            return RoundResult(winner=alive[0])
        if not alive or self.frames_left <= 0:
            return RoundResult(winner=None)
        return None


@dataclass(frozen=True)
class RoundResult:
    winner: int | None  # side index, or None for a draw


def award_round(scores, winner):
    """Return new scores with a win added for ``winner`` (None = draw, no change)."""
    if winner is None:
        return tuple(scores)
    return tuple(s + 1 if side == winner else s for side, s in enumerate(scores))


def match_outcome(scores, rounds_played):
    """Return None while the match goes on, else a tuple of winning sides.

    First to WINS_TO_TAKE_MATCH wins. After MAX_ROUNDS the leader wins; a shared
    lead gives several sides (a draw).
    """
    best = max(scores)
    if best >= WINS_TO_TAKE_MATCH or rounds_played >= MAX_ROUNDS:
        return tuple(side for side, s in enumerate(scores) if s == best)
    return None
