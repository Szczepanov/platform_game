"""Tuning constants for Blob Volley (pixels and seconds)."""

from utils.constants import FPS, ORANGE, SCREEN_HEIGHT, SCREEN_WIDTH

FIXED_DT = 1.0 / FPS

# Court geometry
LEFT = 0
RIGHT = 1
GROUND_Y = SCREEN_HEIGHT - 70
NET_X = SCREEN_WIDTH / 2
NET_WIDTH = 12
NET_HEIGHT = 150
NET_TOP = GROUND_Y - NET_HEIGHT
NET_LEFT = NET_X - NET_WIDTH / 2
NET_RIGHT = NET_X + NET_WIDTH / 2
NET_BOTTOM_Y = GROUND_Y

# Ball
BALL_RADIUS = 18
BALL_GRAVITY = 1000.0
BALL_MAX_SPEED = 820.0
WALL_RESTITUTION = 0.9
NET_RESTITUTION = 0.7
NET_ROLL_OFF_SPEED = 60.0  # keeps the ball from balancing on top of the net
SERVE_HEIGHT = 260

# Blobs
BLOB_RADIUS = 46
SOLO_SCALE = 1.25  # the lone blob in a 2v1 game is 25% bigger
BLOB_SPEED = 320.0
BLOB_JUMP_SPEED = 680.0
BLOB_GRAVITY = 1800.0
BLOB_RESTITUTION = 0.95
BLOB_VELOCITY_TRANSFER = 0.8  # share of the blob's velocity passed to the ball
MIN_HIT_SPEED = 430.0  # every hit leaves the blob at least this fast

# Rules
TARGET_SCORE = 5
WIN_BY = 2
SCORE_CAP = 8
MAX_TOUCHES = 3
TOUCH_COOLDOWN = 0.12  # s; a ball bouncing straight back is still one touch

# Bot
BOT_COLOR = ORANGE
BOT_SPEED_FACTOR = 0.85  # slower than a human, so the bot is beatable
BOT_HIT_OFFSET = 24  # stands this far behind the ball so hits go towards the net
BOT_DEADZONE = 8
BOT_JUMP_RANGE = 120
BOT_PREDICT_DT = 1.0 / 30
BOT_PREDICT_TIME = 3.0
BOT_HOME_X = {LEFT: SCREEN_WIDTH * 0.3, RIGHT: SCREEN_WIDTH * 0.7}

# Flow (seconds)
INTRO_SECONDS = 10.0
READY_SECONDS = 1.0
POINT_PAUSE_SECONDS = 1.4
