import io
import re
from pathlib import Path

import pytest
from colorama import Fore, Style
from hypothesis import given

from graphsat.mhgraph import MHGraph, mhgraph
from research import config
from research import dat_management as datm
from research import readable_criminals as readable
from tests.conftest import small_mhgraphs

SEARCH: config.ArgsType = (5, 3, 8, "Mixed", "Uni")
EDGES_OF_SHAPE: dict[str, int] = {"Pent": 10, "Tet": 4, "3-Tri": 3, "Tri": 3}
COLOUR: re.Pattern[str] = re.compile(r"\x1b\[\d+m")
TETRAHEDRON: list[list[int]] = [[1, 2, 3], [1, 2, 4], [1, 3, 4], [2, 3, 4]]


def in_words(*mhgraphs: MHGraph) -> str:
    """What `write_in_readable_form` writes, without the colours."""
    output: io.StringIO = io.StringIO()
    readable.write_in_readable_form(mhgraphs, output)
    return COLOUR.sub("", output.getvalue())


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
def test_write_in_readable_form(edges: list[list[int]], expected: str) -> None:
    assert in_words(mhgraph(edges)) == f"{expected}\n"


@given(small_mhgraphs)
def test_shapes_and_rest_have_all_the_edges(g: MHGraph) -> None:
    term: readable.Term = readable.rw_pattern(g)
    names: list[str] = [COLOUR.sub("", name).split("(")[0] for name in term.rep]
    rest: int = 0 if term.mhg is None else sum(term.mhg.values())
    assert sum(EDGES_OF_SHAPE[name] for name in names) + rest == sum(g.values())


def test_names_are_coloured() -> None:
    term: readable.Term = readable.rw_pattern(mhgraph([[1, 2], [1, 3], [2, 3]]))
    assert term.rep == (f"{Style.BRIGHT}{Fore.RED}Tri(1, 2, 3){Style.RESET_ALL}",)


def test_write_criminals_reduced_to_human_readable(data_dir: Path) -> None:
    config.logfolder(SEARCH).mkdir()
    g: MHGraph = mhgraph([[1, 2], [2, 3, 4]])
    datm.write_dat(config.files("criminals_reduced", SEARCH), iter([g, g]))
    readable.write_criminals_reduced_to_human_readable(*SEARCH)
    human: str = config.files("criminals_reduced_human", SEARCH).read_text()
    assert human == "(1,2),(2,3,4)\n" * 2
