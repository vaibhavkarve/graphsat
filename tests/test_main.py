import importlib.metadata
from pathlib import Path

import pytest

from graphsat.__main__ import main
from graphsat.dat_files import read_dat, write_dat
from graphsat.mhgraph import MHGraph, mhgraph

SEARCH: list[str] = ["2", "1", "5", "Mixed", "Multi"]
NAME: str = "2_1_5_Mixed_Multi"
FOURFOLD_EDGE: MHGraph = mhgraph([[1, 2]] * 4)

pytestmark: pytest.MarkDecorator = pytest.mark.usefixtures("threads")


def run(data: Path, *arguments: str) -> None:
    """Run a command with `data` as its folder."""
    main(["--data", str(data), *arguments])


def test_whole_search(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(tmp_path, "all", *SEARCH)
    folder: Path = tmp_path / NAME
    # The suspects are the edges that occur two, three or four times.
    assert [g.total() for g in read_dat(folder / "suspects.dat")] == [2, 3, 4]
    assert (folder / "criminals_log.dat").read_text() == "#1: sat\n#2: sat\n#3: criminal\n"
    assert read_dat(folder / "criminals.dat") == [FOURFOLD_EDGE]
    assert [list(g.values()) for g in read_dat(folder / "criminals_reduced.dat")] == [[2]]
    assert (folder / "criminals_reduced_human.dat").read_text() == "(2)²\n"
    assert f"{folder / 'suspects.dat'}: 3 graphs\n" in capsys.readouterr().out


def test_combine_criminals(tmp_path: Path) -> None:
    triangle: MHGraph = mhgraph([[1, 2], [1, 3], [2, 3]])
    # The first graph is isomorphic to a known criminal.
    for name, found in (("a", mhgraph([[7], [7]])), ("b", triangle)):
        (tmp_path / name).mkdir()
        write_dat(tmp_path / name / "criminals_reduced.dat", [found])
    run(tmp_path, "combine-criminals")
    combined: list[str] = (tmp_path / "criminals_combined.dat").read_text().splitlines()
    assert len(combined) == 4
    assert combined[-1] == str(triangle)
    human: list[str] = (tmp_path / "criminals_combined_human.dat").read_text().splitlines()
    assert "Tri(1, 2, 3)" in human[-1]


def test_empty_input_overwrites_nothing(tmp_path: Path) -> None:
    folder: Path = tmp_path / NAME
    folder.mkdir()
    outputs: list[Path] = [
        tmp_path / "criminals_combined.dat",
        tmp_path / "criminals_combined_human.dat",
        folder / "criminals_reduced_human.dat",
    ]
    for output in outputs:
        output.write_text("old")
    (folder / "criminals_reduced.dat").touch()
    with pytest.raises(ValueError, match="is empty"):
        run(tmp_path, "combine-criminals")
    with pytest.raises(ValueError, match="is empty"):
        run(tmp_path, "readable-criminals", *SEARCH)
    assert [output.read_text() for output in outputs] == ["old"] * 3


def test_triangulations(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    satisfiable: MHGraph = mhgraph([[1, 2, 3], [2, 3, 4]])
    write_dat(tmp_path / "triangulations.dat", [satisfiable, FOURFOLD_EDGE])
    run(tmp_path, "triangulations")
    assert capsys.readouterr().out.splitlines() == [
        f"satisfiable   {satisfiable}",
        f"unsatisfiable {FOURFOLD_EDGE}",
    ]


@pytest.mark.parametrize("arguments", [[], ["all"], ["all", "5", "3", "8", "mixed", "Uni"]])
def test_wrong_arguments(arguments: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(arguments)
    assert "usage: graphsat" in capsys.readouterr().err


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["--version"])
    assert stopped.value.code == 0
    assert capsys.readouterr().out == f"graphsat {importlib.metadata.version('graphsat')}\n"
