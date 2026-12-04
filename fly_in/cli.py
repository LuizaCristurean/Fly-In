"""Command line of the program."""

import argparse
import importlib.util
import os
import sys

from fly_in.display import Palette, TerminalView
from fly_in.errors import DisplayError, FlyInError
from fly_in.models import DroneMap
from fly_in.parser import MapParser
from fly_in.planner import Planner
from fly_in.schedule import Schedule
from fly_in.validator import ScheduleValidator


class FlyInCli:
    """Reads a map, routes the drones and prints the simulation."""

    def run(self, argv: list[str]) -> int:
        """Run the program.

        Args:
            argv: The command line arguments, without the program name.

        Returns:
            The exit code: 0 on success, 1 when the map or the simulation
            is not valid, 130 when the user interrupts, 3 on a bug.
        """
        args = self._parse(argv)
        try:
            drone_map = MapParser().parse_file(args.map_file)
            routes = Planner(drone_map).plan_all()
            schedule = Schedule(routes)
            ScheduleValidator(drone_map).check(schedule.lines())
        except FlyInError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            print("interrupted", file=sys.stderr)
            return 130
        except Exception as error:  # last resort: never show a traceback
            print(f"unexpected error: {error}", file=sys.stderr)
            return 3
        window = args.visual
        terminal = args.terminal
        if window and not self._tk_available():
            print("warning: tkinter is not installed, so the window "
                  "cannot open; showing the terminal view instead",
                  file=sys.stderr)
            window, terminal = False, True
        if terminal:
            palette = Palette(sys.stdout.isatty()
                              and "NO_COLOR" not in os.environ)
            lines = TerminalView(drone_map, palette).render(schedule)
        else:
            lines = schedule.lines()
        for line in lines:
            print(line)
        print(schedule.summary(), file=sys.stderr)
        if window:
            return self._open_window(drone_map, schedule, args.map_file)
        return 0

    @staticmethod
    def _tk_available() -> bool:
        """Tell whether this Python was built with Tk (for the window)."""
        return importlib.util.find_spec("_tkinter") is not None

    @staticmethod
    def _open_window(drone_map: DroneMap, schedule: Schedule,
                     title: str) -> int:
        """Show the graphical window; return the exit code."""
        from fly_in.gui import MapWindow
        try:
            MapWindow(drone_map, schedule, title).run()
        except DisplayError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130
        return 0

    @staticmethod
    def _parse(argv: list[str]) -> argparse.Namespace:
        """Read the command line arguments."""
        parser = argparse.ArgumentParser(
            prog="main.py",
            description="Route a fleet of drones through a network.")
        parser.add_argument("map_file", help="path of the map to load")
        parser.add_argument(
            "--visual", action="store_true",
            help="also open a window with the colored map and the drones")
        parser.add_argument(
            "--terminal", action="store_true",
            help="print a colored turn by turn view instead of the "
                 "plain output")
        return parser.parse_args(argv)
