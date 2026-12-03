"""Pure ball and blob physics. Nothing here touches pygame or the display."""

import math
from dataclasses import dataclass, replace

from blob_volley.src.config import (
    BALL_GRAVITY,
    BALL_MAX_SPEED,
    BALL_RADIUS,
    BLOB_GRAVITY,
    BLOB_JUMP_SPEED,
    BLOB_RESTITUTION,
    BLOB_SPEED,
    BLOB_VELOCITY_TRANSFER,
    GROUND_Y,
    LEFT,
    MIN_HIT_SPEED,
    NET_BOTTOM_Y,
    NET_LEFT,
    NET_RESTITUTION,
    NET_RIGHT,
    NET_ROLL_OFF_SPEED,
    NET_TOP,
    NET_X,
    RIGHT,
    WALL_RESTITUTION,
)
from utils.constants import SCREEN_WIDTH


@dataclass(frozen=True)
class Ball:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0


@dataclass(frozen=True)
class Blob:
    x: float
    y: float
    radius: float
    side: int
    color: tuple = (255, 255, 255)
    human: int | None = None  # index into the control/colour tables, None = bot
    vx: float = 0.0
    vy: float = 0.0

    @property
    def label(self):
        return "BOT" if self.human is None else f"P{self.human + 1}"


@dataclass(frozen=True)
class BlobInput:
    move: float = 0.0  # -1 (left) .. 1 (right)
    jump: bool = False


def side_of(x):
    return LEFT if x < NET_X else RIGHT


def blob_x_limits(side, radius):
    """Horizontal range a blob centre may occupy: its own half of the court."""
    if side == LEFT:
        return radius, NET_LEFT - radius
    return NET_RIGHT + radius, SCREEN_WIDTH - radius


def step_blob(blob, blob_input, dt):
    move = max(-1.0, min(1.0, blob_input.move))
    on_ground = blob.y >= GROUND_Y
    vy = -BLOB_JUMP_SPEED if on_ground and blob_input.jump else blob.vy
    vy = 0.0 if on_ground and vy >= 0 else vy
    vy += BLOB_GRAVITY * dt
    low, high = blob_x_limits(blob.side, blob.radius)
    x = min(max(blob.x + move * BLOB_SPEED * dt, low), high)
    y = blob.y + vy * dt
    if y >= GROUND_Y:
        y, vy = GROUND_Y, 0.0
    return replace(blob, x=x, y=y, vx=(x - blob.x) / dt, vy=vy)


def _clamp_speed(vx, vy):
    speed = math.hypot(vx, vy)
    if speed > BALL_MAX_SPEED:
        scale = BALL_MAX_SPEED / speed
        return vx * scale, vy * scale
    return vx, vy


def _bounce_walls(ball):
    x, y, vx, vy = ball.x, ball.y, ball.vx, ball.vy
    if x < BALL_RADIUS:
        x, vx = BALL_RADIUS, abs(vx) * WALL_RESTITUTION
    elif x > SCREEN_WIDTH - BALL_RADIUS:
        x, vx = SCREEN_WIDTH - BALL_RADIUS, -abs(vx) * WALL_RESTITUTION
    if y < BALL_RADIUS:
        y, vy = BALL_RADIUS, abs(vy) * WALL_RESTITUTION
    return Ball(x, y, vx, vy)


def collide_ball_net(ball):
    """Bounce the ball off the net's top and sides (a rectangle)."""
    nearest_x = min(max(ball.x, NET_LEFT), NET_RIGHT)
    nearest_y = min(max(ball.y, NET_TOP), NET_BOTTOM_Y)
    dx, dy = ball.x - nearest_x, ball.y - nearest_y
    dist = math.hypot(dx, dy)
    if dist >= BALL_RADIUS:
        return ball
    if dist < 1e-6:  # centre inside the net: shove out sideways
        nx, ny = (-1.0, 0.0) if ball.x < NET_X else (1.0, 0.0)
        nearest_x = NET_LEFT if ball.x < NET_X else NET_RIGHT
        nearest_y = ball.y
    else:
        nx, ny = dx / dist, dy / dist
    x, y = nearest_x + nx * BALL_RADIUS, nearest_y + ny * BALL_RADIUS
    vn = ball.vx * nx + ball.vy * ny
    vx, vy = ball.vx, ball.vy
    if vn < 0:
        vx -= (1 + NET_RESTITUTION) * vn * nx
        vy -= (1 + NET_RESTITUTION) * vn * ny
    if ny < -0.9 and abs(vx) < NET_ROLL_OFF_SPEED:  # resting on the net top
        vx = NET_ROLL_OFF_SPEED if ball.x >= NET_X else -NET_ROLL_OFF_SPEED
    return Ball(x, y, vx, vy)


def confine_ball(ball, side):
    """Keep a ball shoved by blobs inside the court and on ``side`` of the net.

    Below the net top the ball can never legally change sides, so a blob
    pushing it into the net puts it back on the side it came from.
    """
    ball = _bounce_walls(ball)
    if ball.y > NET_TOP and side_of(ball.x) != side:
        if side == LEFT:
            ball = Ball(NET_LEFT - BALL_RADIUS, ball.y, -abs(ball.vx), ball.vy)
        else:
            ball = Ball(NET_RIGHT + BALL_RADIUS, ball.y, abs(ball.vx), ball.vy)
    return collide_ball_net(ball)


def step_ball(ball, dt):
    vy = ball.vy + BALL_GRAVITY * dt
    moved = Ball(ball.x + ball.vx * dt, ball.y + vy * dt, ball.vx, vy)
    return collide_ball_net(_bounce_walls(moved))


def collide_ball_blob(ball, blob):
    """Return ``(new_ball, touched)``.

    The ball always gets pushed out of the blob. If it was moving into the
    blob it reflects along the blob-centre -> ball normal, and the blob's
    velocity is partly handed over (a moving blob hits harder).
    """
    dx, dy = ball.x - blob.x, ball.y - blob.y
    dist = math.hypot(dx, dy)
    reach = BALL_RADIUS + blob.radius
    if dist >= reach:
        return ball, False
    nx, ny = (dx / dist, dy / dist) if dist > 1e-6 else (0.0, -1.0)
    x, y = blob.x + nx * reach, blob.y + ny * reach
    bvx, bvy = blob.vx * BLOB_VELOCITY_TRANSFER, blob.vy * BLOB_VELOCITY_TRANSFER
    rel_x, rel_y = ball.vx - bvx, ball.vy - bvy
    rel_n = rel_x * nx + rel_y * ny
    if rel_n >= 0:
        return Ball(x, y, ball.vx, ball.vy), False
    rel_x -= (1 + BLOB_RESTITUTION) * rel_n * nx
    rel_y -= (1 + BLOB_RESTITUTION) * rel_n * ny
    vx, vy = rel_x + bvx, rel_y + bvy
    shortfall = MIN_HIT_SPEED - (vx * nx + vy * ny)
    if shortfall > 0:
        vx, vy = vx + shortfall * nx, vy + shortfall * ny
    vx, vy = _clamp_speed(vx, vy)
    return Ball(x, y, vx, vy), True


def ball_on_floor(ball):
    return ball.y + BALL_RADIUS >= GROUND_Y
