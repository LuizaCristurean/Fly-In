"""Runs the whole program on the maps of the project."""

from pathlib import Path

import pytest

from fly_in.cli import FlyInCli

MAPS = Path(__file__).resolve().parent.parent / "maps"

# Number of turns of the best known solution of every map.
OPTIMAL_TURNS = {
    "easy/01_linear_path.txt": 4,
    "easy/02_simple_fork.txt": 4,
    "easy/03_basic_capacity.txt": 4,
    "medium/01_dead_end_trap.txt": 8,
    "medium/02_circular_loop.txt": 10,
    "medium/03_priority_puzzle.txt": 6,
    "hard/01_maze_nightmare.txt": 13,
    "hard/02_capacity_hell.txt": 16,
    "hard/03_ultimate_challenge.txt": 26,
    "challenger/01_the_impossible_dream.txt": 43,
    "custom/restricted_shortcut.txt": 4,
    "custom/one_lane_bridge.txt": 5,
    "custom/priority_detour.txt": 2,
}


@pytest.mark.parametrize("name", sorted(OPTIMAL_TURNS))
def test_map_is_solved_in_the_optimal_number_of_turns(
        name: str, capsys: pytest.CaptureFixture[str]) -> None:
    """The output has exactly the expected number of turns."""
    assert FlyInCli().run([str(MAPS / name)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == OPTIMAL_TURNS[name]


@pytest.mark.parametrize(
    "path", sorted((MAPS / "invalid").glob("*.txt")), ids=lambda p: p.name)
def test_invalid_map_gives_an_error_and_no_output(
        path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A bad map exits with code 1, an error on stderr, nothing on stdout."""
    assert FlyInCli().run([str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: ")
