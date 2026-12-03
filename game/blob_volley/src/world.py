"""Team set-up and the per-frame world update (pure, display-free)."""

from dataclasses import dataclass, replace

from blob_volley.src.config import (
    BLOB_RADIUS,
    BOT_COLOR,
    GROUND_Y,
    LEFT,
    NET_LEFT,
    NET_RIGHT,
    RIGHT,
    SERVE_HEIGHT,
    SOLO_SCALE,
    TOUCH_COOLDOWN,
)
from blob_volley.src.physics import (
    Ball,
    Blob,
    ball_on_floor,
    collide_ball_blob,
    confine_ball,
    side_of,
    step_ball,
    step_blob,
)
from blob_volley.src.rules import is_fault, other_side, register_touch
from utils.constants import PLAYER_COLORS, SCREEN_WIDTH

MAX_HUMANS = 3


@dataclass(frozen=True)
class World:
    blobs: tuple
    ball: Ball
    touches: tuple = (0, 0)
    cooldowns: tuple = ()  # per blob: seconds before a contact counts again


@dataclass(frozen=True)
class PointEvent:
    winner: int  # side that scored
    reason: str  # "floor" or "touches"


def clamp_players(num_players):
    return max(1, min(MAX_HUMANS, int(num_players)))


def team_layout(num_players):
    """Return ``(side, human_index_or_None, size_scale)`` for every blob.

    1 human: P1 vs a bot. 2 humans: 1v1. 3 humans: P1+P2 vs a bigger P3.
    """
    n = clamp_players(num_players)
    if n == 1:
        return ((LEFT, 0, 1.0), (RIGHT, None, 1.0))
    if n == 2:
        return ((LEFT, 0, 1.0), (RIGHT, 1, 1.0))
    return ((LEFT, 0, 1.0), (LEFT, 1, 1.0), (RIGHT, 2, SOLO_SCALE))


def _side_range(side):
    return (0, NET_LEFT) if side == LEFT else (NET_RIGHT, SCREEN_WIDTH)


def create_blobs(num_players):
    layout = team_layout(num_players)
    blobs = []
    for side, human, scale in layout:
        mates = [spec for spec in layout if spec[0] == side]
        slot = sum(1 for b in blobs if b.side == side)
        low, high = _side_range(side)
        x = low + (high - low) * (slot + 1) / (len(mates) + 1)
        color = BOT_COLOR if human is None else PLAYER_COLORS[human]
        blobs.append(Blob(x, GROUND_Y, BLOB_RADIUS * scale, side, color, human))
    return tuple(blobs)


def team_names(blobs):
    """Return ``(left_name, right_name)``, e.g. ``("P1 + P2", "P3")``."""
    return tuple(
        " + ".join(b.label for b in blobs if b.side == side) for side in (LEFT, RIGHT)
    )


def team_color(blobs, side):
    return next(b.color for b in blobs if b.side == side)


def new_world(num_players, server):
    blobs = create_blobs(num_players)
    server_blob = next(b for b in blobs if b.side == server)
    # Drop the ball right above a serving-side blob so the serve is playable.
    return World(blobs, Ball(server_blob.x, SERVE_HEIGHT))


def step_world(world, inputs, dt):
    """Advance one frame. Returns ``(world, PointEvent or None)``."""
    blobs = tuple(step_blob(b, i, dt) for b, i in zip(world.blobs, inputs, strict=True))
    ball = step_ball(world.ball, dt)
    ball_side = side_of(ball.x)
    previous = world.cooldowns or (0.0,) * len(blobs)
    cooldowns = [max(0.0, c - dt) for c in previous]
    touches = world.touches
    touched_sides = set()  # at most one touch per side per frame
    for i, blob in enumerate(blobs):
        ball, hit = collide_ball_blob(ball, blob)
        if not hit:
            continue
        counts = cooldowns[i] <= 0 and blob.side not in touched_sides
        cooldowns[i] = TOUCH_COOLDOWN
        if counts:
            touched_sides.add(blob.side)
            touches = register_touch(touches, blob.side)
            if is_fault(touches, blob.side):
                faulted = replace(
                    world,
                    blobs=blobs,
                    ball=ball,
                    touches=touches,
                    cooldowns=tuple(cooldowns),
                )
                return faulted, PointEvent(other_side(blob.side), "touches")
    ball = confine_ball(ball, ball_side)
    new = replace(
        world, blobs=blobs, ball=ball, touches=touches, cooldowns=tuple(cooldowns)
    )
    if ball_on_floor(ball):
        return new, PointEvent(other_side(side_of(ball.x)), "floor")
    return new, None
