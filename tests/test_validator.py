"""Tests for the validator that replays a simulation."""

import pytest

from fly_in.errors import InvalidScheduleError
from fly_in.parser import MapParser
from fly_in.validator import ScheduleValidator

TEXT = """\
nb_drones: 2
start_hub: a 0 0
hub: m 1 0
hub: r 2 0 [zone=restricted]
hub: x 1 1 [zone=blocked]
end_hub: b 3 0
connection: a-m [max_link_capacity=2]
connection: m-r [max_link_capacity=2]
connection: r-b [max_link_capacity=2]
connection: a-x
"""


def check(lines: list[str]) -> None:
    """Run the validator on the test map."""
    ScheduleValidator(MapParser().parse_text(TEXT)).check(lines)


def test_a_correct_simulation_is_accepted() -> None:
    """Drone one goes first, drone two follows one turn later."""
    check(["D1-m", "D1-m-r D2-m", "D1-r D2-m-r", "D1-b D2-r", "D2-b"])


@pytest.mark.parametrize("lines, message", [
    (["D1-m D2-m"], "holds 2 drones"),
    (["D1-x"], "blocked"),
    (["D1-b"], "no such connection"),
    (["D9-m"], "no drone D9"),
    (["D1-m D1-m"], "moves twice"),
    (["D1-m", "D1-m-r", ""], "must leave its connection"),
    (["D1-m", "D1-m-r", "D2-m"], "must leave its connection"),
    (["D1-m", "D1-m-r", "D1-r", "D1-b"], "did not reach"),
    (["hello"], "not a valid move"),
])
def test_broken_simulations_are_refused(lines: list[str],
                                        message: str) -> None:
    """Each broken rule gives a clear error with the turn."""
    with pytest.raises(InvalidScheduleError, match=message):
        check(lines)


def test_link_capacity_is_checked() -> None:
    """Three drones cannot cross a link of capacity two together."""
    text = TEXT.replace("nb_drones: 2", "nb_drones: 3")
    text = text.replace("hub: m 1 0", "hub: m 1 0 [max_drones=3]")
    validator = ScheduleValidator(MapParser().parse_text(text))
    with pytest.raises(InvalidScheduleError, match="over its capacity"):
        validator.check(["D1-m D2-m D3-m"])


def test_zone_must_be_entered_through_its_connection() -> None:
    """A restricted zone cannot be entered like a normal one."""
    with pytest.raises(InvalidScheduleError, match="restricted"):
        check(["D1-m", "D1-r"])


def test_arrival_in_the_wrong_zone_is_refused() -> None:
    """A drone on a connection must arrive in the zone it was going to."""
    with pytest.raises(InvalidScheduleError, match="must arrive in 'r'"):
        check(["D1-m", "D1-m-r", "D1-m"])
