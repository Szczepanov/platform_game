"""Kart state and arcade physics (no pygame; fixed-timestep friendly)."""

import math
from dataclasses import dataclass

from turbo_track.src.settings import (
    ACCELERATION,
    BOOST_SPEED,
    BOOST_TIME,
    BRAKE_SPEED,
    CRUISE_SPEED,
    DECELERATION,
    GRASS_SPEED,
    INVULN_AFTER_SPIN,
    MUD_FACTOR,
    PLAY_BOTTOM,
    PLAY_LEFT,
    PLAY_RIGHT,
    PLAY_TOP,
    SHIELD_BLOCK_INVULN,
    SPIN_RATE,
    SPIN_SPEED,
    SPIN_TIME,
    TURBO_SPEED,
    TURBO_TIME,
    TURN_RATE,
)


@dataclass(frozen=True)
class Controls:
    """One frame of input. ``use_item`` is a key-press edge, not a held state."""

    steer: int = 0
    brake: bool = False
    use_item: bool = False


IDLE = Controls()


@dataclass(frozen=True)
class Surface:
    on_track: bool = True
    mud: bool = False
    boost: bool = False


@dataclass
class Kart:
    index: int
    label: str
    color: tuple
    is_bot: bool
    x: float
    y: float
    heading: float
    speed: float = 0.0
    spin_timer: float = 0.0
    spin_angle: float = 0.0
    invuln: float = 0.0
    turbo_timer: float = 0.0
    boost_timer: float = 0.0
    shield: bool = False
    item: str = None
    item_age: float = 0.0
    gates_done: int = 0
    arc: float = 0.0  # unwrapped distance along the lap (0 = start line)
    arc_s: float = 0.0  # arc position within the loop, for delta tracking
    driven: float = 0.0  # distance driven since the arc was last trusted
    seg: int = 0  # centreline segment hint for projecting the kart
    finish_time: float = None
    on_track: bool = True
    prev: tuple = None

    def __post_init__(self):
        if self.prev is None:
            self.prev = (self.x, self.y)

    @property
    def finished(self):
        return self.finish_time is not None

    @property
    def spinning(self):
        return self.spin_timer > 0


def target_speed(kart, brake, surface):
    """Speed the kart is trying to reach this frame."""
    if kart.spinning:
        return SPIN_SPEED
    if brake:
        target = BRAKE_SPEED
    elif kart.turbo_timer > 0:
        target = TURBO_SPEED
    elif kart.boost_timer > 0:
        target = BOOST_SPEED
    else:
        target = CRUISE_SPEED
    if not surface.on_track:
        target = min(target, GRASS_SPEED)
    if surface.mud:
        target *= MUD_FACTOR
    return target


def step_kart(kart, controls, surface, dt):
    """Advance one kart by ``dt`` seconds."""
    kart.on_track = surface.on_track
    if surface.boost:
        kart.boost_timer = BOOST_TIME
    if kart.spinning:
        kart.spin_angle += SPIN_RATE * dt
    else:
        kart.spin_angle = 0.0
        kart.heading += controls.steer * TURN_RATE * dt
    goal = target_speed(kart, controls.brake, surface)
    if kart.speed < goal:
        kart.speed = min(goal, kart.speed + ACCELERATION * dt)
    else:
        kart.speed = max(goal, kart.speed - DECELERATION * dt)
    kart.x += math.cos(kart.heading) * kart.speed * dt
    kart.y += math.sin(kart.heading) * kart.speed * dt
    tick_timers(kart, dt)


def tick_timers(kart, dt):
    kart.spin_timer = max(0.0, kart.spin_timer - dt)
    kart.invuln = max(0.0, kart.invuln - dt)
    kart.turbo_timer = max(0.0, kart.turbo_timer - dt)
    kart.boost_timer = max(0.0, kart.boost_timer - dt)
    kart.item_age = kart.item_age + dt if kart.item else 0.0


def clamp_to_play_area(kart, radius):
    """Keep the kart on screen (the track's outer edges are always on screen)."""
    kart.x = max(PLAY_LEFT + radius, min(PLAY_RIGHT - radius, kart.x))
    kart.y = max(PLAY_TOP + radius, min(PLAY_BOTTOM - radius, kart.y))


def start_turbo(kart):
    kart.turbo_timer = TURBO_TIME


def hit_kart(kart):
    """Try to spin a kart out. Returns "spin", "blocked" or "ignored"."""
    if kart.invuln > 0 or kart.finished:
        return "ignored"
    if kart.shield:
        kart.shield = False
        kart.invuln = SHIELD_BLOCK_INVULN
        return "blocked"
    kart.spin_timer = SPIN_TIME
    kart.invuln = SPIN_TIME + INVULN_AFTER_SPIN
    kart.turbo_timer = 0.0
    kart.boost_timer = 0.0
    return "spin"
