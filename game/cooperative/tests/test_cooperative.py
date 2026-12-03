import random

from cooperative.src import cooperative
from cooperative.src.cooperative import PLATFORM_HEIGHT, generate_initial_platforms


def test_initial_platforms_reach_target_count():
    for seed in range(20):
        random.seed(seed)
        platforms = []
        generate_initial_platforms(platforms)
        assert len(platforms) == 12  # full-width floor + 11 generated


def test_rejected_positions_are_retried(monkeypatch):
    """Force the first few spots to overlap; generation must still reach 12."""
    rng = random.Random(0)
    squeezed = {"left": 3}

    def fake_randint(a, b):
        if (a, b) == (60, 80) and squeezed["left"] > 0:
            squeezed["left"] -= 1
            return 5  # far too close to the previous platform
        return rng.randint(a, b)

    monkeypatch.setattr(cooperative.random, "randint", fake_randint)
    monkeypatch.setattr(cooperative.random, "choice", lambda seq: seq[0])
    monkeypatch.setattr(cooperative.random, "random", rng.random)
    platforms = []
    generate_initial_platforms(platforms)
    assert squeezed["left"] == 0
    assert len(platforms) == 12
    generated = sorted(p.y for p in platforms[1:])
    gaps = [b - a for a, b in zip(generated, generated[1:], strict=False)]
    assert min(gaps) >= PLATFORM_HEIGHT + 20
