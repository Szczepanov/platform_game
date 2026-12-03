# Pygame Arcade Collection

A collection of retro-style minigames built with Python and Pygame. This project serves as a hub to launch various arcade games from a central main menu.

## Available Games

- **Platformer**: Collect coins and power-ups while dodging platforms (1-3 players).
- **Race Game**: A typing race: press your next shown key to move toward the finish line.
- **Jump Game**: Flap through gaps between pipes with shared lives.
- **Catcher**: Catch falling coins, avoid bombs, grab power-ups (30-second rounds).
- **Jumpy Tower**: A cooperative climbing platformer where players boost each other.
- **Snake Arena**: Competitive snake battle over best-of-5 rounds (2-3 snakes; its own keys: P1 WASD, P2 arrows, P3 TFGH).
- **Bounce Tanks**: Top-down tank duels with shells that bounce off walls; first to 5 round wins.
- **Paint Party**: Paint the most floor tiles in 60 seconds; grab pick-ups, nobody gets knocked out.
- **Blob Volley**: Side-view volleyball for 1v1 or 2v1 (the solo blob is bigger).
- **Hot Potato Bomb**: Pass the ticking bomb by bumping into others before it pops.
- **Turbo Track**: Top-down kart race on one shared screen: 3 laps, item crates (turbo, oil slick, bouncy ball, shield), mud and boost strips. Arrows/WASD/IJKL steer and brake; UP uses your item.

Bounce Tanks, Paint Party, Blob Volley, Hot Potato Bomb and Turbo Track fill empty spots with computer-controlled bots. Snake Arena always needs at least two keyboard players.

## Requirements

- Python 3.10+
- Pygame

## Installation

You can install the dependencies using pip:

```bash
pip install -r requirements.txt
```

or if you are using `uv`:

```bash
uv sync
```

## Running the Game

To launch the arcade main menu:

```bash
python game/main.py
```

## Controls

The game supports keyboard controls.
- **Menu Navigation**: UP/DOWN to select a game, LEFT/RIGHT for the number of players, ENTER to start, ESC to quit.
- **In a game**: ESC returns to the menu; closing the window quits the app.
- **Player 1**: Arrow keys (usually).
- **Player 2**: WASD keys (usually).
- **Player 3**: IJKL keys (usually).
*Specific controls may vary per minigame; each newer game shows them before the round starts.*

## Development

```bash
uv sync          # install runtime + dev dependencies (pytest, ruff)
uv run pytest    # run the test suite headless
uv run ruff check . && uv run ruff format --check .
```

The same commands are available as `make test`, `make lint` and `make format`.
