"""Tests of minimal and saturated unsatisfiable MHGraphs, against brute force."""

import pytest
from hypothesis import example, given, settings

from graphsat.mhgraph import HEdge, MHGraph, hedge, mhgraph, vertices
from graphsat.minimal_unsat import (
    deletions,
    enlargements,
    is_minimally_unsat,
    is_saturated,
)
from tests.conftest import is_satisfiable, small_mhgraphs


def proper_subgraphs(mhg: MHGraph) -> list[MHGraph]:
    """MHGraphs with one HEdge fewer."""
    copies: list[HEdge] = list(mhg.elements())
    return [mhgraph(copies[:i] + copies[i + 1 :]) for i in range(len(copies))]


def lengthened(mhg: MHGraph) -> list[MHGraph]:
    """MHGraphs with one HEdge grown by a Vertex, a new one included."""
    new: int = 1 + max(vertices(mhg))
    result: list[MHGraph] = []
    copies: list[HEdge] = list(mhg.elements())
    for i, old in enumerate(mhg.elements()):
        for added in (vertices(mhg) | {new}) - set(old):
            result.append(mhgraph([*copies[:i], *copies[i + 1 :], hedge([*old, added])]))
    return result


@settings(deadline=None)
@given(small_mhgraphs)
@example(mhgraph([[1]]))
@example(mhgraph([[1], [1]]))
@example(mhgraph([[1], [1], [2]]))
@example(mhgraph([[1], [1], [1]]))
@example(mhgraph([[1, 2], [1, 2], [1, 2], [1, 2]]))
def test_agrees_with_the_definitions(mhg: MHGraph) -> None:
    # An oversaturated MHGraph has no Cnf. It holds all the Clauses on a HEdge, and so
    # is not minimal.
    oversaturated: bool = any(m > 2 ** len(e) for e, m in mhg.items())
    unsat: bool = not oversaturated and not is_satisfiable(mhg)
    minimal: bool = unsat and all(map(is_satisfiable, proper_subgraphs(mhg)))
    assert is_minimally_unsat(mhg) == minimal
    saturated: bool = unsat and all(map(is_satisfiable, lengthened(mhg)))
    assert is_saturated(mhg) == saturated


@pytest.mark.parametrize(
    ("edges", "minimal", "saturated"),
    [
        ([[1], [1]], True, True),
        ([[1], [1], [1]], False, False),
        # Minimal, but the HEdge (1) can grow to (1, 2), which leaves it unsatisfiable.
        ([[1], [1, 2], [2]], True, False),
        ([[1], [1, 2], [1, 2]], True, True),
    ],
)
def test_examples(edges: list[list[int]], minimal: bool, saturated: bool) -> None:
    assert is_minimally_unsat(mhgraph(edges)) == minimal
    assert is_saturated(mhgraph(edges)) == saturated


def test_deletions_and_enlargements() -> None:
    mhg: MHGraph = mhgraph([[1], [1], [1, 2]])
    assert set(deletions(mhg)) == {mhgraph([[1], [1, 2]]), mhgraph([[1], [1]])}
    assert set(enlargements(mhg)) == {mhgraph([[1], [1, 2], [1, 2]])}
