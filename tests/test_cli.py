"""Tests for the command line."""

from pathlib import Path

import pytest

from fly_in.cli import FlyInCli

MAP = """\
nb_drones: 2
start_hub: a 0 0
hub: m 1 0
end_hub: b 2 0
connection: a-m
connection: m-b
"""


def test_run_prints_one_line_per_turn(tmp_path: Path,
                                      capsys: pytest.CaptureFixture[str]
                                      ) -> None:
    """A valid map gives the simulation on the standard output."""
    path = tmp_path / "map.txt"
    path.write_text(MAP)
    assert FlyInCli().run([str(path)]) == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines() == ["D1-m", "D1-b D2-m", "D2-b"]
    assert "3 turns" in captured.err


def test_missing_file_gives_an_error_not_a_crash(
        capsys: pytest.CaptureFixture[str]) -> None:
    """The error goes to stderr and the exit code is 1."""
    assert FlyInCli().run(["no_such_map.txt"]) == 1
    assert "error: cannot read" in capsys.readouterr().err


def test_unsolvable_map_is_reported(tmp_path: Path,
                                    capsys: pytest.CaptureFixture[str]
                                    ) -> None:
    """A map without a path to the end is reported clearly."""
    path = tmp_path / "map.txt"
    path.write_text("nb_drones: 1\nstart_hub: a 0 0\nhub: c 1 0\n"
                    "end_hub: b 2 0\nconnection: a-c\n")
    assert FlyInCli().run([str(path)]) == 1
    captured = capsys.readouterr()
    assert "no path" in captured.err
    assert captured.out == ""


def test_missing_argument_is_a_usage_error() -> None:
    """Without a map file argparse stops the program with code 2."""
    with pytest.raises(SystemExit) as info:
        FlyInCli().run([])
    assert info.value.code == 2


def test_terminal_option_draws_the_turns(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """With --terminal the output shows the turns (no color in a test)."""
    path = tmp_path / "map.txt"
    path.write_text(MAP)
    assert FlyInCli().run(["--terminal", str(path)]) == 0
    out = capsys.readouterr().out
    assert "Turn 1 of 3" in out
    assert "\033" not in out


def test_visual_without_tkinter_falls_back_to_the_terminal_view(
        tmp_path: Path, capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch) -> None:
    """If Tk is missing the program warns and still shows the turns."""
    monkeypatch.setattr(FlyInCli, "_tk_available", staticmethod(lambda: False))
    path = tmp_path / "map.txt"
    path.write_text(MAP)
    assert FlyInCli().run(["--visual", str(path)]) == 0
    captured = capsys.readouterr()
    assert "warning: tkinter is not installed" in captured.err
    assert "Turn 1 of" in captured.out
