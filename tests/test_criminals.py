from collections.abc import Iterator
from itertools import chain, combinations
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from loguru import logger

from graphsat.criminals import (
    KNOWN_CRIMINALS,
    Status,
    UnsatSubgraph,
    criminal_status,
    find_criminals,
    has_unsat_subgraph,
    reduce_criminal,
    reduce_criminals,
)
from graphsat.dat_files import read_dat
from graphsat.mhgraph import MHGraph, mhgraph, vertices
from graphsat.morphism import (
    graph_image,
    is_immediate_subgraph,
    isomorphism_search,
    unique_upto_isom,
)
from graphsat.translation import is_oversaturated
from tests.conftest import is_satisfiable, small_mhgraphs

RESULTS: Path = Path(__file__).resolve().parents[1] / "data" / "5_3_8_Mixed_Uni"
TRIANGLE: MHGraph = mhgraph([[1, 2], [1, 3], [2, 3]])
FOURFOLD_EDGE: MHGraph = mhgraph([[1, 2]] * 4)
TWO_LOOPS: MHGraph = mhgraph([[2], [2], [2, 3]])
BUTTERFLY: MHGraph = mhgraph([[1, 2], [1, 3], [2, 3], [1, 4], [1, 5], [4, 5]])


def test_known_criminals_are_unsatisfiable() -> None:
    assert not any(map(is_satisfiable, KNOWN_CRIMINALS))


@given(small_mhgraphs)
def test_criminal_status(g: MHGraph) -> None:
    status: Status = criminal_status(g)
    assert (status == "no-cnf") == bool(is_oversaturated(g))
    assert (status == "sat") == is_satisfiable(g)
    if status != "no-cnf":
        assert (status == "unsat-subgraph") == bool(has_unsat_subgraph(g, KNOWN_CRIMINALS))


@given(small_mhgraphs)
def test_has_unsat_subgraph_shows_where_the_criminal_is(g: MHGraph) -> None:
    found: UnsatSubgraph | None = has_unsat_subgraph(g, KNOWN_CRIMINALS)
    if found is None:
        assert not any(
            isomorphism_search(criminal, mhgraph(hedges))[0]
            for criminal in KNOWN_CRIMINALS
            for hedges in combinations(g.elements(), criminal.total())
        )
    else:
        assert found.criminal in KNOWN_CRIMINALS
        assert is_immediate_subgraph(graph_image(found.morphism, found.criminal), g)


def test_has_unsat_subgraph_returns_the_first_match() -> None:
    suspect: MHGraph = mhgraph([[5], [5], [5, 6], [6]])
    found: UnsatSubgraph | None = has_unsat_subgraph(suspect, KNOWN_CRIMINALS)
    assert found is not None
    assert found.criminal == KNOWN_CRIMINALS[0]
    assert found.morphism == {1: 5}
    assert has_unsat_subgraph(TRIANGLE, KNOWN_CRIMINALS) is None


def test_find_criminals_in_separate_processes() -> None:
    # 60 suspects make two batches of work.
    suspects: list[MHGraph] = [TRIANGLE] * 58 + [FOURFOLD_EDGE, TWO_LOOPS]
    assert list(find_criminals(suspects)) == [FOURFOLD_EDGE]


@pytest.mark.usefixtures("threads")
def test_find_criminals_logs_each_status() -> None:
    messages: list[str] = []
    sink: int = logger.add(
        messages.append, level="TRACE", format="{message}", filter="graphsat.criminals"
    )
    assert list(find_criminals([TWO_LOOPS, FOURFOLD_EDGE])) == [FOURFOLD_EDGE]
    logger.remove(sink)
    assert messages == ["#1: unsat-subgraph\n", "#2: criminal\n"]


@given(small_mhgraphs)
def test_reductions_are_unsatisfiable(g: MHGraph) -> None:
    reductions: list[MHGraph] = reduce_criminal(g)
    assert not any(map(is_satisfiable, reductions))
    assert not any(map(is_oversaturated, reductions))
    if is_satisfiable(g):
        assert not reductions


def test_reduce_criminal() -> None:
    # The complete graph is already as small as the rules can make it.
    assert reduce_criminal(KNOWN_CRIMINALS[2]) == [KNOWN_CRIMINALS[2]]
    # Smoothing the triangles of the butterfly leaves two loops at one vertex.
    assert [len(vertices(g)) for g in reduce_criminal(BUTTERFLY)] == [1]


@pytest.mark.parametrize("edge", [[1], [1, 2], [1, 2, 3]])
def test_graphs_with_no_cnf_are_left_out(edge: list[int]) -> None:
    g: MHGraph = mhgraph([edge] * (2 ** len(edge) + 1))
    assert criminal_status(g) == "no-cnf"
    assert not any(map(is_oversaturated, reduce_criminal(g)))


def test_reduction_to_a_graph_with_no_cnf_gives_nothing() -> None:
    # Smoothing turns this graph into one edge that occurs five times.
    g: MHGraph = mhgraph([[1, 3], [2, 3]] + [[1, 2]] * 4)
    assert reduce_criminal(g) == []


def test_reduce_criminals_leaves_out_copies() -> None:
    copies: list[MHGraph] = [FOURFOLD_EDGE, mhgraph([[3, 4]] * 4)]
    assert [list(g.values()) for g in reduce_criminals(copies)] == [[2]]


@pytest.mark.usefixtures("threads")
@settings(max_examples=max(10, settings().max_examples // 10))
@given(st.lists(small_mhgraphs, max_size=6))
def test_reduce_criminals_matches_one_at_a_time(graphs: list[MHGraph]) -> None:
    leaves: Iterator[MHGraph] = chain.from_iterable(map(reduce_criminal, graphs))
    assert list(reduce_criminals(graphs)) == list(unique_upto_isom(leaves))


def test_results_in_the_repository() -> None:
    criminals: list[MHGraph] = read_dat(RESULTS / "criminals.dat")
    assert set(find_criminals(read_dat(RESULTS / "suspects.dat"))) == set(criminals)
    reduced: list[MHGraph] = read_dat(RESULTS / "criminals_reduced.dat")
    expected: list[MHGraph] = list(reduce_criminals(criminals))
    assert len(reduced) == len(expected) == 76
    assert all(
        any(isomorphism_search(g, h, return_all=False)[0] for h in reduced) for g in expected
    )
