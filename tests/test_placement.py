"""Tests for the places of the drones in the window."""

from fly_in.layout import MapLayout
from fly_in.parser import MapParser
from fly_in.placement import Placer
from fly_in.planner import Planner
from fly_in.schedule import Schedule

TEXT = """\
nb_drones: 2
start_hub: a 0 0
hub: r 1 0 [zone=restricted]
hub: m 2 0
end_hub: b 3 0
connection: a-r
connection: r-m
connection: m-b
"""


def make() -> tuple[Placer, MapLayout]:
    """Plan the test map and build its placer."""
    drone_map = MapParser().parse_text(TEXT)
    schedule = Schedule(Planner(drone_map).plan_all())
    layout = MapLayout(drone_map, 800, 400)
    return Placer(drone_map, layout, schedule.snapshots(drone_map)), layout


def test_at_the_beginning_everyone_waits_at_the_start() -> None:
    """Turn 0: all the drones rest in the start zone."""
    placer, layout = make()
    places = placer.at(0)
    assert set(places) == {1, 2}
    assert all(p.resting and p.zone == "a" for p in places.values())
    assert placer.waiting_at_start(0) == 2
    assert placer.delivered(0) == 0


def test_a_drone_on_a_connection_is_halfway_and_in_no_zone() -> None:
    """Going to a restricted zone takes two turns: first turn is halfway."""
    placer, layout = make()
    place = placer.at(1)[1]
    assert place.zone is None and not place.resting
    assert (place.x, place.y) == layout.midpoint("a", "r")


def test_arrived_drones_rest_at_the_end() -> None:
    """At the last turn everyone is in the end zone and counted."""
    placer, layout = make()
    last = placer.last_turn
    places = placer.at(last)
    assert all(p.resting and p.zone == "b" for p in places.values())
    assert placer.delivered(last) == 2
    assert placer.waiting_at_start(last) == 0


def test_every_drone_has_a_place_at_every_turn() -> None:
    """No drone is ever lost between two turns."""
    placer, layout = make()
    for turn in range(placer.last_turn + 1):
        assert set(placer.at(turn)) == {1, 2}
