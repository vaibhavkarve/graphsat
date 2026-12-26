import re
from pathlib import Path

import pytest
from hypothesis import given

from graphsat.dat_files import read_dat
from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.shapes import SHAPES, Term, find_shapes, readable
from tests.conftest import small_mhgraphs

RESULTS: Path = Path(__file__).resolve().parents[1] / "data" / "5_3_8_Mixed_Uni"
COLOUR: re.Pattern[str] = re.compile(r"\x1b\[\d+m")
TETRAHEDRON: list[list[int]] = [[1, 2, 3], [1, 2, 4], [1, 3, 4], [2, 3, 4]]


@pytest.mark.parametrize(
    ("edges", "expected"),
    [
        ([[1, 2], [1, 3], [2, 3]], "Tri(1, 2, 3)"),
        (TETRAHEDRON, "Tet(1, 2, 3, 4)"),
        (TETRAHEDRON[:3], "3-Tri(1, 2, 3, 4)"),
        ([[3, 1], [1, 2, 3], [2]], "(2),(1,3),(1,2,3)"),
        ([[1, 2], [1, 2], [3]], "(3)¹,(1, 2)²"),
        ([[1, 2], [1, 3], [2, 3], [3, 4]], "Tri(1, 2, 3) + (3,4)"),
    ],
)
def test_readable(edges: list[list[int]], expected: str) -> None:
    assert readable(mhgraph(edges)) == expected
    assert COLOUR.sub("", readable(mhgraph(edges), colour=True)) == expected


def test_readable_in_colour() -> None:
    triangle: MHGraph = mhgraph([[1, 2], [1, 3], [2, 3]])
    assert readable(triangle, colour=True) == "\x1b[1m\x1b[31mTri(1, 2, 3)\x1b[0m"


def test_colour_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        readable(mhgraph([[1]]), True)  # ty: ignore[too-many-positional-arguments]


@given(small_mhgraphs)
def test_shapes_and_rest_have_all_the_edges(g: MHGraph) -> None:
    edges: dict[str, int] = {shape.name: shape.mhg.total() for shape in SHAPES}
    term: Term = find_shapes(g)
    rest: int = 0 if term.rest is None else term.rest.total()
    assert sum(edges[name.split("(")[0]] for name in term.shapes) + rest == g.total()


def test_results_in_the_repository() -> None:
    reduced: list[MHGraph] = read_dat(RESULTS / "criminals_reduced.dat")
    expected: list[str] = (RESULTS / "criminals_reduced_human.dat").read_text().splitlines()
    assert [readable(g, colour=True) for g in reduced] == expected
