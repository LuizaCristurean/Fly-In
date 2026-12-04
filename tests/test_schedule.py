"""Tests for the schedule (the lines of the simulation)."""

from fly_in.parser import MapParser
from fly_in.planner import Planner
from fly_in.schedule import Schedule


def schedule_of(text: str) -> Schedule:
    """Parse a map, plan its drones and return the schedule."""
    drone_map = MapParser().parse_text(text)
    return Schedule(Planner(drone_map).plan_all())


def test_lines_of_a_corridor() -> None:
    """Two drones in a corridor advance one step per turn, in a column."""
    schedule = schedule_of(
        "nb_drones: 2\nstart_hub: s 0 0\nhub: a 1 0\nhub: b 2 0\n"
        "end_hub: g 3 0\nconnection: s-a\nconnection: a-b\n"
        "connection: b-g\n")
    assert schedule.lines() == [
        "D1-a", "D1-b D2-a", "D1-g D2-b", "D2-g"]
    assert schedule.turn_count == 4


def test_restricted_zone_is_written_in_two_turns() -> None:
    """The drone is on the connection first, then in the zone."""
    schedule = schedule_of(
        "nb_drones: 1\nstart_hub: a 0 0\nhub: r 1 0 [zone=restricted]\n"
        "end_hub: b 2 0\nconnection: a-r\nconnection: r-b\n")
    assert schedule.lines() == ["D1-a-r", "D1-r", "D1-b"]


def test_summary_mentions_the_turns() -> None:
    """The summary starts with the number of turns."""
    schedule = schedule_of(
        "nb_drones: 1\nstart_hub: a 0 0\nend_hub: b 1 0\n"
        "connection: a-b\n")
    assert schedule.summary().startswith("1 turns, 1 drones")
