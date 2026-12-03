import pygame

from utils.constants import (
    BLACK,
    FINISH_LINE_X,
    FPS,
    GAME_TITLE,
    GREEN,
    PLAYER_COLORS,
    PLAYER_HEIGHT,
    PLAYER_MOVE_DISTANCE,
    PLAYER_WIDTH,
    PLAYERS_START_X,
    PLAYERS_START_Y,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WINNER_DISPLAY_TIME,
    generate_racer_key_sets,
)
from utils.runtime import get_font, quit_app, wait_with_events

MAX_PLAYERS = len(PLAYER_COLORS)


class Player:
    def __init__(self, x, y, color, keys):
        if not keys:
            raise ValueError("a racer needs at least one key")
        self.pos = x
        self.y = y
        self.color = color
        self.keys = tuple(keys)
        self.current_key = 0
        self.width = PLAYER_WIDTH
        self.height = PLAYER_HEIGHT

    def move(self, distance):
        self.pos += distance
        self.current_key = (self.current_key + 1) % len(self.keys)

    def draw(self, screen):
        pygame.draw.rect(
            screen, self.color, (self.pos, self.y, self.width, self.height)
        )

    def get_next_key(self):
        return self.keys[self.current_key]

    def is_correct_key(self, key):
        return key == self.keys[self.current_key]


class RacerGame:
    def __init__(self, screen, num_players=2):
        self.width = WINDOW_WIDTH
        self.height = WINDOW_HEIGHT
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.font = get_font(36)
        self.winner_font = get_font(74)
        pygame.display.set_caption(GAME_TITLE)

        num_players = max(1, min(MAX_PLAYERS, num_players))
        # Fresh random layout for every race.
        key_sets = generate_racer_key_sets(MAX_PLAYERS)
        self.players = [
            Player(PLAYERS_START_X, PLAYERS_START_Y[i], PLAYER_COLORS[i], key_sets[i])
            for i in range(num_players)
        ]
        self.finish_line = FINISH_LINE_X

    def draw(self):
        self.screen.fill(WHITE)
        for player in self.players:
            player.draw(self.screen)

        pygame.draw.line(
            self.screen,
            BLACK,
            (self.finish_line, 0),
            (self.finish_line, self.height),
            2,
        )

        for i, player in enumerate(self.players):
            key_name = pygame.key.name(player.get_next_key())
            text = self.font.render(
                f"Player {i + 1}: Press {key_name}", True, player.color
            )
            text_x = max(0, min(player.pos, self.width - text.get_width()))
            self.screen.blit(text, (text_x, player.y - 30))

    def find_winners(self):
        """1-based numbers of every player past the finish line (empty if none)."""
        return [
            i + 1
            for i, player in enumerate(self.players)
            if player.pos >= self.finish_line
        ]

    def handle_key(self, key):
        for player in self.players:
            if player.is_correct_key(key):
                player.move(PLAYER_MOVE_DISTANCE)

    def show_winners(self, winners):
        self.draw()
        if len(winners) == 1:
            message = f"Player {winners[0]} wins!"
        else:
            message = "Tie: " + " & ".join(f"P{w}" for w in winners)
        text = self.winner_font.render(message, True, GREEN)
        self.screen.blit(
            text, (self.width // 2 - text.get_width() // 2, self.height // 2)
        )
        pygame.display.flip()
        wait_with_events(self.clock, WINNER_DISPLAY_TIME, FPS)

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    quit_app()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
                    self.handle_key(event.key)

            winners = self.find_winners()
            if winners:
                self.show_winners(winners)
                return

            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)


def race_game(screen, num_players=2):
    RacerGame(screen, num_players).run()
