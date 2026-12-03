"""Round state and per-frame update (no display needed)."""

import math
from dataclasses import dataclass, replace

from hot_potato.src.arena import SPAWNS, resolve_static
from hot_potato.src.config import (
    ACCELERATION,
    BASE_SPEED,
    BOT_COLORS,
    CONTACT_SLACK,
    FLASH_MAX_HZ,
    FLASH_MIN_HZ,
    FUSE_MAX,
    FUSE_MIN,
    HOLDER_SPEED_BONUS,
    PASS_HOLD_DELAY,
    PASS_IMMUNITY,
    PLAYER_RADIUS,
)
from utils.constants import PLAYER_COLORS

TOTAL_RACERS = 3
SEPARATION_PASSES = 2
MAX_HUMANS = 3


@dataclass(frozen=True)
class Racer:
    x: float
    y: float
    color: tuple
    human: int | None = None  # index into controls/colours, None = bot
    vx: float = 0.0
    vy: float = 0.0

    @property
    def label(self):
        return "BOT" if self.human is None else f"P{self.human + 1}"


@dataclass(frozen=True)
class Round:
    racers: tuple
    holder: int
    fuse_left: float
    fuse_total: float
    immune: int | None = None
    immune_left: float = 0.0
    hold_left: float = 0.0  # while > 0 the holder cannot pass the bomb
    flash_phase: float = 0.0


def clamp_players(num_players):
    return max(1, min(MAX_HUMANS, int(num_players)))


def create_racers(num_players):
    """Humans first, bots fill up to three bodies so tag is always a triangle."""
    humans = clamp_players(num_players)
    racers = []
    for slot in range(TOTAL_RACERS):
        x, y = SPAWNS[slot]
        if slot < humans:
            racers.append(Racer(x, y, PLAYER_COLORS[slot], slot))
        else:
            racers.append(Racer(x, y, BOT_COLORS[slot - humans]))
    return tuple(racers)


def pick_fuse(rng):
    return rng.uniform(FUSE_MIN, FUSE_MAX)


def pick_holder(rng, count, exclude=None):
    return rng.choice([i for i in range(count) if i != exclude])


def new_round(racers, holder, fuse_total):
    return Round(racers, holder, fuse_total, fuse_total)


def flash_rate(elapsed):
    """Flashes per second, from time since the round began.

    Ramps up over the shortest possible fuse and then stays at full speed, so
    the flashing never gives away exactly when the bomb will pop.
    """
    progress = min(max(elapsed / FUSE_MIN, 0.0), 1.0)
    return FLASH_MIN_HZ + (FLASH_MAX_HZ - FLASH_MIN_HZ) * progress**2


def flash_on(rnd):
    return rnd.flash_phase % 1.0 < 0.5


def approach(value, target, max_delta):
    if abs(target - value) <= max_delta:
        return target
    return value + math.copysign(max_delta, target - value)


def move_racer(racer, direction, is_holder, dt):
    dx, dy = direction
    length = math.hypot(dx, dy)
    if length > 1.0:
        dx, dy = dx / length, dy / length
    speed = BASE_SPEED * (HOLDER_SPEED_BONUS if is_holder else 1.0)
    vx = approach(racer.vx, dx * speed, ACCELERATION * dt)
    vy = approach(racer.vy, dy * speed, ACCELERATION * dt)
    x, y = resolve_static(racer.x + vx * dt, racer.y + vy * dt, PLAYER_RADIUS)
    return replace(racer, x=x, y=y, vx=vx, vy=vy)


def separate_racers(racers, passes=SEPARATION_PASSES):
    """Push overlapping racers apart (they are solid, not ghosts).

    Repeats so that a push into a wall or obstacle is corrected on the next pass.
    """
    for _ in range(passes):
        racers = _separate_once(racers)
    return racers


def _separate_once(racers):
    pos = [[r.x, r.y] for r in racers]
    for i in range(len(pos)):
        for j in range(i + 1, len(pos)):
            dx, dy = pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]
            dist = math.hypot(dx, dy)
            overlap = 2 * PLAYER_RADIUS - dist
            if overlap <= 0:
                continue
            nx, ny = (dx / dist, dy / dist) if dist > 1e-6 else (1.0, 0.0)
            pos[i][0] -= nx * overlap / 2
            pos[i][1] -= ny * overlap / 2
            pos[j][0] += nx * overlap / 2
            pos[j][1] += ny * overlap / 2
    settled = []
    for racer, (x, y) in zip(racers, pos, strict=True):
        x, y = resolve_static(x, y, PLAYER_RADIUS)
        settled.append(replace(racer, x=x, y=y))
    return tuple(settled)


def find_pass_target(rnd):
    """Nearest racer the holder is touching who is not pass-immune, or None."""
    if rnd.hold_left > 0:
        return None
    holder = rnd.racers[rnd.holder]
    best, best_dist = None, 2 * PLAYER_RADIUS + CONTACT_SLACK
    for i, other in enumerate(rnd.racers):
        if i == rnd.holder or (i == rnd.immune and rnd.immune_left > 0):
            continue
        dist = math.hypot(other.x - holder.x, other.y - holder.y)
        if dist <= best_dist:
            best, best_dist = i, dist
    return best


def step_round(rnd, directions, dt):
    """Advance one frame. Returns ``(round, popped)``."""
    racers = tuple(
        move_racer(r, d, i == rnd.holder, dt)
        for i, (r, d) in enumerate(zip(rnd.racers, directions, strict=True))
    )
    rnd = replace(
        rnd,
        racers=racers,
        immune_left=max(0.0, rnd.immune_left - dt),
        hold_left=max(0.0, rnd.hold_left - dt),
        fuse_left=rnd.fuse_left - dt,
        flash_phase=rnd.flash_phase + flash_rate(rnd.fuse_total - rnd.fuse_left) * dt,
    )
    if rnd.fuse_left <= 0:  # a pop beats a pass landing in the same frame
        return replace(rnd, racers=separate_racers(rnd.racers)), True
    target = find_pass_target(rnd)
    if target is not None:
        rnd = replace(
            rnd,
            holder=target,
            immune=rnd.holder,
            immune_left=PASS_IMMUNITY,
            hold_left=PASS_HOLD_DELAY,
        )
    rnd = replace(rnd, racers=separate_racers(rnd.racers))
    return rnd, False
