"""The race simulation: karts, items, hazards, laps and the end conditions."""

import math

from turbo_track.src import items
from turbo_track.src.kart import (
    IDLE,
    Kart,
    Surface,
    clamp_to_play_area,
    hit_kart,
    start_turbo,
    step_kart,
)
from turbo_track.src.progress import init_progress, update_progress
from turbo_track.src.ranking import standings
from turbo_track.src.settings import (
    COUNTDOWN_SECONDS,
    FIXED_DT,
    GRID_SIZE,
    HAZARD_RADIUS_SLACK,
    KART_RADIUS,
    LAPS,
    RACE_TIME_CAP,
)
from utils.constants import PLAYER_COLORS

BOT_COLORS = ((255, 140, 0), (0, 200, 170), (200, 70, 200), (230, 220, 60))


def build_karts(track, humans, rng):
    """Humans P1..Pn then bots up to GRID_SIZE, on randomly shuffled grid slots."""
    slots = track.grid_slots()
    rng.shuffle(slots)
    karts = []
    for i in range(GRID_SIZE):
        is_bot = i >= humans
        label = f"BOT {i - humans + 1}" if is_bot else f"P{i + 1}"
        color = BOT_COLORS[i - humans] if is_bot else PLAYER_COLORS[i]
        x, y, heading = slots[i]
        karts.append(Kart(i, label, color, is_bot, x, y, heading))
    return karts


def _inside(spots, x, y):
    return any(
        (x - s.x) ** 2 + (y - s.y) ** 2 <= (s.radius + HAZARD_RADIUS_SLACK) ** 2
        for s in spots
    )


def push_apart(a, b):
    """Separate two overlapping karts symmetrically."""
    dx, dy = b.x - a.x, b.y - a.y
    dist = math.hypot(dx, dy)
    overlap = 2 * KART_RADIUS - dist
    if overlap <= 0:
        return
    nx, ny = (dx / dist, dy / dist) if dist > 1e-6 else (1.0, 0.0)
    a.x, a.y = a.x - nx * overlap / 2, a.y - ny * overlap / 2
    b.x, b.y = b.x + nx * overlap / 2, b.y + ny * overlap / 2


class Race:
    def __init__(
        self, track, humans, rng, laps=LAPS, countdown=COUNTDOWN_SECONDS, time_cap=None
    ):
        self.track = track
        self.rng = rng
        self.laps = laps
        self.humans = humans
        self.countdown = countdown
        self.time = 0.0
        self.time_cap = RACE_TIME_CAP if time_cap is None else time_cap
        self.karts = build_karts(track, humans, rng)
        for kart in self.karts:
            init_progress(kart, track)
        self.crates = [items.Crate(s.x, s.y) for s in track.crates]
        self.oils = []
        self.balls = []
        self.over = False

    @property
    def gates_needed(self):
        return len(self.track.gates) * self.laps + 1

    def standings(self):
        return standings(self.karts, self.track)

    def step(self, inputs, dt=FIXED_DT):
        """Advance the race one fixed step. ``inputs`` maps kart index -> Controls."""
        if self.over:
            return
        if self.countdown > 0:
            self.countdown -= dt
            return
        self.time += dt
        for kart in self.karts:
            self._drive(kart, inputs.get(kart.index, IDLE), dt)
        self._collide_karts()
        self._update_pickups(dt)
        self._update_hazards(dt)
        self.update_gates()
        self._check_end()

    # -- per-kart ------------------------------------------------------------
    def _surface(self, kart):
        t = self.track
        return Surface(
            on_track=t.on_track(kart.x, kart.y),
            mud=_inside(t.mud, kart.x, kart.y),
            boost=_inside(t.boost, kart.x, kart.y),
        )

    def _drive(self, kart, controls, dt):
        kart.prev = (kart.x, kart.y)
        step_kart(kart, controls, self._surface(kart), dt)
        if controls.use_item and kart.item and not kart.spinning and not kart.finished:
            self.use_item(kart)

    def use_item(self, kart):
        item, kart.item = kart.item, None
        if item == items.TURBO:
            start_turbo(kart)
        elif item == items.SHIELD:
            kart.shield = True
        elif item == items.OIL:
            self.oils.append(items.drop_oil(kart))
        elif item == items.BALL:
            self.balls.append(items.fire_ball(kart))

    def _collide_karts(self):
        racers = [k for k in self.karts if not k.finished]  # finished karts are ghosts
        for i, a in enumerate(racers):
            for b in racers[i + 1 :]:
                push_apart(a, b)
        for kart in self.karts:
            clamp_to_play_area(kart, KART_RADIUS)

    # -- items and hazards ---------------------------------------------------
    def _update_pickups(self, dt):
        order = self.standings()
        for crate in self.crates:
            items.tick_crate(crate, dt)
            for kart in self.karts:
                if (
                    not kart.finished
                    and kart.item is None
                    and items.try_pickup_crate(kart, crate)
                ):
                    rank = order.index(kart)
                    kart.item = items.roll_item(rank, len(order), self.rng)
                    kart.item_age = 0.0
                    items.take_crate(crate)
                    break

    def _update_hazards(self, dt):
        for oil in self.oils:
            items.tick_oil(oil, dt)
            for kart in self.karts:
                if oil.alive and items.oil_touches(oil, kart):
                    oil.alive = hit_kart(kart) == "ignored"
        for ball in self.balls:
            items.step_ball(ball, self.track, dt)
            for kart in self.karts:
                if ball.alive and items.ball_touches(ball, kart):
                    ball.alive = hit_kart(kart) == "ignored"
        self.oils = [o for o in self.oils if o.alive]
        self.balls = [b for b in self.balls if b.alive]

    # -- laps and ending -----------------------------------------------------
    def update_gates(self):
        """Advance arc progress and count the next gate once the kart has passed it."""
        track = self.track
        for kart in self.karts:
            if kart.finished:
                continue
            update_progress(kart, track)
            if kart.arc >= track.gate_arc(kart.gates_done):
                kart.gates_done += 1
                if kart.gates_done >= self.gates_needed:
                    kart.finish_time = self.time
                    kart.item = None

    def _check_end(self):
        racers = [k for k in self.karts if not k.is_bot] or self.karts
        if all(k.finished for k in racers) or self.time >= self.time_cap:
            self.over = True
