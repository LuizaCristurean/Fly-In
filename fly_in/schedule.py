"""The moves of all the drones, turn by turn, in the output format."""

from dataclasses import dataclass
from typing import Optional

from fly_in.models import DroneMap
from fly_in.planner import Hop


@dataclass(frozen=True)
class TurnMove:
    """What one drone does during one turn (a drone that waits has none).

    Attributes:
        drone: Number of the drone (D1 is 1).
        origin: Zone where the crossing started.
        destination: Zone where the crossing ends.
        in_flight: True when the drone is still on the connection towards
            a restricted zone and arrives only on the next turn.
    """

    drone: int
    origin: str
    destination: str
    in_flight: bool

    @property
    def label(self) -> str:
        """Return the move as written in the output (D1-zone or D1-a-b)."""
        if self.in_flight:
            return f"D{self.drone}-{self.origin}-{self.destination}"
        return f"D{self.drone}-{self.destination}"


@dataclass(frozen=True)
class Snapshot:
    """The situation at the end of one turn.

    Attributes:
        turn: Number of the turn (the first is 1).
        moves: The moves made during this turn.
        occupants: For each zone, the drones standing in it. The end zone
            never appears: the drones that reach it are delivered.
        flying: The drones that are on a connection towards a restricted
            zone (they arrive on the next turn).
        delivered: How many drones have reached the end zone so far.
    """

    turn: int
    moves: tuple[TurnMove, ...]
    occupants: dict[str, list[int]]
    flying: tuple[TurnMove, ...]
    delivered: int


class Schedule:
    """All the moves of all the drones, grouped by turn.

    Args:
        routes: The route of every drone (index 0 is drone D1).
    """

    def __init__(self, routes: list[list[Hop]]) -> None:
        self._arrivals = [route[-1].arrive_turn for route in routes]
        self._move_count = sum(len(route) for route in routes)
        self._turns: list[list[TurnMove]] = [
            [] for _ in range(max(self._arrivals))
        ]
        for number, route in enumerate(routes, start=1):
            for hop in route:
                in_flight = hop.arrive_turn != hop.start_turn
                self._add(hop.start_turn, TurnMove(
                    number, hop.from_zone, hop.to_zone, in_flight))
                if in_flight:
                    self._add(hop.arrive_turn, TurnMove(
                        number, hop.from_zone, hop.to_zone, False))
        for moves in self._turns:
            moves.sort(key=lambda move: move.drone)

    def _add(self, turn: int, move: TurnMove) -> None:
        """Put a move in the list of the given turn (the first is 1)."""
        self._turns[turn - 1].append(move)

    @property
    def turns(self) -> list[list[TurnMove]]:
        """Return the moves of each turn (index 0 is turn 1)."""
        return self._turns

    @property
    def turn_count(self) -> int:
        """Return how many turns the simulation lasts."""
        return len(self._turns)

    def lines(self) -> list[str]:
        """Return one line of text per turn, as the subject requires."""
        return [" ".join(move.label for move in moves)
                for moves in self._turns]

    def summary(self) -> str:
        """Return a one-line description of how good the schedule is."""
        drones = len(self._arrivals)
        average = sum(self._arrivals) / drones
        per_turn = self._move_count / self.turn_count
        return (f"{self.turn_count} turns, {drones} drones, "
                f"{self._move_count} moves "
                f"({per_turn:.1f} per turn), "
                f"average arrival on turn {average:.1f}")

    def snapshots(self, drone_map: DroneMap) -> list[Snapshot]:
        """Return the situation at the end of every turn.

        Args:
            drone_map: The network the drones fly in.
        """
        where: dict[int, Optional[str]] = {
            drone: drone_map.start
            for drone in range(1, len(self._arrivals) + 1)
        }
        delivered = 0
        result: list[Snapshot] = []
        for number, moves in enumerate(self._turns, start=1):
            flying: list[TurnMove] = []
            for move in moves:
                if move.in_flight:
                    where[move.drone] = None
                    flying.append(move)
                elif move.destination == drone_map.end:
                    del where[move.drone]
                    delivered += 1
                else:
                    where[move.drone] = move.destination
            occupants: dict[str, list[int]] = {}
            for drone, zone in where.items():
                if zone is not None:
                    occupants.setdefault(zone, []).append(drone)
            result.append(Snapshot(
                number, tuple(moves), occupants, tuple(flying), delivered))
        return result
