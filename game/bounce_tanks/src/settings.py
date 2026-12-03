"""Tuning constants for Bounce Tanks."""

import pygame

from utils.constants import FPS, SCREEN_HEIGHT, SCREEN_WIDTH

TITLE = "Bounce Tanks"

# Arena (screen area below the scoreboard strip)
HUD_HEIGHT = 60
ARENA = pygame.Rect(0, HUD_HEIGHT, SCREEN_WIDTH, SCREEN_HEIGHT - HUD_HEIGHT)

# Tanks (angles in degrees, 0 = right, positive = clockwise on screen)
TANK_RADIUS = 16
TANK_SPEED = 2.2
TANK_TURN_SPEED = 3.5
BARREL_LENGTH = 26
# Corner spawn spots (x, y); every layout keeps them clear of walls. Spots are
# assigned to tanks at random each round and every tank faces the arena centre.
SPAWN_POINTS = ((80, 140), (720, 520), (720, 140), (80, 520))

# Shells
SHELL_RADIUS = 4
SHELL_SPEED = 5.0
MAX_BOUNCES = 2  # a shell dies when it hits something a third time
MAX_SHELLS_PER_TANK = 3
FIRE_COOLDOWN = 25  # frames
MUZZLE_DISTANCE = TANK_RADIUS + SHELL_RADIUS + 2

# Rounds and match
ROUND_FRAMES = 30 * FPS
ROUND_END_PAUSE = 90  # frames of "look at what happened" after a round ends
COUNTDOWN_SECONDS = 3
WINS_TO_TAKE_MATCH = 5
MAX_ROUNDS = 12  # safety cap so an endless run of draws still ends

# Bots
SOLO_BOT_COUNT = 2
BOT_AIM_TOLERANCE = 7.0  # degrees; fire only when the barrel is this close
BOT_FIRE_CHANCE = 0.04  # per frame while lined up (keeps them beatable)
BOT_DRIVE_CONE = 60.0  # drive only when the target is within this angle
BOT_KEEP_DISTANCE = 120
BOT_LOOKAHEAD = 14
BOT_EVADE_FRAMES = (20, 45)
BOT_STUCK_LIMIT = 3  # wall-blocked evasions in a row before trying a waypoint
BOT_FREE_FRAMES_RESET = 90  # this long without blocking forgets the evasions
BOT_WAYPOINT_FRAMES = 120  # how long a bot heads for its waypoint
BOT_WAYPOINT_REACHED = 30  # px; close enough to a waypoint
BOT_WAYPOINT_TRIES = 12
BOT_NO_SIGHT_FRAMES = 90  # this long without seeing the target -> reposition

# Colours
ARENA_COLOR = (34, 40, 52)
WALL_COLOR = (150, 150, 165)
WALL_EDGE_COLOR = (200, 200, 215)
SHELL_COLOR = (255, 240, 120)
DEAD_COLOR = (70, 70, 80)
