from snake_arena.src.snake_arena import (
    GRID_WIDTH,
    MAX_ROUNDS,
    RIGHT,
    SnakeState,
    gather_collision_victims,
    in_bounds,
    match_outcome,
    relocate_if_out_of_bounds,
    resolve_bites,
)


def snake(player_id, body, direction=RIGHT):
    return SnakeState(
        player_id=player_id,
        color=(0, 0, 0),
        body=list(body),
        direction=direction,
        next_direction=direction,
    )


def collide(players, old_heads, now=10.0):
    immunity, _ = resolve_bites(players, now)
    planned = {s.player_id: s.body[0] for s in players}
    return gather_collision_victims(players, old_heads, planned, now, immunity)


def test_biter_is_not_damaged_by_the_body_it_bit():
    attacker = snake(1, [(8, 10), (8, 9), (8, 8), (8, 7)])
    defender = snake(2, [(10, 10), (9, 10), (8, 10), (7, 10), (6, 10), (5, 10)])
    victims = collide([attacker, defender], {1: (8, 9), 2: (9, 10)})
    assert victims == set()
    assert (len(defender.body), attacker.pending_growth) == (5, 1)


def test_biting_a_minimum_length_snake_is_not_self_damage():
    attacker = snake(1, [(9, 10), (9, 9), (9, 8)])
    defender = snake(2, [(10, 10), (9, 10)])
    victims = collide([attacker, defender], {1: (9, 9), 2: (9, 10)}, now=10.0)
    assert victims == set()
    assert len(defender.body) == 2
    # ...but the cooldown still starts, so staying inside is punished next tick.
    assert attacker.bite_cooldown_until > 10.0
    victims = collide([attacker, defender], {1: (9, 10), 2: (9, 10)}, now=10.1)
    assert 1 in victims


def test_out_of_bounds_snake_is_moved_back_on_the_board():
    runaway = snake(1, [(GRID_WIDTH, 5), (GRID_WIDTH - 1, 5), (GRID_WIDTH - 2, 5)])
    other = snake(2, [(20, 20), (19, 20)])
    assert relocate_if_out_of_bounds(runaway, [runaway, other])
    assert all(in_bounds(cell) for cell in runaway.body)
    assert len(runaway.body) == 3


def test_in_bounds_snake_is_left_alone():
    s = snake(1, [(5, 5), (4, 5)])
    assert not relocate_if_out_of_bounds(s, [s])
    assert s.body == [(5, 5), (4, 5)]


def test_match_continues_until_target_or_last_round():
    assert match_outcome([1, 0], 2) == (False, None)


def test_match_won_by_player_reaching_target():
    assert match_outcome([1, 3], 4) == (True, 1)


def test_tied_match_is_a_draw_not_lowest_player():
    assert match_outcome([3, 3], 4) == (True, None)
    assert match_outcome([2, 2, 1], MAX_ROUNDS) == (True, None)


def test_last_round_unique_leader_wins():
    assert match_outcome([2, 1], MAX_ROUNDS) == (True, 0)
