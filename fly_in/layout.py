"""Where the zones and the drones are drawn in the graphical window."""

import math

from fly_in.models import DroneMap

MARGIN = 70.0
MIN_RADIUS = 11.0
MAX_RADIUS = 30.0


class MapLayout:
    """Turns the coordinates of the zones into positions in pixels.

    The y axis points up, as in the figures of the subject, so a zone
    with a bigger y is drawn higher in the window.

    Args:
        drone_map: The network to draw.
        width: Width of the drawing area, in pixels.
        height: Height of the drawing area, in pixels.
    """

    def __init__(self, drone_map: DroneMap, width: float,
                 height: float) -> None:
        self._map = drone_map
        xs = [zone.x for zone in drone_map.zones.values()]
        ys = [zone.y for zone in drone_map.zones.values()]
        self._min_x = min(xs)
        self._max_y = max(ys)
        span_x = max(xs) - self._min_x
        span_y = self._max_y - min(ys)
        self._step_x = self._step(width, span_x)
        self._step_y = self._step(height, span_y)
        if span_x and span_y:
            # Do not stretch a flat map too much.
            self._step_y = min(self._step_y, 2.2 * self._step_x)
        self._left = (width - self._step_x * span_x) / 2
        self._top = (height - self._step_y * span_y) / 2
        steps = [s for s in (self._step_x, self._step_y) if s > 0]
        unit = min(steps) if steps else 60.0
        self._base = min(MAX_RADIUS, max(MIN_RADIUS, unit * 0.32))
        self._label_chars = (
            max(6, int(1.9 * self._step_x / 5.5)) if self._step_x else 24)

    @staticmethod
    def _step(size: float, span: int) -> float:
        """Return the pixels of one coordinate unit (0 if all are equal)."""
        if span == 0:
            return 0.0
        return max(1.0, (size - 2 * MARGIN) / span)

    def center(self, zone: str) -> tuple[float, float]:
        """Return the (x, y) pixel position of the center of a zone."""
        found = self._map.zones[zone]
        x = self._left + (found.x - self._min_x) * self._step_x
        y = self._top + (self._max_y - found.y) * self._step_y
        return (x, y)

    def radius(self, zone: str) -> float:
        """Return the radius of the circle of a zone.

        The start and the end are the biggest, the others grow with the
        number of drones they can hold.
        """
        if zone in (self._map.start, self._map.end):
            return self._base * 1.3
        capacity = min(self._map.zones[zone].max_drones, 5)
        return self._base * (1 + 0.2 * (capacity - 1))

    @property
    def marker_half(self) -> float:
        """Return the half size of the diamond that stands for a drone."""
        return max(5.0, self._base * 0.45)

    def slots(self, zone: str, count: int) -> list[tuple[float, float]]:
        """Return where to draw `count` drones inside a zone, in a grid."""
        if count <= 0:
            return []
        center_x, center_y = self.center(zone)
        columns = math.ceil(math.sqrt(count))
        rows = math.ceil(count / columns)
        gap = self.marker_half * 2.2
        result = []
        for index in range(count):
            row, column = divmod(index, columns)
            result.append((
                center_x + (column - (columns - 1) / 2) * gap,
                center_y + (row - (rows - 1) / 2) * gap))
        return result

    def midpoint(self, zone_a: str, zone_b: str) -> tuple[float, float]:
        """Return the point halfway between two zones."""
        ax, ay = self.center(zone_a)
        bx, by = self.center(zone_b)
        return ((ax + bx) / 2, (ay + by) / 2)

    def label_position(self, zone: str) -> tuple[float, float]:
        """Return where the name of a zone is written.

        Neighbouring columns alternate between below and above the
        circle, so that long names do not touch each other.
        """
        x, y = self.center(zone)
        offset = self.radius(zone) + 10
        below = self._map.zones[zone].x % 2 == 0
        return (x, y + offset if below else y - offset)

    def short_name(self, zone: str) -> str:
        """Return the name of a zone, cut to fit between its neighbours."""
        if len(zone) <= self._label_chars:
            return zone
        return zone[:self._label_chars - 1] + "~"
