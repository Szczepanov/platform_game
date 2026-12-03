"""Tuning constants for Paint Party."""

from utils.constants import FPS, SCREEN_WIDTH

TITLE = "Paint Party"

# Grid: 25 x 15 tiles of 32 px fill the width; the top strip holds the HUD.
TILE = 32
GRID_COLS = SCREEN_WIDTH // TILE
GRID_ROWS = 15
GRID_TOP = 100

UNPAINTED = -1
ROUND_FRAMES = 60 * FPS
COUNTDOWN_SECONDS = 3
SOLO_BOT_COUNT = 2

# Movement: a painter steps one tile every `interval` frames while a direction is held.
BASE_STEP_INTERVAL = 9
BOT_STEP_INTERVAL = 11  # bots are slightly slower, so they are beatable
ROLLER_INTERVAL_FACTOR = 0.55
FROZEN_INTERVAL_FACTOR = 2.0

# Painters start in the corners: (col, row)
START_TILES = (
    (1, 1),
    (GRID_COLS - 2, GRID_ROWS - 2),
    (GRID_COLS - 2, 1),
    (1, GRID_ROWS - 2),
)

# Pick-ups
PICKUP_BOMB = "bomb"
PICKUP_ROLLER = "roller"
PICKUP_FREEZE = "freeze"
PICKUP_KINDS = (PICKUP_BOMB, PICKUP_ROLLER, PICKUP_FREEZE)
PICKUP_LABELS = {PICKUP_BOMB: "B", PICKUP_ROLLER: "S", PICKUP_FREEZE: "F"}
PICKUP_COLORS = {
    PICKUP_BOMB: (255, 140, 0),
    PICKUP_ROLLER: (60, 220, 90),
    PICKUP_FREEZE: (120, 220, 255),
}
PICKUP_SPAWN_FRAMES = (150, 270)  # random wait between spawns
PICKUP_LIFETIME = 10 * FPS
MAX_PICKUPS = 3
BOMB_RADIUS = 2  # 5x5 splash
ROLLER_FRAMES = 4 * FPS
FREEZE_FRAMES = 3 * FPS

# Bots
BOT_PICKUP_RANGE = 6  # tiles (Manhattan)
BOT_NOISE = 1.5  # random tie-breaking added to tile distances
BOT_HESITATE_CHANCE = 0.1  # chance, per decision, that the bot dithers
BOT_HESITATE_FRAMES = 4  # how long a dither lasts

# Colours
UNPAINTED_COLOR = (45, 45, 58)
GRID_LINE_COLOR = (30, 30, 40)
