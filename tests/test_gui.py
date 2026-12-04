"""Tests for the graphical window (skipped when there is no screen)."""

import pytest

from fly_in.parser import MapParser
from fly_in.planner import Planner
from fly_in.schedule import Schedule

tkinter = pytest.importorskip("tkinter")

TEXT = """\
nb_drones: 2
start_hub: a 0 0 [color=green]
hub: r 1 0 [zone=restricted color=red]
hub: p 2 0 [zone=priority color=rainbow max_drones=2]
hub: x 2 1 [zone=blocked color=black]
end_hub: b 3 0 [color=unknowncolor]
connection: a-r
connection: r-p
connection: p-b [max_link_capacity=2]
connection: p-x
"""


def test_window_steps_through_all_the_turns() -> None:
    """The window opens, draws every turn and goes back to the start."""
    from fly_in.gui import MapWindow
    drone_map = MapParser().parse_text(TEXT)
    schedule = Schedule(Planner(drone_map).plan_all())
    try:
        window = MapWindow(drone_map, schedule, "test")
    except Exception as error:
        pytest.skip(f"no screen available: {error}")
    last = window._placer.last_turn
    for _ in range(last):
        window._step(1)
        window._root.update()
        window._cancel()
    window._show_turn(last)
    assert window._turn == last
    window._restart()
    assert window._turn == 0
    window._close()
