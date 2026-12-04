"""Tests for the layout of the map in the window."""

from fly_in.layout import MapLayout
from fly_in.parser import MapParser

TEXT = """\
nb_drones: 3
start_hub: a 0 0
hub: up 1 2 [max_drones=3]
hub: down 1 -2
end_hub: b 4 0
connection: a-up
connection: a-down
connection: up-b
connection: down-b
"""


def make_layout() -> MapLayout:
    """Build the layout of the test map in a 1000 x 600 area."""
    return MapLayout(MapParser().parse_text(TEXT), 1000, 600)


def test_left_to_right_and_y_axis_points_up() -> None:
    """A bigger x is further right, a bigger y is higher (smaller y px)."""
    layout = make_layout()
    assert layout.center("a")[0] < layout.center("up")[0]
    assert layout.center("up")[0] < layout.center("b")[0]
    assert layout.center("up")[1] < layout.center("a")[1]
    assert layout.center("down")[1] > layout.center("a")[1]


def test_everything_stays_inside_the_area() -> None:
    """All the zones are drawn with a margin inside the window."""
    layout = make_layout()
    for name in ("a", "up", "down", "b"):
        x, y = layout.center(name)
        assert 0 < x < 1000
        assert 0 < y < 600


def test_start_and_end_are_bigger_and_capacity_grows_the_circle() -> None:
    """The radius follows the importance of the zone."""
    layout = make_layout()
    assert layout.radius("a") > layout.radius("down")
    assert layout.radius("up") > layout.radius("down")


def test_slots_are_distinct_and_around_the_center() -> None:
    """Several drones in one zone do not sit on the same point."""
    layout = make_layout()
    slots = layout.slots("up", 3)
    assert len(set(slots)) == 3
    assert layout.slots("up", 0) == []
    assert layout.slots("up", 1) == [layout.center("up")]


def test_midpoint_is_between_the_two_zones() -> None:
    """A drone on a connection is drawn halfway."""
    layout = make_layout()
    x, y = layout.midpoint("a", "b")
    assert x == (layout.center("a")[0] + layout.center("b")[0]) / 2
    assert y == (layout.center("a")[1] + layout.center("b")[1]) / 2


def test_long_names_are_shortened() -> None:
    """A name that does not fit is cut and marked with a tilde."""
    layout = make_layout()
    assert layout.short_name("up") == "up"
    cut = layout.short_name("x" * 80)
    assert len(cut) < 80 and cut.endswith("~")


def test_flat_map_with_a_single_row() -> None:
    """When all the zones have the same y the layout still works."""
    text = "nb_drones: 1\nstart_hub: a 0 0\nend_hub: b 3 0\n" \
           "connection: a-b\n"
    layout = MapLayout(MapParser().parse_text(text), 800, 500)
    assert layout.center("a")[1] == layout.center("b")[1] == 250
