"""Graphical window that shows the drones flying through the map."""

import tkinter as tk
from typing import Literal, Optional

from fly_in.colors import DEFAULT_FILL, RAINBOW_HEX, contrast_text, hex_for
from fly_in.errors import DisplayError
from fly_in.layout import MapLayout
from fly_in.models import Connection, DroneMap, Zone, ZoneType
from fly_in.placement import Placement, Placer
from fly_in.schedule import Schedule

BACKGROUND = "#fbfbfd"
LINK_COLOR = "#adb5bd"
INK = "#212529"
SOFT_INK = "#6c757d"
DRONE_FILL = "#1b2a41"
RESTRICTED_RING = "#c92a2a"
PRIORITY_RING = "#e8b923"
LEGEND_HEIGHT = 40
GLIDE_FRAMES = 12
GLIDE_MS = 25
FONT = "Helvetica"


class MapWindow:
    """A window with the map in color and the drones moving on it.

    Zones are circles filled with their color, links are lines (thicker
    when they carry more drones) and every drone is a small tag with its
    number. The buttons (or the keys) play, pause and step the turns.

    Args:
        drone_map: The network to draw.
        schedule: The moves of the drones.
        title: Text shown in the title bar of the window.

    Raises:
        DisplayError: If no window can be opened (no screen available).
    """

    def __init__(self, drone_map: DroneMap, schedule: Schedule,
                 title: str) -> None:
        self._map = drone_map
        self._snapshots = schedule.snapshots(drone_map)
        try:
            self._root = tk.Tk()
        except tk.TclError as error:
            raise DisplayError(f"cannot open a window: {error}") from error
        self._root.title(f"Fly-In - {title}")
        width = min(1400, self._root.winfo_screenwidth() - 60)
        height = min(700, self._root.winfo_screenheight() - 260)
        self._layout = MapLayout(drone_map, width, height)
        self._placer = Placer(drone_map, self._layout, self._snapshots)
        self._turn = 0
        self._playing = False
        self._job: Optional[str] = None
        self._canvas = tk.Canvas(
            self._root, width=width, height=height + LEGEND_HEIGHT,
            bg=BACKGROUND, highlightthickness=0)
        self._canvas.pack()
        self._build_controls()
        self._draw_map(height)
        self._root.protocol("WM_DELETE_WINDOW", self._close)
        self._show_turn(0)

    def run(self) -> None:
        """Show the window until the user closes it."""
        self._root.mainloop()

    # ----- controls -----------------------------------------------------

    def _build_controls(self) -> None:
        """Create the buttons, the speed slider and the status texts."""
        bar = tk.Frame(self._root)
        bar.pack(fill="x", padx=8, pady=6)
        buttons = (
            ("|<  Restart", self._restart),
            ("<  Back", lambda: self._step(-1)),
            ("Next  >", lambda: self._step(1)),
        )
        for text, command in buttons:
            tk.Button(bar, text=text, command=command,
                      takefocus=0).pack(side="left", padx=2)
        self._play_button = tk.Button(
            bar, text="Play", width=8, command=self._toggle_play,
            takefocus=0)
        self._play_button.pack(side="left", padx=2)
        tk.Label(bar, text="Speed").pack(side="left", padx=(14, 2))
        self._speed = tk.Scale(
            bar, from_=1, to=5, orient="horizontal", length=110,
            takefocus=0)
        self._speed.set(3)
        self._speed.pack(side="left")
        self._status = tk.Label(bar, font=(FONT, 11, "bold"))
        self._status.pack(side="left", padx=18)
        self._moves = tk.Label(
            self._root, anchor="w", justify="left", fg=SOFT_INK,
            font=(FONT, 10))
        self._moves.pack(fill="x", padx=10, pady=(0, 8))
        self._root.bind("<space>", lambda event: self._toggle_play())
        self._root.bind("<Right>", lambda event: self._step(1))
        self._root.bind("<Left>", lambda event: self._step(-1))
        self._root.bind("<Home>", lambda event: self._restart())
        self._root.bind("<Escape>", lambda event: self._close())
        self._root.bind("q", lambda event: self._close())

    def _close(self) -> None:
        """Stop the animation and close the window."""
        self._playing = False
        self._cancel()
        self._root.destroy()

    def _cancel(self) -> None:
        """Stop the animation step that is waiting, if any."""
        if self._job is not None:
            self._root.after_cancel(self._job)
            self._job = None

    def _restart(self) -> None:
        """Go back to the situation before the first turn."""
        self._playing = False
        self._play_button.config(text="Play")
        self._cancel()
        self._show_turn(0)

    def _toggle_play(self) -> None:
        """Start or pause the animation."""
        if self._playing:
            self._playing = False
            self._play_button.config(text="Play")
            return
        if self._turn == self._placer.last_turn:
            self._cancel()
            self._show_turn(0)
        self._playing = True
        self._play_button.config(text="Pause")
        if self._job is None:
            self._step(1)

    def _step(self, delta: int) -> None:
        """Move one turn forward or back, with a short glide."""
        target = self._turn + delta
        if not 0 <= target <= self._placer.last_turn:
            return
        self._cancel()
        before = self._placer.at(self._turn)
        self._show_turn(target, draw=False)
        self._glide(before, self._placer.at(target), 1)

    # ----- animation ----------------------------------------------------

    def _show_turn(self, turn: int, draw: bool = True) -> None:
        """Make a turn the current one and update the texts."""
        self._turn = turn
        last = self._placer.last_turn
        delivered = self._placer.delivered(turn)
        self._status.config(
            text=f"Turn {turn}/{last}   arrived {delivered}/"
                 f"{self._map.nb_drones}")
        if turn == 0:
            text = "Before the first turn: all the drones are at the start"
        else:
            labels = [m.label for m in self._snapshots[turn - 1].moves]
            text = " ".join(labels)
            if len(text) > 150:
                text = text[:147] + "..."
        self._moves.config(text=text)
        if draw:
            places = self._placer.at(turn)
            self._draw_drones(places, places, 1.0)

    def _glide(self, before: dict[int, Placement],
               after: dict[int, Placement], frame: int) -> None:
        """Draw one picture of the move and plan the next one."""
        self._draw_drones(before, after, frame / GLIDE_FRAMES)
        if frame < GLIDE_FRAMES:
            self._job = self._root.after(
                GLIDE_MS, lambda: self._glide(before, after, frame + 1))
            return
        self._job = None
        if not self._playing:
            return
        if self._turn == self._placer.last_turn:
            self._playing = False
            self._play_button.config(text="Play")
            return
        pause = 1100 - 200 * int(self._speed.get())
        self._job = self._root.after(pause, self._next_turn)

    def _next_turn(self) -> None:
        """Called by the timer while playing."""
        self._job = None
        self._step(1)

    def _draw_drones(self, before: dict[int, Placement],
                     after: dict[int, Placement], fraction: float) -> None:
        """Draw the drones between their old and their new place."""
        self._canvas.delete("drones")
        self._canvas.delete("counts")
        for drone, new in after.items():
            old = before[drone]
            if old.resting and new.resting:
                continue
            x = old.x + (new.x - old.x) * fraction
            y = old.y + (new.y - old.y) * fraction
            self._draw_drone(drone, x, y)
        self._draw_counts()

    def _draw_drone(self, drone: int, x: float, y: float) -> None:
        """Draw one drone as a small tag with its number."""
        text = f"D{drone}"
        half_width = 5 + 3.2 * len(text)
        self._canvas.create_rectangle(
            x - half_width, y - 8, x + half_width, y + 8,
            fill=DRONE_FILL, outline="#ffffff", width=1, tags="drones")
        self._canvas.create_text(
            x, y, text=text, fill="#ffffff", font=(FONT, 8, "bold"),
            tags="drones")

    def _draw_counts(self) -> None:
        """Write how many drones wait at the start and have arrived."""
        waiting = self._placer.waiting_at_start(self._turn)
        delivered = self._placer.delivered(self._turn)
        total = self._map.nb_drones
        self._write_count(self._map.start, f"{waiting} waiting")
        self._write_count(self._map.end, f"{delivered}/{total} arrived")

    def _write_count(self, zone: str, text: str) -> None:
        """Write a text on the side of a zone opposite to its name."""
        x, y = self._layout.center(zone)
        offset = self._layout.radius(zone) + 12
        _, name_y = self._layout.label_position(zone)
        anchor: Literal["n", "s"] = "n"
        if name_y > y:
            y -= offset
            anchor = "s"
        else:
            y += offset
        self._canvas.create_text(
            x, y, text=text, anchor=anchor, fill=INK,
            font=(FONT, 10, "bold"), tags="counts")

    # ----- the map ------------------------------------------------------

    def _draw_map(self, height: int) -> None:
        """Draw the links, the zones and the legend (they never move)."""
        for connection in self._map.connections:
            self._draw_link(connection)
        for zone in self._map.zones.values():
            self._draw_zone(zone)
        self._draw_legend(height)

    def _draw_link(self, connection: Connection) -> None:
        """Draw a connection; a thicker line carries more drones."""
        ax, ay = self._layout.center(connection.zone_a)
        bx, by = self._layout.center(connection.zone_b)
        capacity = connection.max_link_capacity
        self._canvas.create_line(
            ax, ay, bx, by, fill=LINK_COLOR, width=min(10, 2 * capacity))
        if capacity > 1:
            x, y = self._layout.midpoint(connection.zone_a,
                                         connection.zone_b)
            self._canvas.create_text(
                x, y - 9, text=f"x{capacity}", fill=SOFT_INK,
                font=(FONT, 8))

    def _draw_zone(self, zone: Zone) -> None:
        """Draw a zone: a circle in its color, with a ring for its kind."""
        x, y = self._layout.center(zone.name)
        radius = self._layout.radius(zone.name)
        box = (x - radius, y - radius, x + radius, y + radius)
        fill = hex_for(zone.color) or DEFAULT_FILL
        if zone.color == "rainbow":
            self._draw_rainbow(box)
        else:
            self._canvas.create_oval(*box, fill=fill, outline="")
        self._draw_ring(zone.zone_type, box)
        if zone.name in (self._map.start, self._map.end):
            gap = 5
            self._canvas.create_oval(
                box[0] - gap, box[1] - gap, box[2] + gap, box[3] + gap,
                outline=INK, width=2)
        elif zone.max_drones > 1:
            self._canvas.create_text(
                x, y, text=f"x{zone.max_drones}", fill=contrast_text(
                    fill if zone.color != "rainbow" else "#1c7ed6"),
                font=(FONT, 9, "bold"))
        label_x, label_y = self._layout.label_position(zone.name)
        self._canvas.create_text(
            label_x, label_y, text=self._layout.short_name(zone.name),
            anchor="n" if label_y > y else "s", fill=INK,
            font=(FONT, 9))

    def _draw_rainbow(self, box: tuple[float, float, float, float]) -> None:
        """Fill a circle with the colors of the rainbow."""
        extent = 360 / len(RAINBOW_HEX)
        for index, color in enumerate(RAINBOW_HEX):
            self._canvas.create_arc(
                *box, start=index * extent, extent=extent, fill=color,
                outline="")

    def _draw_ring(self, zone_type: ZoneType,
                   box: tuple[float, float, float, float]) -> None:
        """Draw the outline that tells the kind of the zone."""
        if zone_type is ZoneType.RESTRICTED:
            self._canvas.create_oval(
                *box, outline=RESTRICTED_RING, width=3, dash=(5, 3))
        elif zone_type is ZoneType.PRIORITY:
            self._canvas.create_oval(*box, outline=PRIORITY_RING, width=4)
        elif zone_type is ZoneType.BLOCKED:
            self._canvas.create_oval(*box, outline=INK, width=2)
            self._canvas.create_line(
                box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4,
                fill=INK, width=3)
            self._canvas.create_line(
                box[0] + 4, box[3] - 4, box[2] - 4, box[1] + 4,
                fill=INK, width=3)
        else:
            self._canvas.create_oval(*box, outline=INK, width=1)

    def _draw_legend(self, height: int) -> None:
        """Explain the rings, the links and the drones, under the map."""
        y = height + LEGEND_HEIGHT / 2
        x = 24.0
        samples = (
            (ZoneType.NORMAL, "normal"),
            (ZoneType.RESTRICTED, "restricted (2 turns)"),
            (ZoneType.PRIORITY, "priority"),
            (ZoneType.BLOCKED, "blocked"),
        )
        for zone_type, text in samples:
            box = (x - 9, y - 9, x + 9, y + 9)
            self._canvas.create_oval(*box, fill=DEFAULT_FILL, outline="")
            self._draw_ring(zone_type, box)
            self._canvas.create_text(
                x + 16, y, text=text, anchor="w", fill=INK,
                font=(FONT, 9))
            x += 40 + 7 * len(text)
        self._canvas.create_line(
            x - 8, y, x + 22, y, fill=LINK_COLOR, width=6)
        self._canvas.create_text(
            x + 30, y, text="thicker link = more drones at once",
            anchor="w", fill=INK, font=(FONT, 9))
        x += 30 + 7 * 34
        self._canvas.create_text(
            x, y, text="x2 = zone capacity", anchor="w", fill=INK,
            font=(FONT, 9))
