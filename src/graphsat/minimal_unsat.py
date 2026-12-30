"""Minimal, saturated and witness-saturated unsatisfiable MHGraphs.

A MHGraph is unsatisfiable if some Cnf supported on it is unsatisfiable. It is

- *minimally unsatisfiable* if, besides, deleting any one of its HEdges leaves a
  satisfiable MHGraph. A HEdge of multiplicity 3 counts as three HEdges.
- *saturated* if, besides, adding a Vertex to any one of its HEdges gives a satisfiable
  MHGraph. The Vertex is one that the HEdge doesn't have yet, and can be a new one.

A saturated MHGraph is always minimally unsatisfiable. A new Vertex is in no other HEdge,
so its Clause can always be made true. So adding it to a HEdge gives a satisfiable MHGraph
exactly if deleting the HEdge does.

A MHGraph is *witness-saturated* if some Cnf on it is saturated. That Cnf is the witness. A
saturated MHGraph is witness-saturated, since every unsatisfiable Cnf on it is saturated. A
witness-saturated MHGraph need not be saturated.

`is_minimally_unsat` and `is_saturated` are the MHGraph forms of the functions of the
same names in `normal_form.sat`, which check one Cnf.

An oversaturated MHGraph has no Cnf on it, and is none of the three. With one HEdge fewer,
it still has all the Clauses on some HEdge, which clash.
"""

from collections.abc import Iterator

from normal_form.cnf import Clause, Cnf, absolute_value, clause, cnf, lit, neg
from normal_form.sat import cnf_pysat_satcheck

from graphsat.mhgraph import HEdge, MHGraph, hedge, mhgraph, vertices
from graphsat.translation import (
    cnfs_from_mhgraph,
    is_oversaturated,
    mhgraph_disjoint_satcheck,
)

_BATCH_SIZE: int = 64
"""How many Cnfs `mhgraph_disjoint_satcheck` solves at once."""


def _is_satisfiable(mhg: MHGraph) -> bool:
    """Whether there is a Cnf on `mhg`, and every Cnf on it is satisfiable."""
    return bool(mhgraph_disjoint_satcheck(mhg, batch_size=_BATCH_SIZE))


def _without_one(mhg: MHGraph, deleted: HEdge) -> list[HEdge]:
    """The HEdges of `mhg`, each as often as it occurs, less one copy of `deleted`."""
    copies: list[HEdge] = list(mhg.elements())
    copies.remove(deleted)
    return copies


def deletions(mhg: MHGraph) -> Iterator[MHGraph]:
    """The MHGraphs that deleting one HEdge of `mhg` can give.

    Args:
        mhg: a MHGraph with at least two HEdges, counted with their multiplicities.

    Yields:
        One MHGraph for each distinct HEdge of `mhg`.
    """
    for deleted in mhg:
        yield mhgraph(_without_one(mhg, deleted))


def enlargements(mhg: MHGraph) -> Iterator[MHGraph]:
    """The MHGraphs that adding a Vertex of `mhg` to one of its HEdges can give.

    Args:
        mhg: a MHGraph.

    Yields:
        One MHGraph for each distinct HEdge of `mhg` and each Vertex of `mhg` that the
        HEdge doesn't have. Some of them can be the same as others.
    """
    for shorter in mhg:
        for added in sorted(vertices(mhg) - set(shorter)):
            yield mhgraph([*_without_one(mhg, shorter), hedge([*shorter, added])])


def is_minimally_unsat(mhg: MHGraph) -> bool:
    """Whether a MHGraph is minimally unsatisfiable.

    Args:
        mhg: a MHGraph.

    Returns:
        `True` if `mhg` is unsatisfiable, and deleting any one of its HEdges leaves a
        satisfiable MHGraph.
    """
    if is_oversaturated(mhg) is not None:
        return False
    # An unsatisfiable MHGraph has at least two HEdges, so no deletion is empty.
    return not _is_satisfiable(mhg) and all(map(_is_satisfiable, deletions(mhg)))


def is_saturated(mhg: MHGraph) -> bool:
    """Whether a MHGraph is saturated: unsatisfiable, with no HEdge that can grow.

    Args:
        mhg: a MHGraph.

    Returns:
        `True` if `mhg` is unsatisfiable, and adding a Vertex to any one of its HEdges
        gives a satisfiable MHGraph.
    """
    return is_minimally_unsat(mhg) and all(map(_is_satisfiable, enlargements(mhg)))


def _longer_clauses(shorter: Clause, variables: frozenset[int]) -> Iterator[Clause]:
    """The Clauses that adding a literal of a Variable that `shorter` lacks can give."""
    present: set[object] = {absolute_value(literal) for literal in shorter}
    for added in sorted(variables - present):
        yield clause([*shorter, lit(added)])
        yield clause([*shorter, neg(lit(added))])


def _is_saturated_cnf(cnf_instance: Cnf, variables: frozenset[int]) -> bool:
    """Whether an unsatisfiable Cnf is saturated.

    Args:
        cnf_instance: an unsatisfiable Cnf.
        variables: the Variables of `cnf_instance`.
    """
    for shorter in cnf_instance:
        others: frozenset[Clause] = cnf_instance - {shorter}
        # Adding a new Variable to a Clause is the same as deleting the Clause.
        if not cnf_pysat_satcheck(cnf(others)):
            return False
        for longer in _longer_clauses(shorter, variables):
            if not cnf_pysat_satcheck(cnf(others | {longer})):
                return False
    return True


def is_witness_saturated(mhg: MHGraph) -> bool:
    """Whether some Cnf on a MHGraph is saturated.

    This tries the Cnfs on `mhg` one at a time, so it can take very long for a MHGraph with
    many large HEdges.

    Args:
        mhg: a MHGraph.

    Returns:
        `True` if there is a saturated Cnf on `mhg`.
    """
    variables: frozenset[int] = frozenset(vertices(mhg))
    return any(
        _is_saturated_cnf(found, variables)
        for found in cnfs_from_mhgraph(mhg, randomize=False)
        if not cnf_pysat_satcheck(found)
    )
