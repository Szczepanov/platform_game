"""Tuning constants for Turbo Track (px/s, seconds, radians)."""

from utils.constants import FPS, SCREEN_HEIGHT, SCREEN_WIDTH

TITLE = "Turbo Track"
FIXED_DT = 1.0 / FPS

# Playfield: the whole screen below the slim HUD strip
HUD_HEIGHT = 44
PLAY_LEFT = 0
PLAY_TOP = HUD_HEIGHT
PLAY_RIGHT = SCREEN_WIDTH
PLAY_BOTTOM = SCREEN_HEIGHT

# Race rules
LAPS = 3
GRID_SIZE = 4
CHECKPOINTS = 8
GATE_REACH = 1.5  # drawn start line half-length, times the track half-width
ARC_MAX_STEP = 60.0  # largest per-frame arc change trusted as real driving
ARC_CREEP = 8.0  # most distance one frame can add towards trusting a big arc jump
RACE_TIME_CAP = 180.0
COUNTDOWN_SECONDS = 3.0
GO_BANNER_SECONDS = 0.7
END_PAUSE_SECONDS = 2.0

# Track geometry
TRACK_WIDTH = 80
CENTRELINE_SPACING = 24
CHAIKIN_PASSES = 4
GRID_ROW_GAP = 42
GRID_FIRST_ROW = 36
GRID_LANE = 0.45  # lateral grid offset as a fraction of the half-width
CRATE_FRACTIONS = (0.17, 0.5, 0.83)  # along the lap
CRATE_LANES = (-0.5, 0.0, 0.5)  # across the track, fraction of the half-width
CELL_SIZE = 16  # spatial cache for on-track queries

# Karts
KART_RADIUS = 11
CRUISE_SPEED = 140.0
BRAKE_SPEED = 70.0
GRASS_SPEED = 50.0
MUD_FACTOR = 0.4
BOOST_SPEED = 240.0
TURBO_SPEED = 265.0
BOOST_TIME = 1.1
TURBO_TIME = 2.0
ACCELERATION = 320.0
DECELERATION = 450.0
TURN_RATE = 4.0
SPIN_TIME = 1.0
SPIN_SPEED = 20.0
SPIN_RATE = 14.0
INVULN_AFTER_SPIN = 1.5  # extra safe time once the spin is over
SHIELD_BLOCK_INVULN = 0.5
HAZARD_RADIUS_SLACK = 2

# Items
CRATE_RADIUS = 11
CRATE_RESPAWN = 4.0
OIL_RADIUS = 14
OIL_GRACE = 1.0
OIL_LIFETIME = 30.0
OIL_DROP_DISTANCE = KART_RADIUS + 12
BALL_RADIUS = 5
BALL_SPEED = 420.0
BALL_MAX_BOUNCES = 2  # dies on the third edge contact
BALL_LIFETIME = 4.0
BALL_GRACE = 0.4
BALL_MUZZLE = KART_RADIUS + BALL_RADIUS + 3

# Catch-up weighting: (weight for the leader, weight for last place)
ITEM_WEIGHTS = {
    "turbo": (1.0, 3.0),
    "oil": (3.0, 0.5),
    "ball": (1.0, 2.5),
    "shield": (1.0, 2.0),
}

# Bots
BOT_LOOK_MIN = 45.0
BOT_LOOK_SPEED = 0.35
BOT_DEADBAND = 0.07
BOT_LANE_SPREAD = 0.35  # racing-line lane offset as a fraction of the half-width
BOT_CORNER_GRIP = 0.82
BOT_BALL_RANGE = 300.0
BOT_BALL_CONE = 0.25
BOT_OIL_RANGE = 130.0
BOT_OIL_CONE = 0.7
BOT_ITEM_PATIENCE = 7.0
BOT_ITEM_CHANCE = 0.12  # per-frame chance to act once the situation is right
BOT_STRAIGHT_TURN = 0.2
