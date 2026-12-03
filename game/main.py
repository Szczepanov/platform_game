import pygame

from main_menu import main_menu
from utils.constants import SCREEN_HEIGHT, SCREEN_WIDTH
from utils.runtime import APP_TITLE


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(APP_TITLE)
    main_menu(screen)


if __name__ == "__main__":
    main()
