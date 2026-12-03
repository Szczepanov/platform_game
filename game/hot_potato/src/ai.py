"""Bot brain: the holder chases the nearest runner, everyone else flees."""

import math

from hot_potato.src.arena import is_blocked
from hot_potato.src.config import (
    ARENA_BOTTOM,
    ARENA_LEFT,
    ARENA_RIGHT,
    ARENA_TOP,
    BOT_HEAD_ON_LIMIT,
    BOT_LOOKAHEAD,
    BOT_SPEED_FACTOR,
    BOT_STEER_ANGLES_DEG,
    BOT_WALL_MARGIN,
    BOT_WALL_WEIGHT,
    PLAYER_RADIUS,
)

ARENA_CENTER = ((ARENA_LEFT + ARENA_RIGHT) / 2, (ARENA_TOP + ARENA_BOTTOM) / 2)


def unit(dx, dy):
    length = math.hypot(dx, dy)
    return (0.0, 0.0) if length < 1e-9 else (dx / length, dy / length)


def rotate(vec, degrees):
    angle = math.radians(degrees)
    cos, sin = math.cos(angle), math.sin(angle)
    return vec[0] * cos - vec[1] * sin, vec[0] * sin + vec[1] * cos


def nearest_target(rnd, me):
    """Closest racer to tag, skipping the one that is pass-immune if possible."""
    mine = rnd.racers[me]
    others = [i for i in range(len(rnd.racers)) if i != me]
    open_targets = [i for i in others if not (i == rnd.immune and rnd.immune_left > 0)]
    pool = open_targets or others
    return min(
        pool,
        key=lambda i: math.hypot(rnd.racers[i].x - mine.x, rnd.racers[i].y - mine.y),
    )


def wall_repulsion(x, y):
    """Push away from the arena walls, stronger the closer we are."""

    def push(distance):
        return max(0.0, (BOT_WALL_MARGIN - distance) / BOT_WALL_MARGIN)

    return (
        push(x - ARENA_LEFT) - push(ARENA_RIGHT - x),
        push(y - ARENA_TOP) - push(ARENA_BOTTOM - y),
    )


def steer_clear(x, y, desired):
    """Rotate ``desired`` until a step ahead is free of walls and obstacles."""
    if desired == (0.0, 0.0):
        return desired
    for degrees in BOT_STEER_ANGLES_DEG:
        dx, dy = rotate(desired, degrees)
        probe_x, probe_y = x + dx * BOT_LOOKAHEAD, y + dy * BOT_LOOKAHEAD
        if not is_blocked(probe_x, probe_y, PLAYER_RADIUS):
            return dx, dy
    return desired


def chase_direction(rnd, me):
    mine = rnd.racers[me]
    target = rnd.racers[nearest_target(rnd, me)]
    return unit(target.x - mine.x, target.y - mine.y)


def slide_along_wall(away, wall, x, y):
    """Drop the part of ``away`` that points into a wall; slide along it instead."""
    wall_dir = unit(*wall)
    into = away[0] * wall_dir[0] + away[1] * wall_dir[1]
    if into >= 0:
        return away
    slid = (away[0] - into * wall_dir[0], away[1] - into * wall_dir[1])
    if math.hypot(*slid) >= BOT_HEAD_ON_LIMIT:
        return slid
    tangent = (-wall_dir[1], wall_dir[0])  # head-on: pick the way to open space
    to_centre = (ARENA_CENTER[0] - x, ARENA_CENTER[1] - y)
    if tangent[0] * to_centre[0] + tangent[1] * to_centre[1] < 0:
        tangent = (-tangent[0], -tangent[1])
    return tangent


def flee_direction(rnd, me):
    mine, holder = rnd.racers[me], rnd.racers[rnd.holder]
    away = unit(mine.x - holder.x, mine.y - holder.y)
    wall = wall_repulsion(mine.x, mine.y)
    if wall != (0.0, 0.0):
        away = slide_along_wall(away, wall, mine.x, mine.y)
    return unit(
        away[0] + wall[0] * BOT_WALL_WEIGHT, away[1] + wall[1] * BOT_WALL_WEIGHT
    )


def bot_direction(rnd, me):
    """Movement vector for the bot at index ``me`` (length <= 1)."""
    mine = rnd.racers[me]
    desired = chase_direction(rnd, me) if rnd.holder == me else flee_direction(rnd, me)
    dx, dy = steer_clear(mine.x, mine.y, desired)
    return dx * BOT_SPEED_FACTOR, dy * BOT_SPEED_FACTOR
