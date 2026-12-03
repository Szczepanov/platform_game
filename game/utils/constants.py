# Constants
import random
import string

import pygame

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
WHITE = (255, 255, 255)
RED = (255, 0, 0)
BLUE = (100, 120, 155)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)
VIOLET = (128, 0, 128)
ORANGE = (255, 165, 0)
GRAY = (128, 128, 128)
BLACK = (0, 0, 0)
PLAYERS = {
    RED: {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "up": pygame.K_UP},
    BLUE: {"left": pygame.K_a, "right": pygame.K_d, "up": pygame.K_w},
    GRAY: {"left": pygame.K_j, "right": pygame.K_l, "up": pygame.K_i},
}
PLAYER_SIZE = 50
PLAYER_SPEED = 0.5
FINISH_LINE = SCREEN_WIDTH - PLAYER_SIZE
BG_COLOR = (0, 255, 0)  # Green

# Player settings
PLAYER_WIDTH = 30
PLAYER_HEIGHT = 20
PLAYER_MOVE_DISTANCE = 20
PLAYERS_START_Y = [100, 200, 300]
PLAYERS_START_X = 50

# Racer Game Constants
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 400
GAME_TITLE = "Racer!"

RACER_KEY_CHARS = string.ascii_lowercase + string.digits


def generate_racer_key_sets(num_sets=3, rng=random):
    """Return ``num_sets`` disjoint, randomly shuffled racer key sequences.

    Called per race so every race gets a fresh layout. Requires pygame to be
    initialised (``pygame.key.key_code``).
    """
    if num_sets < 1:
        raise ValueError("num_sets must be at least 1")
    keys = [pygame.key.key_code(c) for c in RACER_KEY_CHARS]
    shuffled = rng.sample(keys, len(keys))
    size = len(shuffled) // num_sets
    return tuple(tuple(shuffled[i * size : (i + 1) * size]) for i in range(num_sets))


# Racer Game settings
FINISH_LINE_X = 670
FPS = 60
WINNER_DISPLAY_TIME = 2000  # milliseconds

# Platformer Game settings
POWERUP_SPAWN_INTERVAL = 3
MAX_POWERUPS = 3  # Maximum number of powerups that can be on screen simultaneously

# Shared 4-key layouts for the newer games (same clusters and colours as PLAYERS).
# Index 0 = player 1. "up"/"down"/"left"/"right" are the four keys of each cluster;
# games map them to actions (e.g. Bounce Tanks: left/right turn, up drive, down fire).
PLAYER_COLORS = (RED, BLUE, GRAY)
FOUR_KEY_CONTROLS = (
    {
        "up": pygame.K_UP,
        "down": pygame.K_DOWN,
        "left": pygame.K_LEFT,
        "right": pygame.K_RIGHT,
    },
    {"up": pygame.K_w, "down": pygame.K_s, "left": pygame.K_a, "right": pygame.K_d},
    {"up": pygame.K_i, "down": pygame.K_k, "left": pygame.K_j, "right": pygame.K_l},
)
