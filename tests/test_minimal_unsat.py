"""Tests of minimal and saturated unsatisfiable MHGraphs, against brute force."""

import itertools as it

import pytest
from hypothesis import example, given, settings

from graphsat.mhgraph import HEdge, MHGraph, hedge, mhgraph, vertices
from graphsat.minimal_unsat import (
    deletions,
    enlargements,
    is_minimally_unsat,
    is_saturated,
    is_witness_saturated,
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


def witnessed(mhg: MHGraph) -> bool:
    """Try every choice of Clauses on `mhg`, and every way of lengthening one of them.

    A Clause is a set of pairs of a Vertex and the value that makes the pair false.
    """
    names: list[int] = sorted(vertices(mhg))
    assignments: list[dict[int, bool]] = [
        dict(zip(names, values, strict=True))
        for values in it.product([False, True], repeat=len(names))
    ]

    def unsat(chosen: list[dict[int, bool]]) -> bool:
        return all(any(c.items() <= a.items() for c in chosen) for a in assignments)

    choices: list[list[tuple[dict[int, bool], ...]]] = [
        list(
            it.combinations(
                [
                    dict(zip(sorted(e), values, strict=True))
                    for values in it.product([False, True], repeat=len(e))
                ],
                multiplicity,
            )
        )
        for e, multiplicity in mhg.items()
    ]
    for parts in it.product(*choices):
        chosen: list[dict[int, bool]] = [c for part in parts for c in part]
        if unsat(chosen) and not any(
            unsat([*chosen[:i], {**old, added: value}, *chosen[i + 1 :]])
            for i, old in enumerate(chosen)
            for added in set(names) - set(old)
            for value in [False, True]
        ):
            # A new Vertex: the lengthened Clause can always be made true.
            if not any(unsat(chosen[:i] + chosen[i + 1 :]) for i in range(len(chosen))):
                return True
    return False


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
    assert is_witness_saturated(mhg) == witnessed(mhg)
    assert is_witness_saturated(mhg) or not saturated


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


def test_witness_saturated_without_being_saturated() -> None:
    # The smallest such MHGraph has 4 Vertices.
    mhg: MHGraph = mhgraph(
        [[1, 2], [3, 4], [3, 4], [1, 3, 4], [1, 3, 4], [1, 2, 3, 4], [1, 2, 3, 4]]
    )
    assert is_witness_saturated(mhg)
    assert not is_saturated(mhg)


def test_a_graph_with_too_many_cnfs_to_try() -> None:
    # The HEdges 1, 12, ..., 1...12 and 1...12 again. There are more than 10**22 Cnfs on
    # them.
    steps: list[list[int]] = [list(range(1, v + 1)) for v in range(1, 13)]
    mhg: MHGraph = mhgraph([*steps, steps[-1]])
    assert is_minimally_unsat(mhg)
    assert is_saturated(mhg)
    assert is_witness_saturated(mhg)
    # One more HEdge, and it is no longer minimal.
    bigger: MHGraph = mhgraph([*steps, steps[-1], steps[0]])
    assert not is_minimally_unsat(bigger)
    assert not is_witness_saturated(bigger)
