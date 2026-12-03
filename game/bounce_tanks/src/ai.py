"""Computer-controlled tank: aims at the nearest enemy, drives, fires when lined up."""

import math
import random

from bounce_tanks.src.logic import TankInput, circle_blocked, heading
from bounce_tanks.src.settings import (
    ARENA,
    BOT_AIM_TOLERANCE,
    BOT_DRIVE_CONE,
    BOT_EVADE_FRAMES,
    BOT_FIRE_CHANCE,
    BOT_FREE_FRAMES_RESET,
    BOT_KEEP_DISTANCE,
    BOT_LOOKAHEAD,
    BOT_NO_SIGHT_FRAMES,
    BOT_STUCK_LIMIT,
    BOT_WAYPOINT_FRAMES,
    BOT_WAYPOINT_REACHED,
    BOT_WAYPOINT_TRIES,
    TANK_RADIUS,
    TANK_TURN_SPEED,
)


def angle_difference(target, current):
    """Signed shortest rotation (degrees, -180..180) from ``current`` to ``target``."""
    return (target - current + 180) % 360 - 180


def has_line_of_sight(start, end, walls):
    """True if the straight segment between two points crosses no wall."""
    p1 = (int(start[0]), int(start[1]))
    p2 = (int(end[0]), int(end[1]))
    return all(not wall.clipline(p1, p2) for wall in walls)


def nearest_enemy(tank, tanks):
    """The closest living tank that is not ``tank`` (or None)."""
    enemies = [t for t in tanks if t.alive and t.side != tank.side]
    if not enemies:
        return None
    return min(enemies, key=lambda t: (t.x - tank.x) ** 2 + (t.y - tank.y) ** 2)


class BotBrain:
    """Per-bot decision maker with a little state to get unstuck from walls.

    When the way to the target keeps being blocked by a wall, the bot gives up on
    that target for a while and heads for a random waypoint instead.
    """

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.evade_frames = 0
        self.evade_turn = 1
        self.block_count = 0
        self.free_frames = 0
        self.waypoint = None
        self.waypoint_frames = 0
        self.no_sight_frames = 0

    def decide(self, tank, tanks, walls, arena=ARENA):
        """Return a TankInput for ``tank`` given every tank on the field."""
        target = nearest_enemy(tank, tanks)
        if not tank.alive or target is None:
            return TankInput()
        blocked = self._blocked_ahead(tank, walls, arena)
        self._track_blocking(blocked)
        if self.evade_frames > 0:
            self.evade_frames -= 1
            return TankInput(turn=self.evade_turn, drive=not blocked)
        if blocked:
            return self._start_evading(tank, walls, arena)
        if self.waypoint is not None:
            return self._head_for_waypoint(tank)
        return self._chase(tank, target, walls, arena)

    def _track_blocking(self, blocked):
        self.free_frames = 0 if blocked else self.free_frames + 1
        if self.free_frames >= BOT_FREE_FRAMES_RESET:
            self.block_count = 0

    def _start_evading(self, tank, walls, arena):
        self.block_count += 1
        self.evade_frames = self.rng.randint(*BOT_EVADE_FRAMES)
        self.evade_turn = self.rng.choice((-1, 1))
        if self.block_count >= BOT_STUCK_LIMIT:
            self.block_count = 0
            self.waypoint = self._pick_waypoint(tank, walls, arena)
            self.waypoint_frames = BOT_WAYPOINT_FRAMES
        return TankInput(turn=self.evade_turn)

    def _pick_waypoint(self, tank, walls, arena):
        """A random free spot, preferring one the tank can see."""
        point = (tank.x, tank.y)
        for _ in range(BOT_WAYPOINT_TRIES):
            point = (
                self.rng.uniform(arena.left + 40, arena.right - 40),
                self.rng.uniform(arena.top + 40, arena.bottom - 40),
            )
            if not circle_blocked(*point, TANK_RADIUS, walls, arena) and (
                has_line_of_sight((tank.x, tank.y), point, walls)
            ):
                break
        return point

    def _head_for_waypoint(self, tank):
        self.waypoint_frames -= 1
        dx, dy = self.waypoint[0] - tank.x, self.waypoint[1] - tank.y
        if self.waypoint_frames <= 0 or math.hypot(dx, dy) < BOT_WAYPOINT_REACHED:
            self.waypoint = None
        turn, drive, _ = _aim(tank, dx, dy)
        return TankInput(turn=turn, drive=drive)

    def _chase(self, tank, target, walls, arena):
        dx, dy = target.x - tank.x, target.y - tank.y
        turn, drive, diff = _aim(tank, dx, dy)
        sees = has_line_of_sight((tank.x, tank.y), (target.x, target.y), walls)
        self.no_sight_frames = 0 if sees else self.no_sight_frames + 1
        if self.no_sight_frames >= BOT_NO_SIGHT_FRAMES:
            # A wall separates us: go somewhere else instead of staring at it.
            self.no_sight_frames = 0
            self.waypoint = self._pick_waypoint(tank, walls, arena)
            self.waypoint_frames = BOT_WAYPOINT_FRAMES
        # Only hold back at close range when there is a clear shot.
        drive = drive and (not sees or math.hypot(dx, dy) > BOT_KEEP_DISTANCE)
        fire = (
            abs(diff) <= BOT_AIM_TOLERANCE
            and sees
            and self.rng.random() < BOT_FIRE_CHANCE
        )
        return TankInput(turn=turn, drive=drive, fire=fire)

    @staticmethod
    def _blocked_ahead(tank, walls, arena):
        dx, dy = heading(tank.angle)
        reach = TANK_RADIUS + BOT_LOOKAHEAD
        return circle_blocked(
            tank.x + dx * reach, tank.y + dy * reach, TANK_RADIUS // 2, walls, arena
        )


def _aim(tank, dx, dy):
    """(turn, drive, angle error) for steering ``tank`` toward an offset."""
    diff = angle_difference(math.degrees(math.atan2(dy, dx)), tank.angle)
    turn = 0 if abs(diff) <= TANK_TURN_SPEED else (1 if diff > 0 else -1)
    return turn, abs(diff) < BOT_DRIVE_CONE, diff
