from collections.abc import Iterator
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from graphsat.dat_files import mhgraph_from_line, read_dat, read_nonempty_dat, write_dat
from graphsat.mhgraph import MHGraph, mhgraph

G: MHGraph = mhgraph([[1, 2], [2, 3]])
DATA: Path = Path(__file__).resolve().parents[1] / "data"


@given(st.lists(st.from_type(MHGraph), max_size=5))
def test_write_then_read(tmp_path_factory: pytest.TempPathFactory, gs: list[MHGraph]) -> None:
    path: Path = tmp_path_factory.mktemp("dat") / "test.dat"
    write_dat(path, gs)
    assert read_dat(path) == gs


@pytest.mark.parametrize(
    "line", ["(1, 2), (2, 3)", "((1, 2), (2, 3))", "[(1, 2), (2, 3)]", "[1, 2], [2, 3]"]
)
def test_brackets_around_the_edges_are_optional(line: str) -> None:
    assert mhgraph_from_line(line) == G


def test_a_single_edge() -> None:
    expected: MHGraph = mhgraph([[1, 2]])
    assert mhgraph_from_line("(1, 2)") == mhgraph_from_line("[(1, 2)]") == expected


def test_empty_lines_are_refused() -> None:
    with pytest.raises(ValueError, match="empty line"):
        mhgraph_from_line("\n")


def test_an_error_leaves_the_old_file(tmp_path: Path) -> None:
    def broken() -> Iterator[MHGraph]:
        yield G
        raise RuntimeError

    path: Path = tmp_path / "test.dat"
    write_dat(path, [G])
    with pytest.raises(RuntimeError):
        write_dat(path, broken())
    assert read_nonempty_dat(path) == [G]


def test_read_nonempty_dat_refuses_an_empty_file(tmp_path: Path) -> None:
    path: Path = tmp_path / "test.dat"
    path.touch()
    with pytest.raises(ValueError, match="is empty"):
        read_nonempty_dat(path)


def test_every_result_can_be_read() -> None:
    paths: list[Path] = [
        DATA / "triangulations.dat",
        *DATA.glob("*/suspects.dat"),
        *DATA.glob("*/criminals.dat"),
    ]
    assert len(paths) == 5
    assert all(map(read_nonempty_dat, paths))
