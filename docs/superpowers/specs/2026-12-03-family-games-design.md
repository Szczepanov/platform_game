# Four new family games: design

## Intent
Games for one parent and two kids aged 10–11, played on one shared keyboard. They should
allow some skill and strategy, so the parent is genuinely challenged, but stay quick and fun
to watch. Each game must also work for a single player.

## Approaches considered
- **Chosen:** four separate games, each in its own package following the existing
  conventions. They share only the control/colour constants.
- Rejected: a shared mini-engine for all games. Over-engineering for 4 small games, and it
  would diverge from the existing six.
- Rejected: more reflex/one-button games. They were aimed at ages 5–7 and are too simple for 10–11.

## Games
| Game | Genre | Keys / player | Mode |
|---|---|---|---|
| Bounce Tanks | top-down aiming | turn L/R, drive, fire | versus; first to 5 round wins |
| Paint Party | territory | 4 directions | versus; 60 s, most tiles wins; no knockouts |
| Blob Volley | side-view sports | left, right, jump | 1v1, or 2v1 (solo blob bigger); first to 5, win by 2, cap 8 |
| Hot Potato Bomb | tag party | 4 directions | free-for-all; when the bomb pops, everyone except the holder scores a point |

## Shared rules (all four)
- Entry point `fn(screen, num_players)`; 1–3 humans. Computer-controlled bots fill in so
  there are always at least 2 sides (1 player = vs bot(s)).
- Controls from `utils.constants.FOUR_KEY_CONTROLS`, colours from `PLAYER_COLORS`
  (P1 arrows/red, P2 WASD/blue, P3 IJKL/gray). Controls are shown on screen before play.
- ESC returns to the menu; window close → `utils.runtime.quit_app()`; one Clock per loop,
  fonts via `utils.runtime.get_font`; restart via loop, not recursion.
- Rounds last 30–90 s; there is a results screen; SPACE replays, ESC goes back.
- Game logic stays in pure functions/classes where practical, so it can be unit-tested headless.
- Files stay under 400 lines; split into `entities`/`logic`/`ai`/`game` modules as needed.

## Non-goals
Sound, online play, saved high scores, gamepads.

## Left to the builder
Exact tuning (speeds, sizes, arena layouts), pick-up types in Paint Party, and bot behaviour.
Bots should be beatable but not trivial.

## Addendum: Turbo Track (kart racer)
Requested after the first four: a race on a track to a finish line, with power-ups and debuffs,
in the spirit of kart racers. It uses its own items, names and look; it is not a copy of any
existing game.

- **Approach (agreed):** top-down, the whole track on one 800×600 screen. Rejected: split-screen
  (three views at 800×600 are too small) and pseudo-3D (too complex for the payoff).
- **Field:** 1–3 humans; bots fill the grid to 4 karts.
- **Controls:** the usual four keys per player. The kart accelerates by itself; left/right
  steer, down brakes, up uses the held item. No fifth key, to avoid keyboard ghosting.
- **Race:** 3 laps. Ordered hidden checkpoints stop shortcuts. Grass (off-track) slows karts.
  3 track layouts, one picked at random.
- **Items:** from crates on the track; one held at a time; karts further back get better items
  (catch-up).
  - Turbo: 2 s speed burst.
  - Oil slick: dropped behind; whoever drives over it spins out.
  - Bouncy ball: fired forward; bounces off walls twice; spins out whoever it hits.
  - Shield: blocks one hit.
- **Hazards:** mud patches (slow) and boost strips (fast).
- **End:** finish-order screen; SPACE replays, ESC returns to the menu. A race has a time cap,
  so it always ends. Karts that haven't finished are ranked by progress.
- **Left to the builder:** tuning, track shapes, and bot driving (follow a racing line; use
  items sensibly; beatable).
