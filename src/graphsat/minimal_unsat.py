"""Minimal and saturated unsatisfiable MHGraphs.

A MHGraph is unsatisfiable if some Cnf supported on it is unsatisfiable. It is

- *minimally unsatisfiable* if, besides, deleting any one of its HEdges leaves a
  satisfiable MHGraph. A HEdge of multiplicity 3 counts as three HEdges.
- *saturated* if, besides, adding a Vertex to any one of its HEdges gives a satisfiable
  MHGraph. The Vertex is one that the HEdge doesn't have yet, and can be a new one.

A saturated MHGraph is always minimally unsatisfiable. A new Vertex is in no other HEdge,
so its Clause can always be made true. So adding it to a HEdge gives a satisfiable MHGraph
exactly if deleting the HEdge does.

These are the MHGraph forms of `normal_form.sat.is_minimally_unsat` and
`normal_form.sat.is_saturated`, which check one Cnf.

An oversaturated MHGraph has no Cnf on it, and is neither minimal nor saturated: with one
HEdge fewer, it still has all the Clauses on some HEdge, which clash.
"""

from collections.abc import Iterator

from graphsat.mhgraph import HEdge, MHGraph, hedge, mhgraph, vertices
from graphsat.translation import is_oversaturated, mhgraph_disjoint_satcheck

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
