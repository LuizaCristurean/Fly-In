"""Tests for the colored terminal view."""

from fly_in.display import Palette, TerminalView
from fly_in.parser import MapParser
from fly_in.planner import Planner
from fly_in.schedule import Schedule

TEXT = """\
nb_drones: 2
start_hub: a 0 0 [color=green]
hub: r 1 0 [zone=restricted color=red]
hub: p 2 0 [zone=priority color=rainbow max_drones=2]
end_hub: b 3 0 [color=unknowncolor]
connection: a-r
connection: r-p
connection: p-b
"""


def view_lines(enabled: bool) -> list[str]:
    """Plan the test map and return its rendered view."""
    drone_map = MapParser().parse_text(TEXT)
    schedule = Schedule(Planner(drone_map).plan_all())
    return TerminalView(drone_map, Palette(enabled)).render(schedule)


def test_plain_view_shows_turns_zones_and_moves() -> None:
    """Without colors the text is readable and has no escape codes."""
    text = "\n".join(view_lines(False))
    assert "\033" not in text
    assert "Turn 1 of" in text
    assert "restricted" in text
    assert "D1-a-r" in text
    assert "on connection  D1 (a->r)" in text
    assert "delivered 2/2" in text


def test_colors_follow_the_zone_color() -> None:
    """A red zone is written with the red escape code."""
    text = "\n".join(view_lines(True))
    assert "\033[38;5;196m" in text


def test_palette_paint_rules() -> None:
    """Known colors are painted, unknown or missing ones are not."""
    palette = Palette(True)
    assert palette.paint("x", "red").startswith("\033[38;5;196m")
    assert palette.paint("x", "nosuchcolor") == "x"
    assert palette.paint("x", None) == "x"
    rainbow = palette.paint("ab", "rainbow")
    assert rainbow.count("\033[38;5;") == 2


def test_disabled_palette_changes_nothing() -> None:
    """With colors disabled every method returns the text unchanged."""
    palette = Palette(False)
    assert palette.paint("x", "red") == "x"
    assert palette.bold("x") == "x"
    assert palette.dim("x") == "x"
