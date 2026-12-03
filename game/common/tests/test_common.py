from common import PowerUpType


def test_powerup_type_str_and_repr_use_name():
    kind = PowerUpType("Shield")
    assert (str(kind), repr(kind)) == ("Shield", "Shield")


def test_powerup_types_are_hashable_value_objects():
    assert PowerUpType("A") == PowerUpType("A")
    assert len({PowerUpType("A"), PowerUpType("A"), PowerUpType("B")}) == 2
