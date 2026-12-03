"""Hand-made wall layouts. Each wall is an (x, y, width, height) tuple."""

import pygame

LAYOUTS = (
    # Pillars: five blocks scattered like dice
    (
        (220, 220, 50, 50),
        (530, 220, 50, 50),
        (375, 305, 50, 50),
        (220, 390, 50, 50),
        (530, 390, 50, 50),
    ),
    # Divider: a broken wall down the middle with two side shelves
    (
        (390, 120, 20, 170),
        (390, 370, 20, 170),
        (200, 320, 110, 24),
        (490, 320, 110, 24),
    ),
    # Boxes: long walls guarding the sides plus top and bottom bars
    (
        (150, 250, 30, 160),
        (620, 250, 30, 160),
        (300, 170, 200, 26),
        (300, 470, 200, 26),
    ),
    # Zigzag: diagonal-ish steps
    (
        (200, 190, 120, 28),
        (480, 440, 120, 28),
        (490, 190, 28, 120),
        (282, 350, 28, 120),
        (370, 300, 60, 60),
    ),
)


def layout_walls(index):
    """Return the wall rectangles of layout ``index``."""
    return [pygame.Rect(*wall) for wall in LAYOUTS[index % len(LAYOUTS)]]


def pick_layout(rng, previous=None):
    """Pick a layout index at random, avoiding an immediate repeat."""
    choices = [i for i in range(len(LAYOUTS)) if i != previous]
    return rng.choice(choices)
