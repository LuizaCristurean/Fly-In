"""Tests for the colors of the zones."""

from fly_in.colors import COLOR_HEX, contrast_text, hex_for


def test_known_color_gives_a_hex_value() -> None:
    """A color of the subject is turned into '#rrggbb'."""
    assert hex_for("red") == COLOR_HEX["red"]
    assert hex_for("red") is not None


def test_unknown_or_missing_color_gives_none() -> None:
    """The caller then uses its default color."""
    assert hex_for("nonsense") is None
    assert hex_for(None) is None


def test_all_colors_are_well_formed() -> None:
    """Every value has the shape '#' plus six hexadecimal digits."""
    for value in COLOR_HEX.values():
        assert len(value) == 7 and value[0] == "#"
        int(value[1:], 16)


def test_text_is_dark_on_light_and_light_on_dark() -> None:
    """The text color is chosen to be readable on the fill."""
    assert contrast_text("#fcc419") == "#1b1f24"
    assert contrast_text("#343a40") == "#ffffff"
