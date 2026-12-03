"""Bot brain: run under the predicted landing spot and jump at the ball."""

from blob_volley.src.config import (
    BOT_DEADZONE,
    BOT_HIT_OFFSET,
    BOT_HOME_X,
    BOT_JUMP_RANGE,
    BOT_PREDICT_DT,
    BOT_PREDICT_TIME,
    BOT_SPEED_FACTOR,
    GROUND_Y,
    LEFT,
)
from blob_volley.src.physics import BlobInput, side_of, step_ball


def predict_landing_x(ball, blob_radius):
    """x where the ball will next come down to head height, or None."""
    target_y = GROUND_Y - blob_radius
    probe = ball
    elapsed = 0.0
    while elapsed < BOT_PREDICT_TIME:
        probe = step_ball(probe, BOT_PREDICT_DT)
        elapsed += BOT_PREDICT_DT
        if probe.vy > 0 and probe.y >= target_y:
            return probe.x
    return None


def steer(current_x, target_x):
    """-1, 0 or 1 towards ``target_x``."""
    delta = target_x - current_x
    if abs(delta) < BOT_DEADZONE:
        return 0.0
    return 1.0 if delta > 0 else -1.0


def should_jump(blob, ball):
    head_gap = blob.y - blob.radius - ball.y
    close_above = 0 < head_gap < BOT_JUMP_RANGE
    return close_above and ball.vy > 0 and abs(ball.x - blob.x) < blob.radius


def bot_target_x(blob, ball):
    landing = predict_landing_x(ball, blob.radius)
    if landing is None or side_of(landing) != blob.side:
        return BOT_HOME_X[blob.side]
    toward_net = 1.0 if blob.side == LEFT else -1.0
    return landing - toward_net * BOT_HIT_OFFSET


def bot_input(blob, ball):
    move = steer(blob.x, bot_target_x(blob, ball)) * BOT_SPEED_FACTOR
    return BlobInput(move=move, jump=should_jump(blob, ball))
