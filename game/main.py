import pygame

from main_menu import main_menu
from utils.constants import SCREEN_HEIGHT, SCREEN_WIDTH

# Initialize Pygame
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Platformer")


if __name__ == "__main__":
    main_menu(screen)
