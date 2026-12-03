"""Tuning constants for Hot Potato Bomb (pixels and seconds)."""

from utils.constants import FPS, ORANGE, VIOLET

FIXED_DT = 1.0 / FPS

# Arena (screen-space rectangle)
ARENA_LEFT = 30
ARENA_TOP = 90
ARENA_RIGHT = 770
ARENA_BOTTOM = 570

# Movement
PLAYER_RADIUS = 18
BASE_SPEED = 200.0
HOLDER_SPEED_BONUS = 1.12  # the bomb holder is a little faster so chasing is fair
ACCELERATION = 1400.0  # px/s^2: smooth start and stop, full speed in ~0.15 s

# Bomb
FUSE_MIN = 8.0
FUSE_MAX = 15.0
PASS_IMMUNITY = 0.5  # seconds the previous holder cannot be tagged back
PASS_HOLD_DELAY = 0.5  # a new holder cannot pass the bomb on straight away
CONTACT_SLACK = 2.0
FLASH_MIN_HZ = 1.5
FLASH_MAX_HZ = 10.0

# Match
MATCH_POPS = 5
BOT_COLORS = (ORANGE, VIOLET)
BOT_SPEED_FACTOR = 0.93
BOT_LOOKAHEAD = 48.0
BOT_WALL_MARGIN = 90.0
BOT_WALL_WEIGHT = 0.5
BOT_HEAD_ON_LIMIT = 0.3  # below this, 'away' is basically straight into a wall
BOT_STEER_ANGLES_DEG = (0, 35, -35, 70, -70, 110, -110, 150, -150, 180)

# Flow (seconds)
INTRO_SECONDS = 12.0
READY_SECONDS = 1.2
EXPLOSION_SECONDS = 1.3
