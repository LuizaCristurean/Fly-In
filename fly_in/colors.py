"""Colors of the zones, as they are drawn in the graphical window."""

from typing import Optional

DEFAULT_FILL = "#9aa5b1"

COLOR_HEX = {
    "red": "#e03131", "green": "#2f9e44", "blue": "#1c7ed6",
    "yellow": "#fcc419", "orange": "#f08c00", "purple": "#9c36b5",
    "cyan": "#15aabf", "magenta": "#d6336c", "black": "#343a40",
    "brown": "#8d5524", "crimson": "#c2255c", "darkred": "#8b1a1a",
    "gold": "#e8b923", "lime": "#82c91e", "maroon": "#800000",
    "violet": "#9775fa", "gray": "#868e96", "grey": "#868e96",
    "white": "#f8f9fa", "pink": "#f783ac", "teal": "#0ca678",
    "navy": "#1b3a6b", "olive": "#808000", "silver": "#ced4da",
    "indigo": "#4c6ef5", "turquoise": "#22b8cf", "coral": "#ff6b6b",
    "salmon": "#fa8072", "tan": "#d2b48c", "beige": "#e8dcc4",
}

RAINBOW_HEX = (
    "#e03131", "#f08c00", "#fcc419", "#2f9e44", "#15aabf", "#1c7ed6",
    "#9c36b5",
)


def hex_for(name: Optional[str]) -> Optional[str]:
    """Return the '#rrggbb' value of a color name, or None if unknown."""
    if name is None:
        return None
    return COLOR_HEX.get(name)


def contrast_text(fill: str) -> str:
    """Return black or white, whichever is easier to read on the fill.

    Args:
        fill: A color written as '#rrggbb'.
    """
    red = int(fill[1:3], 16)
    green = int(fill[3:5], 16)
    blue = int(fill[5:7], 16)
    brightness = 0.299 * red + 0.587 * green + 0.114 * blue
    return "#1b1f24" if brightness > 150 else "#ffffff"
