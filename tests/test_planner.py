"""Tests for the planner."""

import pytest

from fly_in.errors import UnsolvableError
from fly_in.parser import MapParser
from fly_in.planner import Hop, Planner


def plan(text: str) -> list[list[Hop]]:
    """Parse a map and return the routes found for its drones."""
    return Planner(MapParser().parse_text(text)).plan_all()


def finish_turn(routes: list[list[Hop]]) -> int:
    """Return the turn when the last drone arrives."""
    return max(route[-1].arrive_turn for route in routes)


LINEAR = """\
nb_drones: 2
start_hub: start 0 0
hub: w1 1 0
hub: w2 2 0
end_hub: goal 3 0
connection: start-w1
connection: w1-w2
connection: w2-goal
"""


def test_every_drone_gets_a_route() -> None:
    """There is one route per drone and each ends in the end zone."""
    routes = plan(LINEAR)
    assert len(routes) == 2
    assert all(route[-1].to_zone == "goal" for route in routes)


def test_single_file_corridor() -> None:
    """Two drones in a corridor of capacity one need four turns."""
    assert finish_turn(plan(LINEAR)) == 4


def test_restricted_zone_costs_two_turns() -> None:
    """Entering a restricted zone takes two turns, leaving it one."""
    routes = plan(
        "nb_drones: 1\nstart_hub: a 0 0\nhub: r 1 0 [zone=restricted]\n"
        "end_hub: b 2 0\nconnection: a-r\nconnection: r-b\n")
    first, second = routes[0]
    assert (first.start_turn, first.arrive_turn) == (1, 2)
    assert (second.start_turn, second.arrive_turn) == (3, 3)


def test_blocked_zone_is_never_used() -> None:
    """The planner goes around a blocked zone, even if it is shorter."""
    routes = plan(
        "nb_drones: 1\nstart_hub: a 0 0\nhub: x 1 0 [zone=blocked]\n"
        "hub: p 1 1\nhub: q 2 1\nend_hub: b 3 0\n"
        "connection: a-x\nconnection: x-b\n"
        "connection: a-p\nconnection: p-q\nconnection: q-b\n")
    visited = [hop.to_zone for hop in routes[0]]
    assert "x" not in visited
    assert finish_turn(routes) == 3


def test_priority_zone_is_preferred() -> None:
    """Between two routes of equal length, the priority one wins."""
    routes = plan(
        "nb_drones: 1\nstart_hub: a 0 0\nhub: n 1 1\n"
        "hub: p 1 -1 [zone=priority]\nend_hub: b 2 0\n"
        "connection: a-n\nconnection: n-b\n"
        "connection: a-p\nconnection: p-b\n")
    assert [hop.to_zone for hop in routes[0]] == ["p", "b"]


def test_zone_capacity_makes_drones_wait() -> None:
    """Three drones through a zone that holds one arrive turn by turn."""
    routes = plan(
        "nb_drones: 3\nstart_hub: a 0 0\nhub: m 1 0\nend_hub: b 2 0\n"
        "connection: a-m [max_link_capacity=3]\n"
        "connection: m-b [max_link_capacity=3]\n")
    arrivals = sorted(route[-1].arrive_turn for route in routes)
    assert arrivals == [2, 3, 4]


def test_disconnected_map_is_unsolvable() -> None:
    """A map where the end cannot be reached raises UnsolvableError."""
    with pytest.raises(UnsolvableError, match="no path"):
        plan("nb_drones: 1\nstart_hub: a 0 0\nhub: c 1 0\n"
             "end_hub: b 2 0\nconnection: a-c\n")


def test_path_through_blocked_zone_only_is_unsolvable() -> None:
    """If every path crosses a blocked zone there is no solution."""
    with pytest.raises(UnsolvableError):
        plan("nb_drones: 1\nstart_hub: a 0 0\n"
             "hub: x 1 0 [zone=blocked]\nend_hub: b 2 0\n"
             "connection: a-x\nconnection: x-b\n")
