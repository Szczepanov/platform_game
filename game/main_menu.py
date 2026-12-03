import pygame

from blob_volley import blob_volley_game
from bounce_tanks import bounce_tanks_game
from catcher import catcher_game
from cooperative import cooperative_platformer_game
from hot_potato import hot_potato_game
from jumper import jumper_game
from paint_party import paint_party_game
from platformer import platformer_game
from racer import race_game
from snake_arena import snake_arena_game
from turbo_track import turbo_track_game
from utils.constants import BLACK, FPS, SCREEN_HEIGHT, SCREEN_WIDTH, WHITE, YELLOW
from utils.runtime import APP_TITLE, get_font, quit_app

# (menu label, entry point); each entry point is called as fn(screen, num_players).
# To add a game, append an entry here.
GAMES = (
    ("Start the Platformer Game", platformer_game),
    ("Start the Race Game", race_game),
    ("Start the Jump Game", jumper_game),
    ("Start the Catcher Game", catcher_game),
    ("Start the Jumpy Tower", cooperative_platformer_game),
    ("Start Snake Arena", snake_arena_game),
    ("Start Bounce Tanks", bounce_tanks_game),
    ("Start Paint Party", paint_party_game),
    ("Start Blob Volley", blob_volley_game),
    ("Start Hot Potato Bomb", hot_potato_game),
    ("Start Turbo Track", turbo_track_game),
)
QUIT_LABEL = "Quit"

MIN_PLAYERS = 1
MAX_PLAYERS = 3
DEFAULT_PLAYERS = 2
MAX_OPTION_SPACING = 45
OPTIONS_START_Y = 150
OPTIONS_BOTTOM_MARGIN = 15
MAX_OPTION_FONT = 50


def menu_layout(option_count):
    """(spacing, font size) so every option fits between the header and the bottom."""
    available = SCREEN_HEIGHT - OPTIONS_START_Y - OPTIONS_BOTTOM_MARGIN
    spacing = min(MAX_OPTION_SPACING, available // max(1, option_count))
    return spacing, min(MAX_OPTION_FONT, int(spacing * 1.1))


def menu_labels():
    return [label for label, _ in GAMES] + [QUIT_LABEL]


def draw_menu(screen, fonts, labels, selected_option, num_players):
    menu_font, hint_font, option_font = fonts
    spacing, _ = menu_layout(len(labels))
    screen.fill(BLACK)
    screen.blit(menu_font.render(f"Players: {num_players}", True, WHITE), (50, 50))
    hint = hint_font.render(
        "LEFT/RIGHT: players   UP/DOWN: select   ENTER: start   ESC: quit",
        True,
        YELLOW,
    )
    screen.blit(hint, (50, 100))

    for i, option in enumerate(labels):
        selected = i == selected_option
        label = option_font.render(
            f"> {option}" if selected else option, True, YELLOW if selected else WHITE
        )
        y = OPTIONS_START_Y + i * spacing
        screen.blit(label, (SCREEN_WIDTH // 2 - label.get_width() // 2, y))
    pygame.display.flip()


def launch_game(screen, game_fn, num_players):
    """Run a game, then restore the menu's window state."""
    game_fn(screen, num_players)
    pygame.display.set_caption(APP_TITLE)
    # Drop keys pressed during/at the end of the game so they don't act on the menu.
    pygame.event.clear()


def main_menu(screen):
    labels = menu_labels()
    _, option_size = menu_layout(len(labels))
    fonts = (get_font(50), get_font(28), get_font(option_size))
    clock = pygame.time.Clock()
    selected_option = 0
    num_players = DEFAULT_PLAYERS

    while True:
        draw_menu(screen, fonts, labels, selected_option, num_players)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_app()
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_UP:
                selected_option = (selected_option - 1) % len(labels)
            elif event.key == pygame.K_DOWN:
                selected_option = (selected_option + 1) % len(labels)
            elif event.key == pygame.K_LEFT:
                num_players = max(MIN_PLAYERS, num_players - 1)
            elif event.key == pygame.K_RIGHT:
                num_players = min(MAX_PLAYERS, num_players + 1)
            elif event.key == pygame.K_ESCAPE:
                quit_app()
            elif event.key == pygame.K_RETURN:
                if selected_option >= len(GAMES):
                    quit_app()
                launch_game(screen, GAMES[selected_option][1], num_players)
                break  # remaining queued events belong to the finished game
        clock.tick(FPS)
