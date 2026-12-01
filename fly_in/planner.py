"""Planning of the route of every drone, one drone after another."""

from collections import deque
from dataclasses import dataclass
from typing import Optional

from fly_in.errors import UnsolvableError
from fly_in.models import Connection, DroneMap, ZoneType
from fly_in.reservations import Reservations


@dataclass(frozen=True)
class Hop:
    """One crossing of a connection by a drone.

    Attributes:
        from_zone: Zone where the drone starts the crossing.
        to_zone: Zone where the drone arrives.
        connection: The connection that is crossed.
        start_turn: Turn during which the drone starts the crossing.
        arrive_turn: Turn at the end of which the drone is in to_zone.
            It equals start_turn for a normal move and start_turn + 1
            when to_zone is restricted.
    """

    from_zone: str
    to_zone: str
    connection: Connection
    start_turn: int
    arrive_turn: int


@dataclass(frozen=True)
class SearchState:
    """A place and a moment reached during the search of one drone.

    Attributes:
        zone: Zone where the drone is.
        turn: Turn at the end of which the drone is in the zone.
        priority_zones: How many priority zones were entered so far.
        moves: How many crossings were made so far.
        previous: The state this one comes from (None at the start).
        hop: The crossing made to get here (None when the drone waited).
    """

    zone: str
    turn: int
    priority_zones: int
    moves: int
    previous: Optional["SearchState"]
    hop: Optional[Hop]

    @property
    def rank(self) -> tuple[int, int]:
        """Return a key where a smaller value means a better state.

        Between two ways of being in the same place at the same time we
        prefer the one that crossed more priority zones, then the one
        with fewer crossings.
        """
        return (-self.priority_zones, self.moves)


class Planner:
    """Finds a route for every drone, without breaking any capacity.

    The drones are planned one after another. Each one takes the fastest
    route that fits in what the previous drones have not reserved yet,
    and may wait in a zone when the way is full.

    Args:
        drone_map: The network to cross.
    """

    def __init__(self, drone_map: DroneMap) -> None:
        self._map = drone_map

    def plan_all(self) -> list[list[Hop]]:
        """Return the route of every drone (index 0 is drone D1).

        Raises:
            UnsolvableError: If the end zone cannot be reached.
        """
        if not self._end_is_reachable():
            raise UnsolvableError(
                f"no path from '{self._map.start}' to '{self._map.end}'")
        reservations = Reservations(self._map)
        routes: list[list[Hop]] = []
        last_arrival = 0
        for _ in range(self._map.nb_drones):
            route = self._plan_one(reservations, last_arrival)
            self._reserve(reservations, route)
            routes.append(route)
            last_arrival = max(last_arrival, route[-1].arrive_turn)
        return routes

    def _end_is_reachable(self) -> bool:
        """Tell if the end can be reached from the start, ignoring drones."""
        seen = {self._map.start}
        queue = deque([self._map.start])
        while queue:
            zone = queue.popleft()
            for connection in self._map.links_of(zone):
                other = connection.other_end(zone)
                blocked = self._map.zones[other].zone_type is ZoneType.BLOCKED
                if other not in seen and not blocked:
                    seen.add(other)
                    queue.append(other)
        return self._map.end in seen

    def _plan_one(self, reservations: Reservations,
                  last_arrival: int) -> list[Hop]:
        """Find the fastest route of one drone, given the reservations.

        Args:
            reservations: What the previous drones already use.
            last_arrival: Turn when the last previous drone arrived.
        """
        # After last_arrival nothing is reserved any more, so the drone
        # needs at most two turns per zone from then on.
        limit = last_arrival + 2 * len(self._map.zones) + 2
        layers: dict[int, dict[str, SearchState]] = {
            0: {self._map.start: SearchState(
                self._map.start, 0, 0, 0, None, None)}
        }
        for turn in range(limit + 1):
            layer = layers.get(turn, {})
            if self._map.end in layer:
                return self._route_of(layer[self._map.end])
            for state in list(layer.values()):
                self._expand(state, reservations, layers)
        raise UnsolvableError("no route found for a drone")

    def _expand(self, state: SearchState, reservations: Reservations,
                layers: dict[int, dict[str, SearchState]]) -> None:
        """Add to the layers every place reachable from a state."""
        turn = state.turn + 1
        if reservations.zone_has_room(state.zone, turn):
            self._offer(layers, SearchState(
                state.zone, turn, state.priority_zones, state.moves,
                state, None))
        for connection in self._map.links_of(state.zone):
            target = connection.other_end(state.zone)
            zone_type = self._map.zones[target].zone_type
            if zone_type is ZoneType.BLOCKED:
                continue
            if not reservations.link_has_room(connection, turn):
                continue
            arrive = state.turn + zone_type.move_cost
            if not reservations.zone_has_room(target, arrive):
                continue
            hop = Hop(state.zone, target, connection, turn, arrive)
            bonus = 1 if zone_type is ZoneType.PRIORITY else 0
            self._offer(layers, SearchState(
                target, arrive, state.priority_zones + bonus,
                state.moves + 1, state, hop))

    @staticmethod
    def _offer(layers: dict[int, dict[str, SearchState]],
               state: SearchState) -> None:
        """Keep the state if it is the best known way to its place."""
        layer = layers.setdefault(state.turn, {})
        known = layer.get(state.zone)
        if known is None or state.rank < known.rank:
            layer[state.zone] = state

    @staticmethod
    def _route_of(final: SearchState) -> list[Hop]:
        """Walk back from the final state and return the crossings."""
        hops: list[Hop] = []
        state: Optional[SearchState] = final
        while state is not None:
            if state.hop is not None:
                hops.append(state.hop)
            state = state.previous
        hops.reverse()
        return hops

    def _reserve(self, reservations: Reservations,
                 route: list[Hop]) -> None:
        """Record in the reservations everything the route uses."""
        position_turn = 0
        for hop in route:
            for turn in range(position_turn + 1, hop.start_turn):
                reservations.reserve_zone(hop.from_zone, turn)
            reservations.reserve_link(hop.connection, hop.start_turn)
            reservations.reserve_zone(hop.to_zone, hop.arrive_turn)
            position_turn = hop.arrive_turn
