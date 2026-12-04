"""Where every drone is drawn at the end of every turn."""

from dataclasses import dataclass
from typing import Optional

from fly_in.layout import MapLayout
from fly_in.models import DroneMap
from fly_in.schedule import Snapshot


@dataclass(frozen=True)
class Placement:
    """The place of one drone in the window.

    Attributes:
        x: Horizontal position, in pixels.
        y: Vertical position, in pixels.
        zone: The zone the drone is in, or None while it is on a
            connection.
        resting: True when the drone waits in the start zone or has
            already arrived: such a drone is counted, not drawn.
    """

    x: float
    y: float
    zone: Optional[str]
    resting: bool


class Placer:
    """Computes the placements of all the drones, turn by turn.

    Args:
        drone_map: The network the drones fly in.
        layout: Where the zones are drawn.
        snapshots: The situation at the end of every turn.
    """

    def __init__(self, drone_map: DroneMap, layout: MapLayout,
                 snapshots: list[Snapshot]) -> None:
        self._map = drone_map
        self._layout = layout
        self._snapshots = snapshots

    @property
    def last_turn(self) -> int:
        """Return the number of the last turn."""
        return len(self._snapshots)

    def delivered(self, turn: int) -> int:
        """Return how many drones have arrived at the end of a turn."""
        if turn == 0:
            return 0
        return self._snapshots[turn - 1].delivered

    def at(self, turn: int) -> dict[int, Placement]:
        """Return the placement of every drone at the end of a turn.

        Args:
            turn: 0 is the situation before the first turn.
        """
        start = self._map.start
        if turn == 0:
            return {
                drone: self._resting(start)
                for drone in range(1, self._map.nb_drones + 1)
            }
        snapshot = self._snapshots[turn - 1]
        result: dict[int, Placement] = {}
        for zone, drones in snapshot.occupants.items():
            if zone == start:
                for drone in drones:
                    result[drone] = self._resting(zone)
                continue
            slots = self._layout.slots(zone, len(drones))
            for drone, (x, y) in zip(sorted(drones), slots):
                result[drone] = Placement(x, y, zone, False)
        for move in snapshot.flying:
            x, y = self._layout.midpoint(move.origin, move.destination)
            result[move.drone] = Placement(x, y, None, False)
        for drone in range(1, self._map.nb_drones + 1):
            if drone not in result:
                result[drone] = self._resting(self._map.end)
        return result

    def waiting_at_start(self, turn: int) -> int:
        """Return how many drones are still in the start zone."""
        return sum(
            1 for place in self.at(turn).values()
            if place.zone == self._map.start)

    def _resting(self, zone: str) -> Placement:
        """Return the placement of a drone that is counted, not drawn."""
        x, y = self._layout.center(zone)
        return Placement(x, y, zone, True)
