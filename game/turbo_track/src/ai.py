"""Bot driver: follows the centreline with lookahead and uses items sensibly."""

import math

from turbo_track.src import items
from turbo_track.src.geometry import angle_diff
from turbo_track.src.kart import Controls
from turbo_track.src.settings import (
    BOT_BALL_CONE,
    BOT_BALL_RANGE,
    BOT_CORNER_GRIP,
    BOT_DEADBAND,
    BOT_ITEM_CHANCE,
    BOT_ITEM_PATIENCE,
    BOT_LANE_SPREAD,
    BOT_LOOK_MIN,
    BOT_LOOK_SPEED,
    BOT_OIL_CONE,
    BOT_OIL_RANGE,
    BOT_STRAIGHT_TURN,
    TURN_RATE,
)


def bearing(kart, other):
    """Angle from the kart's heading to ``other`` and the distance to it."""
    dx, dy = other.x - kart.x, other.y - kart.y
    return angle_diff(kart.heading, math.atan2(dy, dx)), math.hypot(dx, dy)


def kart_ahead_in_line(kart, others):
    for other in others:
        angle, dist = bearing(kart, other)
        if dist < BOT_BALL_RANGE and abs(angle) < BOT_BALL_CONE:
            return True
    return False


def kart_close_behind(kart, others):
    for other in others:
        angle, dist = bearing(kart, other)
        if dist < BOT_OIL_RANGE and abs(angle_diff(math.pi, abs(angle))) < BOT_OIL_CONE:
            return True
    return False


class BotBrain:
    def __init__(self, track, rng):
        self.track = track
        self.rng = rng
        self.hint = 0
        self.lane = rng.uniform(-BOT_LANE_SPREAD, BOT_LANE_SPREAD) * track.half_width

    def decide(self, kart, others):
        """Return this frame's Controls for ``kart`` (``others`` = rival karts)."""
        self.hint, s = self.track.project(kart.x, kart.y, self.hint)
        steer = self._steer(kart, s)
        brake = self._too_fast_for_corner(kart, s)
        use = self._wants_item(kart, s, others) and self.rng.random() < BOT_ITEM_CHANCE
        return Controls(steer=steer, brake=brake, use_item=use)

    def _steer(self, kart, s):
        on_line = kart.on_track
        look = BOT_LOOK_MIN + BOT_LOOK_SPEED * kart.speed
        lane = self.lane if on_line else 0.0
        tx, ty = self.track.offset_point(s + (look if on_line else 30.0), lane)
        diff = angle_diff(kart.heading, math.atan2(ty - kart.y, tx - kart.x))
        if abs(diff) < BOT_DEADBAND:
            return 0
        return 1 if diff > 0 else -1

    def _too_fast_for_corner(self, kart, s):
        ahead = 40.0 + kart.speed * 0.5
        turn = self.track.turn_between(s, ahead)
        if turn < 0.1:
            return False
        radius = ahead / turn
        return kart.speed > radius * TURN_RATE * BOT_CORNER_GRIP

    def _wants_item(self, kart, s, others):
        item = kart.item
        if item is None or kart.spinning:
            return False
        patient = kart.item_age > BOT_ITEM_PATIENCE
        if item == items.SHIELD:
            return not kart.shield
        if item == items.TURBO:
            return kart.on_track and self.track.turn_between(s, 150) < BOT_STRAIGHT_TURN
        if item == items.BALL:
            return patient or kart_ahead_in_line(kart, others)
        return patient or kart_close_behind(kart, others)
