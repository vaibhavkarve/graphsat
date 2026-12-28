import itertools as it
import shutil
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from graphsat.dat_files import read_dat
from graphsat.mhgraph import MHGraph, degree, mhgraph, vertices
from graphsat.morphism import isomorphism_search
from graphsat.suspects import (
    EdgeSizes,
    Repeats,
    Search,
    genbg_command,
    generate_suspects,
    mhgraph_from_graph6,
)
from graphsat.translation import is_oversaturated

DATA: Path = Path(__file__).resolve().parents[1] / "data"
SIZES: dict[EdgeSizes, tuple[int, ...]] = {"Mixed": (2, 3), "Pure": (3,)}


def is_connected(g: MHGraph) -> bool:
    """Whether every vertex of g can be reached from the others."""
    reached: set[int] = set(next(iter(g)))
    for _ in g:
        reached.update(*(edge for edge in g if not reached.isdisjoint(edge)))
    return reached == vertices(g)


@pytest.mark.parametrize("repeats", ["Uni", "Multi"])
@pytest.mark.parametrize("sizes", ["Mixed", "Pure"])
@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_suspects_are_the_ones_from_brute_force(
    n: int, sizes: EdgeSizes, repeats: Repeats
) -> None:
    edges: list[tuple[int, ...]] = [
        edge for size in SIZES[sizes] for edge in it.combinations(range(1, n + 1), size)
    ]
    choose: Callable[[list[tuple[int, ...]], int], Iterator[tuple[tuple[int, ...], ...]]]
    choose = it.combinations if repeats == "Uni" else it.combinations_with_replacement
    expected: list[MHGraph] = [
        g
        for number in range(1, 5)
        for g in map(mhgraph, choose(edges, number))
        if len(vertices(g)) == n
        and all(degree(v, g) >= 2 for v in vertices(g))
        and is_connected(g)
    ]
    found: list[MHGraph] = list(generate_suspects(Search(n, 1, 5, sizes, repeats)))
    for g in expected:
        assert sum(isomorphism_search(g, h, return_all=False)[0] for h in found) == 1
    assert all(
        any(isomorphism_search(g, h, return_all=False)[0] for g in expected) for h in found
    )


@pytest.mark.parametrize("max_edges", [8, 10])
def test_results_in_the_repository(max_edges: int) -> None:
    search: Search = Search(5, 3, max_edges, "Mixed", "Uni")
    assert list(generate_suspects(search)) == read_dat(DATA / search.name / "suspects.dat")


def test_mhgraph_from_graph6() -> None:
    # The path a-b-c: nodes a and c are vertices, and b is the edge that joins them.
    assert mhgraph_from_graph6("BW", 2) == mhgraph([[1, 2]])


def test_genbg_command_on_debian(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(shutil, "which", {"nauty-genbg": "/usr/bin/nauty-genbg"}.get)
    assert genbg_command() == "/usr/bin/nauty-genbg"


def test_missing_nauty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", "")
    with pytest.raises(FileNotFoundError, match="apt-get install nauty"):
        genbg_command()


def test_suspects_have_cnfs() -> None:
    # Three vertices and five or more edges leave room for an edge to occur five times.
    search: Search = Search(2, 5, 7, "Mixed", "Multi")
    assert not any(map(is_oversaturated, generate_suspects(search)))
