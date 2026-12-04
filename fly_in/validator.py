"""Replays the output of a simulation and checks every rule."""

import re
from typing import Optional

from fly_in.errors import InvalidScheduleError
from fly_in.models import Connection, DroneMap, ZoneType

TOKEN = re.compile(r"D([0-9]+)-(.+)")


class ScheduleValidator:
    """Checks the lines of a simulation, knowing nothing about the planner.

    It reads the text like a reviewer would: it keeps track of where each
    drone is and, for every turn, checks the movement rules, the zone
    capacities and the link capacities.

    Args:
        drone_map: The network the drones fly in.
    """

    def __init__(self, drone_map: DroneMap) -> None:
        self._map = drone_map
        self._reset()

    def _reset(self) -> None:
        """Put every drone in the start zone and clear the turn state."""
        self._at: dict[int, str] = {
            drone: self._map.start
            for drone in range(1, self._map.nb_drones + 1)
        }
        self._crossing: dict[int, str] = {}
        self._pending: dict[int, str] = {}
        self._delivered: set[int] = set()
        self._moved: set[int] = set()
        self._link_use: dict[str, int] = {}

    def check(self, lines: list[str]) -> None:
        """Replay the whole simulation.

        Args:
            lines: One text line per turn.

        Raises:
            InvalidScheduleError: At the first rule that is broken.
        """
        self._reset()
        for number, line in enumerate(lines, start=1):
            self._play_turn(number, line)
        missing = self._map.nb_drones - len(self._delivered)
        if missing:
            raise InvalidScheduleError(
                f"{missing} drone(s) did not reach '{self._map.end}'")

    def _play_turn(self, number: int, line: str) -> None:
        """Apply the moves of one turn, then check the state it leaves."""
        self._pending = self._crossing
        self._crossing = {}
        self._moved = set()
        self._link_use = {}
        for token in line.split():
            self._play_token(number, token)
        if self._pending:
            drone = min(self._pending)
            raise InvalidScheduleError(
                f"turn {number}: D{drone} must leave its connection")
        self._check_zones(number)

    def _play_token(self, number: int, token: str) -> None:
        """Apply one 'D<id>-<target>' move."""
        found = TOKEN.fullmatch(token)
        if found is None:
            raise InvalidScheduleError(
                f"turn {number}: '{token}' is not a valid move")
        drone = int(found.group(1))
        target = found.group(2)
        if drone not in range(1, self._map.nb_drones + 1):
            raise InvalidScheduleError(
                f"turn {number}: there is no drone D{drone}")
        if drone in self._moved:
            raise InvalidScheduleError(
                f"turn {number}: D{drone} moves twice")
        self._moved.add(drone)
        if drone in self._pending:
            self._arrive(number, drone, target)
        elif drone in self._delivered:
            raise InvalidScheduleError(
                f"turn {number}: D{drone} is already delivered")
        else:
            self._depart(number, drone, target)

    def _arrive(self, number: int, drone: int, target: str) -> None:
        """A drone that was crossing a connection reaches its zone."""
        expected = self._pending.pop(drone)
        if target != expected:
            raise InvalidScheduleError(
                f"turn {number}: D{drone} must arrive in '{expected}'")
        self._land(drone, expected)

    def _depart(self, number: int, drone: int, target: str) -> None:
        """A drone that stands in a zone starts to move."""
        origin = self._at[drone]
        crossing = "-" in target
        if crossing:
            names = target.split("-")
            if len(names) != 2 or names[0] != origin:
                raise InvalidScheduleError(
                    f"turn {number}: D{drone} is in '{origin}', "
                    f"so '{target}' is not a valid move")
            destination = names[1]
        else:
            destination = target
        zone = self._map.zones.get(destination)
        connection: Optional[Connection] = None
        if zone is not None:
            connection = self._map.connection_between(origin, destination)
        if zone is None or connection is None:
            raise InvalidScheduleError(
                f"turn {number}: D{drone} cannot go from '{origin}' "
                f"to '{destination}': no such connection")
        if zone.zone_type is ZoneType.BLOCKED:
            raise InvalidScheduleError(
                f"turn {number}: zone '{destination}' is blocked")
        restricted = zone.zone_type is ZoneType.RESTRICTED
        if restricted != crossing:
            raise InvalidScheduleError(
                f"turn {number}: a move towards the restricted zone "
                f"'{destination}' must be written D{drone}-{origin}-"
                f"{destination} first, and only a restricted zone can be "
                "written that way")
        used = self._link_use.get(connection.name, 0) + 1
        if used > connection.max_link_capacity:
            raise InvalidScheduleError(
                f"turn {number}: connection '{connection.name}' is "
                "over its capacity")
        self._link_use[connection.name] = used
        del self._at[drone]
        if crossing:
            self._crossing[drone] = destination
        else:
            self._land(drone, destination)

    def _land(self, drone: int, zone: str) -> None:
        """Put a drone in a zone, or deliver it when it is the end."""
        if zone == self._map.end:
            self._delivered.add(drone)
        else:
            self._at[drone] = zone

    def _check_zones(self, number: int) -> None:
        """Check that no zone holds more drones than it may."""
        counts: dict[str, int] = {}
        for zone in self._at.values():
            counts[zone] = counts.get(zone, 0) + 1
        for zone, count in counts.items():
            limit: Optional[int] = None
            if zone != self._map.start:
                limit = self._map.zones[zone].max_drones
            if limit is not None and count > limit:
                raise InvalidScheduleError(
                    f"turn {number}: zone '{zone}' holds {count} drones "
                    f"but its limit is {limit}")
