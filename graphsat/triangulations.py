"""Functions for sat-checking triangulations of surfaces."""

from graphsat.graph_rewrite import decompose
from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.operations import make_tree

# fmt: off
SURFACES: dict[str, MHGraph] = {
    "Icosahedron": mhgraph([
        [12, 2, 1], [12, 3, 2], [12, 1, 4], [1, 2, 5], [12, 11, 3], [12, 4, 11], [1, 9, 4],
        [1, 5, 9], [2, 10, 5], [2, 3, 10], [4, 9, 8], [4, 8, 11], [3, 11, 7], [3, 7, 10],
        [5, 10, 6], [5, 6, 9], [7, 11, 8], [6, 10, 7], [6, 8, 9], [6, 7, 8],
    ]),
    "Mobius in RP2": mhgraph([
        [1, 2, 3], [3, 2, 6], [4, 6, 1], [4, 1, 2], [5, 2, 6], [5, 6, 1], [1, 5, 3],
        [3, 6, 4], [4, 2, 5], [5, 3, 4],
    ]),
    "Klein bottle 242": mhgraph([
        [1, 2, 3], [3, 7, 2], [1, 5, 3], [1, 7, 5], [1, 4, 7], [1, 6, 2], [6, 4, 2],
        [1, 6, 8], [1, 4, 8], [2, 4, 8], [6, 4, 3], [3, 7, 4], [6, 8, 5], [6, 5, 3],
        [8, 2, 5], [2, 7, 5],
    ]),
    "Torus": mhgraph([
        [1, 2, 6], [2, 6, 7], [2, 3, 7], [3, 7, 1], [6, 7, 4], [7, 4, 5], [7, 1, 5],
        [1, 5, 6], [4, 1, 2], [4, 5, 2], [5, 2, 3], [5, 6, 3], [6, 3, 4], [4, 3, 1],
    ]),
}
# fmt: on
"""Triangulations of some closed surfaces. Each edge of size 3 is a triangle."""


def triangulation_satcheck(triangulation: MHGraph, *, hyperbolic_only: bool = False) -> bool:
    """Make a graph smaller with the reduction rules, and then sat-check what is left.

    Args:
        triangulation: a MHGraph.
        hyperbolic_only: see [`decompose`][graphsat.graph_rewrite.decompose].

    Returns:
        `True` if the graph is satisfiable, else return `False`.
    """
    return all(
        decompose(leaf.graph, hyperbolic_only=hyperbolic_only)
        for leaf in make_tree(triangulation).leaves
    )
