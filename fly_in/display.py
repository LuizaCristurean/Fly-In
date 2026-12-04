"""Colored terminal view of the simulation."""

from typing import Optional

from fly_in.models import DroneMap, Zone, ZoneType
from fly_in.schedule import Schedule, Snapshot, TurnMove

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# 256-color codes. "black" is drawn dark gray, or it would be invisible
# on a dark terminal.
COLOR_CODES = {
    "red": 196, "green": 34, "blue": 33, "yellow": 226, "orange": 208,
    "purple": 129, "cyan": 51, "magenta": 201, "black": 244, "brown": 130,
    "crimson": 161, "darkred": 88, "gold": 220, "lime": 118, "maroon": 125,
    "violet": 177, "gray": 245, "grey": 245, "white": 255, "pink": 218,
}
RAINBOW = (196, 208, 226, 34, 51, 33, 129)
MAX_BAR = 12

TYPE_TAGS = {
    ZoneType.NORMAL: "normal",
    ZoneType.PRIORITY: "priority",
    ZoneType.RESTRICTED: "restricted",
    ZoneType.BLOCKED: "blocked",
}


class Palette:
    """Adds terminal colors to text, or leaves it plain.

    Args:
        enabled: False to get plain text (output to a file, NO_COLOR...).
    """

    def __init__(self, enabled: bool) -> None:
        self._enabled = enabled

    def paint(self, text: str, color: Optional[str]) -> str:
        """Return the text in the given color name.

        An unknown color, or no color, leaves the text unchanged. The
        color "rainbow" gives every letter its own color.
        """
        if not self._enabled or color is None:
            return text
        if color == "rainbow":
            return "".join(
                self._escape(RAINBOW[index % len(RAINBOW)]) + char
                for index, char in enumerate(text)) + RESET
        code = COLOR_CODES.get(color)
        if code is None:
            return text
        return f"{self._escape(code)}{text}{RESET}"

    def bold(self, text: str) -> str:
        """Return the text in bold."""
        return f"{BOLD}{text}{RESET}" if self._enabled else text

    def dim(self, text: str) -> str:
        """Return the text in a faint style."""
        return f"{DIM}{text}{RESET}" if self._enabled else text

    @staticmethod
    def _escape(code: int) -> str:
        """Return the escape sequence that selects a 256-color code."""
        return f"\033[38;5;{code}m"


class TerminalView:
    """Draws the simulation turn by turn, with the colors of the zones.

    Args:
        drone_map: The network the drones fly in.
        palette: Decides if colors are really used.
    """

    def __init__(self, drone_map: DroneMap, palette: Palette) -> None:
        self._map = drone_map
        self._palette = palette
        self._width = max(len(name) for name in drone_map.zones)
        limits = [zone.max_drones for zone in drone_map.zones.values()
                  if zone.name not in (drone_map.start, drone_map.end)]
        self._bar_width = min(MAX_BAR, max(limits, default=1))

    def render(self, schedule: Schedule) -> list[str]:
        """Return the whole view, one string per line."""
        lines = self._legend()
        for snapshot in schedule.snapshots(self._map):
            lines.extend(self._frame(snapshot, schedule.turn_count))
        return lines

    def _name(self, zone: Zone) -> str:
        """Return the name of a zone, padded and in its color."""
        return self._palette.paint(zone.name.ljust(self._width), zone.color)

    def _legend(self) -> list[str]:
        """Describe the map: every zone with its color and its limit."""
        drone_map = self._map
        lines = [self._palette.bold(
            f"{drone_map.nb_drones} drones: {drone_map.start} -> "
            f"{drone_map.end} ({len(drone_map.zones)} zones, "
            f"{len(drone_map.connections)} connections)")]
        for zone in drone_map.zones.values():
            if zone.name == drone_map.start:
                limit = "start"
            elif zone.name == drone_map.end:
                limit = "end"
            else:
                limit = f"max {zone.max_drones}"
            tag = TYPE_TAGS[zone.zone_type].ljust(10)
            if zone.zone_type is ZoneType.BLOCKED:
                tag = self._palette.dim(tag)
            lines.append(f"  {self._name(zone)}  {tag}  {limit}")
        lines.append("")
        return lines

    def _frame(self, snapshot: Snapshot, total: int) -> list[str]:
        """Draw the situation at the end of one turn."""
        drone_map = self._map
        title = self._palette.bold(f"Turn {snapshot.turn} of {total}")
        lines = [f"{title}   delivered "
                 f"{snapshot.delivered}/{drone_map.nb_drones}"]
        moves = "  ".join(self._move(move) for move in snapshot.moves)
        lines.append(f"  {moves}" if moves else "  (no move)")
        for zone in drone_map.zones.values():
            drones = snapshot.occupants.get(zone.name)
            if drones:
                lines.append(self._zone_line(zone, drones))
        for move in snapshot.flying:
            target = drone_map.zones[move.destination]
            arrival = self._palette.paint(move.destination, target.color)
            lines.append(f"  on connection  D{move.drone} "
                         f"({move.origin}->{arrival}), arrives next turn")
        lines.append("")
        return lines

    def _move(self, move: TurnMove) -> str:
        """Return a move, in the color of the zone it goes to."""
        zone = self._map.zones[move.destination]
        return self._palette.paint(move.label, zone.color)

    def _zone_line(self, zone: Zone, drones: list[int]) -> str:
        """Describe the drones that stand in one zone."""
        names = " ".join(f"D{drone}" for drone in drones)
        if zone.name == self._map.start:
            return f"  {self._name(zone)}  waiting: {names}"
        cells = min(zone.max_drones, MAX_BAR)
        bar = ("#" * min(len(drones), cells)).ljust(cells, ".")
        bar = self._palette.paint(bar.ljust(self._bar_width), zone.color)
        return (f"  {self._name(zone)}  {bar} "
                f"{len(drones)}/{zone.max_drones}  {names}")
