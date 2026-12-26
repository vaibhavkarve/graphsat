"""Functions for naming the shapes in a MHGraph, to make long lists of edges easier to read.

For example, the edges 12, 13, 23, 34 become `Tri(1, 2, 3) + (3,4)`.
"""

from collections import Counter
from collections.abc import Iterator
from typing import NamedTuple, cast

from graphsat.graph import Vertex
from graphsat.mhgraph import HEdge, MHGraph, mhgraph, vertices
from graphsat.morphism import Morphism, graph_image, subgraph_search


class Shape(NamedTuple):
    """A MHGraph with a name, and the ANSI code of the colour that shows the name."""

    name: str
    colour: str
    mhg: MHGraph


class Term(NamedTuple):
    """The shapes that were found in a MHGraph, and what is left of it without them."""

    shapes: tuple[str, ...]
    rest: MHGraph | None


BOLD: str = "\x1b[1m"
RESET: str = "\x1b[0m"

SHAPES: tuple[Shape, ...] = (
    Shape(
        "Pent",
        "\x1b[34m",
        mhgraph(
            [
                [1, 2, 3],
                [1, 2, 4],
                [1, 2, 5],
                [1, 3, 4],
                [1, 3, 5],
                [1, 4, 5],
                [2, 3, 4],
                [2, 3, 5],
                [2, 4, 5],
                [3, 4, 5],
            ]
        ),
    ),
    Shape("Tet", "\x1b[32m", mhgraph([[1, 2, 3], [1, 2, 4], [1, 3, 4], [2, 3, 4]])),
    Shape("3-Tri", "\x1b[33m", mhgraph([[1, 2, 3], [1, 2, 4], [1, 3, 4]])),
    Shape("Tri", "\x1b[31m", mhgraph([[1, 2], [1, 3], [2, 3]])),
)
"""The shapes that get a name, in the order in which they are looked for."""


def take_out_shape(shape: Shape, mhg: MHGraph, *, colour: bool = False) -> Term | None:
    """Take one copy of a shape out of a MHGraph. Return None if it has no such subgraph."""
    is_subgraph: bool
    found: Morphism | Iterator[Morphism] | None
    is_subgraph, found = subgraph_search(shape.mhg, mhg, return_all=False)
    if not is_subgraph:
        return None
    # With return_all=False, a subgraph comes with a single Morphism.
    copy: Morphism = cast(Morphism, found)
    names: str = ", ".join(str(copy.translation[v]) for v in vertices(shape.mhg))
    text: str = f"{shape.name}({names})"
    rest: Counter[HEdge] = mhg - graph_image(copy, shape.mhg)
    return Term(
        shapes=(f"{BOLD}{shape.colour}{text}{RESET}" if colour else text,),
        rest=mhgraph(rest) if rest else None,
    )


def find_shapes(mhg: MHGraph, *, colour: bool = False) -> Term:
    """Take shapes out of a MHGraph until it has none of the `SHAPES`."""
    term: Term = Term((), mhg)
    for shape in SHAPES:
        while term.rest is not None:
            found: Term | None = take_out_shape(shape, term.rest, colour=colour)
            if found is None:
                break
            term = Term(term.shapes + found.shapes, found.rest)
    return term


def edges_string(mhg: MHGraph) -> str:
    """List the edges of a MHGraph, without multiplicities if they are all one."""
    if any(multiplicity > 1 for multiplicity in mhg.values()):
        return str(mhg)
    hedges: list[list[Vertex]] = sorted(map(sorted, mhg), key=lambda h: (len(h), h))
    return ",".join(f"({','.join(map(str, hedge))})" for hedge in hedges)


def readable(mhg: MHGraph, *, colour: bool = False) -> str:
    """Describe a MHGraph by the shapes in it and the edges that are left.

    Args:
        mhg: a MHGraph.
        colour: if True then show the names of the shapes in colour, for a terminal.

    Example:
        >>> readable(mhgraph([[1, 2], [1, 3], [2, 3], [3, 4]]))
        'Tri(1, 2, 3) + (3,4)'
    """
    term: Term = find_shapes(mhg, colour=colour)
    rest: tuple[str, ...] = () if term.rest is None else (edges_string(term.rest),)
    return " + ".join(term.shapes + rest)
