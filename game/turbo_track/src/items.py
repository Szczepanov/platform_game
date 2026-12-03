"""Item rolling (with catch-up), crates, oil slicks and bouncy balls."""

import math
from dataclasses import dataclass

from turbo_track.src.settings import (
    BALL_GRACE,
    BALL_LIFETIME,
    BALL_MAX_BOUNCES,
    BALL_MUZZLE,
    BALL_RADIUS,
    BALL_SPEED,
    CRATE_RADIUS,
    CRATE_RESPAWN,
    ITEM_WEIGHTS,
    KART_RADIUS,
    OIL_DROP_DISTANCE,
    OIL_GRACE,
    OIL_LIFETIME,
    OIL_RADIUS,
    PLAY_BOTTOM,
    PLAY_LEFT,
    PLAY_RIGHT,
    PLAY_TOP,
)

TURBO = "turbo"
OIL = "oil"
BALL = "ball"
SHIELD = "shield"
ITEM_NAMES = (TURBO, OIL, BALL, SHIELD)


@dataclass
class Crate:
    x: float
    y: float
    respawn: float = 0.0

    @property
    def available(self):
        return self.respawn <= 0


@dataclass
class Oil:
    x: float
    y: float
    owner: int
    age: float = 0.0
    alive: bool = True


@dataclass
class Ball:
    x: float
    y: float
    vx: float
    vy: float
    owner: int
    age: float = 0.0
    bounces: int = 0
    alive: bool = True


def item_weights(rank, count):
    """Weights per item for a kart at ``rank`` (0 = leader) in a field of ``count``."""
    frac = rank / (count - 1) if count > 1 else 0.0
    return {
        name: lead + (back - lead) * frac for name, (lead, back) in ITEM_WEIGHTS.items()
    }


def roll_item(rank, count, rng):
    weights = item_weights(rank, count)
    return rng.choices(ITEM_NAMES, weights=[weights[n] for n in ITEM_NAMES])[0]


def try_pickup_crate(kart, crate):
    """Give the kart a rolled item. Returns True when the crate was taken."""
    near = (kart.x - crate.x) ** 2 + (kart.y - crate.y) ** 2
    return crate.available and near <= (KART_RADIUS + CRATE_RADIUS) ** 2


def tick_crate(crate, dt):
    crate.respawn = max(0.0, crate.respawn - dt)


def take_crate(crate):
    crate.respawn = CRATE_RESPAWN


def drop_oil(kart):
    back = OIL_DROP_DISTANCE
    return Oil(
        kart.x - math.cos(kart.heading) * back,
        kart.y - math.sin(kart.heading) * back,
        kart.index,
    )


def fire_ball(kart):
    dx, dy = math.cos(kart.heading), math.sin(kart.heading)
    return Ball(
        kart.x + dx * BALL_MUZZLE,
        kart.y + dy * BALL_MUZZLE,
        dx * BALL_SPEED,
        dy * BALL_SPEED,
        kart.index,
    )


def oil_touches(oil, kart):
    if oil.owner == kart.index and oil.age < OIL_GRACE:
        return False
    return (oil.x - kart.x) ** 2 + (oil.y - kart.y) ** 2 <= (
        OIL_RADIUS + KART_RADIUS * 0.6
    ) ** 2


def ball_touches(ball, kart):
    if ball.owner == kart.index and ball.age < BALL_GRACE:
        return False
    return (ball.x - kart.x) ** 2 + (ball.y - kart.y) ** 2 <= (
        BALL_RADIUS + KART_RADIUS
    ) ** 2


def tick_oil(oil, dt):
    oil.age += dt
    if oil.age > OIL_LIFETIME:
        oil.alive = False


def step_ball(ball, track, dt):
    """Move a ball; reflect off the track edge, die after too many bounces."""
    ball.age += dt
    nx, ny = ball.x + ball.vx * dt, ball.y + ball.vy * dt
    if track.on_track(nx, ny):
        ball.x, ball.y = nx, ny
    else:
        _bounce(ball, track, nx, ny)
    off_screen = not (
        PLAY_LEFT < ball.x < PLAY_RIGHT and PLAY_TOP < ball.y < PLAY_BOTTOM
    )
    if ball.bounces > BALL_MAX_BOUNCES or ball.age > BALL_LIFETIME or off_screen:
        ball.alive = False


def _bounce(ball, track, nx, ny):
    """Reflect when heading out of the road; otherwise keep moving (spawned outside)."""
    ox, oy = track.edge_normal(nx, ny)
    along = ball.vx * ox + ball.vy * oy
    if along > 0:
        ball.vx -= 2 * along * ox
        ball.vy -= 2 * along * oy
        ball.bounces += 1
    else:
        ball.x, ball.y = nx, ny
