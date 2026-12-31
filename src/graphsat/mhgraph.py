"""Constructors and functions for Loopless-Multi-Hyper-Graphs.

## Definition of a Loopless-Multi-Hyper-Graph

Throughout this module, we will take the term *MHGraph* to refer to mathematical objects
with the following properties:

- All simple graphs (as laid out on the graph.py module) are MHGraphs.
- Hyper-edges (referred to simply as an HEdge) are allowed, meaning that an edge can join
  more than two vertices together.
- Multi-edges are allowed, meaning that each HEdge comes with a non-negative
  multiplicity:
    - multiplicity one HEdges are called simple edges.
    - multiplicity zero HEdges are simply ignored.
- Multi-hyper-edges are allowed (meaning hyper-edges can also have multiplicities).
- Isolated vertices are allowed (single-vertex-edge are allowed -- think of these as
  self-loops).
- Collapsed edges are not allowed, meaning an edge can be incident on a given vertex
  only once.

An *HGraph* is a MHGraph without HEdge-multiplicities.

A `MHGraph` is a `Graph`, and a `HEdge` an `Edge`, of
[multihypergraph](https://vaibhavkarve.github.io/multihypergraph/), with integer vertices.
"""

from __future__ import annotations

import itertools as it
from collections import Counter
from collections import Counter as counter
from collections.abc import Collection, Iterator, Sequence
from fractions import Fraction
from typing import TypeAlias

from loguru import logger
from multihypergraph.objects import Edge
from multihypergraph.objects import Graph as MultiGraph

from graphsat.graph import Graph, Vertex, graph, vertex

# Classes and Types
# =================


HEdge: TypeAlias = Edge[int]
"""A multihypergraph `Edge` with integer vertices. In graphsat, each Vertex occurs once."""


class CompactHEdge(Edge[int]):
    """The `HEdge` that graphsat makes, with each Vertex once. It prints as `(1, 2)`.

    Make one with `hedge()`. HEdges are dictionary keys in every MHGraph, so this class hashes
    and compares faster than a `Counter` does. It relies on `hedge()` for each Vertex to occur
    once, and on the HEdge never changing.
    """

    _hash: int | None = None

    def __hash__(self) -> int:
        """Return the hash of the equal `Edge`, computed once."""
        if self._hash is None:
            self._hash = super().__hash__()
        return self._hash

    def __eq__(self, other: object) -> bool:
        """Compare with a HEdge as dictionaries, and with other objects as a `Counter`."""
        if isinstance(other, CompactHEdge):
            return dict.__eq__(self, other)
        return super().__eq__(other)

    def __repr__(self) -> str:
        """Pretty-print the HEdge in a compact way."""
        return "(" + ", ".join(map(str, sorted(self))) + ")"

    def __str__(self) -> str:
        """Print the same as `repr` does."""
        return repr(self)


class HGraph(frozenset[HEdge]):
    """`HGraph` is a subclass of `frozenset[HEdge]`: a MHGraph without multiplicities."""


class MHGraph(MultiGraph[int]):
    """A multihypergraph `Graph`: it counts the multiplicity of each of its HEdges.

    Treat it as immutable: it is hashable, and other functions cache results by MHGraph.
    """

    def __repr__(self) -> str:
        """Print the MHGraph in a compact way."""
        unicode_superscripts: dict[int, str]
        unicode_superscripts = {
            1: "\u00b9",
            2: "\u00b2",
            3: "\u00b3",
            4: "\u2074",
            5: "\u2075",
            6: "\u2076",
            7: "\u2077",
            8: "\u2078",
            9: "\u2079",
        }

        # HEdges compare as sets, by inclusion, so sort by their vertices instead.
        ordered_hedges: list[HEdge] = sorted(self, key=lambda h: (len(h), sorted(h)))

        def superscript(hedge_: HEdge) -> str:
            multiplicity: int = self.get(hedge_, 0)
            return unicode_superscripts.get(multiplicity, f"^{multiplicity}")

        hedge_strings: list[str]
        hedge_strings = [str(h) + superscript(h) for h in ordered_hedges]

        return ",".join(hedge_strings)

    def __str__(self) -> str:
        """Print the same as `repr` does."""
        return repr(self)


class GraphNode:
    """This is a MHGraph that can also act as the node in a tree.

    API for interpreting MHGraphs rewriting as trees.

    Each MHGraph starts off as the root of a tree. A rewrite on the graph
    creates a bunch of child-nodes such that the original graph is
    equisatisfiable to the union of the child nodes. Rewriting when applied
    recursively to the nodes will result in a tree of greater height.

    The graph can be written as being equisatisfiable to the leaves of its
    rewrite tree.

    """

    def __init__(
        self,
        graph_instance: MHGraph,
        free: Vertex = vertex(1),
        parent: None | GraphNode = None,
        children: None | list[MHGraph] = None,
    ) -> None:
        """Make MHGraph into a node with relevant args."""
        self.graph: MHGraph = graph_instance
        self.free: Vertex = free
        self.parent: None | GraphNode = parent
        self.children: list[GraphNode] = []
        # Each child adds itself to `self.children`.
        for child in children or []:
            GraphNode(child, parent=self)
        if parent is not None:
            parent.children.append(self)

    @property
    def depth(self) -> int:
        """Count the nodes above this one."""
        return 0 if self.parent is None else self.parent.depth + 1

    @property
    def leaves(self) -> tuple[GraphNode, ...]:
        """Give the nodes of this tree that have no children, from left to right."""
        if not self.children:
            return (self,)
        return tuple(it.chain.from_iterable(child.leaves for child in self.children))

    def _lines(self, *, first: str, rest: str) -> Iterator[str]:
        """Draw this tree. `first` goes before this node, and `rest` before those below."""
        yield f"{first} {self.graph} " + ("" if self.parent else f"@{self.free}")
        for child in self.children[:-1]:
            yield from child._lines(first=f"{rest}├── ", rest=f"{rest}│   ")
        for child in self.children[-1:]:
            yield from child._lines(first=f"{rest}└── ", rest=f"{rest}    ")

    def __str__(self) -> str:
        """Pretty print a tree."""
        return "\n".join(self._lines(first="", rest=""))

    def __repr__(self) -> str:
        """Print the same as `str` does."""
        return str(self)


# Constructor Functions
# =====================


def hedge(vertex_collection: Collection[int | Vertex] | HEdge) -> HEdge:
    """Constructor-function for HEdge type.

    For definition of HEdge, refer to [`graphsat.mhgraph`][].
    This function is idempotent.

    Args:
        vertex_collection: a nonempty collection (list, tuple,
            set, or frozenset) of Vertices.

    Returns:
        Check that each element satisfies the axioms for being a Vertex.
        If yes, then cast to HEdge.

    Raises:
        ValueError: If `vertex_collection` is an empty collection.

    """
    if isinstance(vertex_collection, CompactHEdge):
        return vertex_collection
    if not vertex_collection:
        raise ValueError(f"Encountered empty input {list(vertex_collection)}")
    return CompactHEdge(frozenset(map(vertex, vertex_collection)))


def hgraph(hedge_collection: Collection[Collection[int]] | HGraph) -> HGraph:
    """Constructor-function for HGraph type.

    A HGraph, is a MHGraph without HEdge-multiplicities.
    This function is idempotent.

    Args:
        hedge_collection: a nonempty collection
            (counter, list, tuple, set, or frozenset) of nonempty collection of Vertices.

    Returns:
        If each element of the collection satisfies the axioms for being a HEdge, then the
        input is cast as a graph.PreGraph and then a HGraph.

    Raises:
        ValueError: If `hedge_collection` is an empty collection.

    """
    if not hedge_collection:
        raise ValueError(f"Encountered empty input {hedge_collection}")
    return HGraph(set(map(hedge, hedge_collection)))


def mhgraph(edge_collection: Collection[Collection[int | Vertex]]) -> MHGraph:
    """Constructor-function for MHGraph type.

    For definition of a MHGraph, refer to [`graphsat.mhgraph`][].
    This function is idempotent.

    Args:
        edge_collection: a nonempty Collection
            (counter, list, tuple, set, or frozenset) of nonempty collections of Vertices.

    Returns:
        If `edge_collection` is a Counter, then this function takes HEdge-multiplicities
        into account (values of the Counter). If each element of the collection satisfies
        the axioms for being an HEdge, then the input is cast as a MHGraph and then a
        MHGraph.

    Raises:
        ValueError: If `edge_collection` is an empty collection.

    """
    if not edge_collection:
        raise ValueError(f"Encountered empty input {list(edge_collection)}")

    try:
        # edge_collection is a Counter.

        # ty can ignore a missing `elements`, because the except block catches it.
        return MHGraph(map(hedge, edge_collection.elements()))  # ty: ignore[missing-attribute]
    except AttributeError:
        # edge_collection is not a Counter.
        return MHGraph(map(hedge, edge_collection))


# Basic Functions
# ===============


def vertices(mhg: HGraph | MHGraph) -> frozenset[Vertex]:
    """Return a `frozenset` of all vertices of a MHGraph."""
    return frozenset(it.chain.from_iterable(mhg))


def degree(vertex_instance: Vertex, mhg: MHGraph) -> int:
    """Return the degree of a `vertex_instance` in a MHGraph.

    This counts multiplicities.
    """
    return sum(multiplicity for hedge, multiplicity in mhg.items() if vertex_instance in hedge)


def weight(mhg: HGraph | MHGraph) -> Fraction:
    """Return the weight of a MHGraph: the sum of `2 ** -len(e)` over its HEdges `e`.

    A HEdge of multiplicity `m` counts `m` times. A Clause on `e` is false for a share
    `2 ** -len(e)` of all assignments, so if the weight is below 1, some assignment
    satisfies every Clause of every Cnf on the MHGraph. Such a MHGraph is satisfiable,
    unless it is oversaturated and so has no Cnf. A weight of 1 or more decides nothing.

    The result is exact, so comparing it with 1 has no rounding error.

    Args:
        mhg: a MHGraph, or a HGraph, whose HEdges count once each.

    Returns:
        The weight.

    """
    multiplicities: Counter[HEdge] = mhg if isinstance(mhg, Counter) else counter(mhg)
    # Add integers, in units of `2 ** -largest`, and make one Fraction at the end.
    total: int = 0
    largest: int = 0
    size: int
    for hedge_instance, multiplicity in multiplicities.items():
        size = len(hedge_instance)
        if size > largest:
            total <<= size - largest
            largest = size
        total += multiplicity << (largest - size)
    return Fraction(total, 1 << largest)


def pick_max_degree_vertex(mhg: MHGraph) -> Vertex:
    """Pick vertex of highest degree."""
    degree_sequence: dict[Vertex, int]
    degree_sequence = {v: degree(v, mhg) for v in vertices(mhg)}
    assert degree_sequence, "Graph nonempty implies degree sequence nonempty"
    return max(degree_sequence, key=lambda v: degree_sequence[v])


def pick_min_degree_vertex(mhg: MHGraph) -> Vertex:
    """Pick (any one) vertex of lowest degree."""
    vertex_degree_counter: Counter[Vertex]
    vertex_degree_counter = counter(v for hedge in mhg.elements() for v in hedge)
    # `.get` can return None in general, but not for the counter's own keys.
    return min(vertex_degree_counter, key=vertex_degree_counter.get)  # ty: ignore[no-matching-overload]


def star(mhg: MHGraph, vertex_instance: Vertex) -> tuple[HEdge, ...]:
    """Return the tuple of all HEdges in `mhg` incident at `vertex_instance`."""
    assert vertex_instance in vertices(mhg), (
        f"{vertex_instance} not of vertex_instance of {mhg}"
    )
    return tuple(hedge(h) for h in mhg.elements() if vertex_instance in h)


def link(mhg: MHGraph, vertex_instance: Vertex) -> tuple[HEdge, ...]:
    """Return the link of `mhg` at `vertex_instance`.

    This is the star projected away from `vertex_instance`.

    """
    return tuple(
        hedge(set(h) - {vertex_instance})
        for h in star(mhg, vertex_instance)
        if set(h) != {vertex_instance}
    )


def sphr(mhg: MHGraph, vertex_instance: Vertex) -> tuple[HEdge, ...]:
    """Return the list of all HEdges in `mhg` *not* incident at `vertex_instance`."""
    return tuple(hedge(h) for h in mhg.elements() if vertex_instance not in h)


def graph_union(mhg1: Sequence[HEdge] | MHGraph, mhg2: Sequence[HEdge] | MHGraph) -> MHGraph:
    """Union of the two graphs, which adds their HEdge-multiplicities.

    Args:
        mhg1: a MHGraph, or a Sequence of its HEdges.
        mhg2: the same type as `mhg1`.

    Returns:
        The MHGraph with all HEdges of both.

    """
    assert mhg1 or mhg2, f"Encountered empty input {mhg1 = } or {mhg2 = }"
    # ty can't know that both have the same type.
    return mhgraph(mhg1 + mhg2)  # ty: ignore[unsupported-operator]


# Conversion Functions
# ====================


def graph_from_mhgraph(mhg: MHGraph) -> Graph:
    """Obtain a simple Graph from a MHGraph if possible. If not, raise an AssertionError.

    A MHGraph can be converted to a simple Graph if:
    - it has no hyper-edges,
    - its edges have no multiplicities.

    Args:
        mhg: a MHGraph which can be coerced to a
            simple graph.

    Returns:
        A simple Graph with the same Edges as `mhg`, but with multiplicities
        removed.

    Raises:
        AssertionError: if `mhg` cannot be coerced to a simple graph.

    """
    assert all(multiplicity == 1 for multiplicity in mhg.values()), (
        "Multi-edges cannot be coerced to simple edges."
    )
    return graph(mhg.keys())


def hgraph_from_mhgraph(mhg: MHGraph) -> HGraph:
    """Obtain a HGraph by ignoring the HEdge-multiplicities of a MHGraph.

    Args:
        mhg: the MHGraph whose multiplicities to ignore.

    Returns:
        A HGraph with the same HEdges as `mhg`, but with multiplicities
        removed.

    """
    return hgraph(mhg.keys())


def mhgraph_from_graph(graph_instance: Graph) -> MHGraph:
    """Obtain a MHGraph from a simple Graph.

    Every Graph is also a MHGraph (after some coercion).

    Args:
        graph_instance: a simple Graph.

    Returns:
        A MHGraph whose HEdges are the Edges of `graph_instance` with HEdge-multiplicity
        one.

    """
    return mhgraph(graph_instance)


if __name__ == "__main__":
    logger.info("MHGraphs can be constructed using the mhgraph() function.")
    logger.info(">>> mhgraph([[1, 2, 3], [1, 2], [2, 3], [3, 1], [3, 2]])")
    logger.info(mhgraph([[1, 2, 3], [1, 2], [2, 3], [3, 1], [3, 2]]))
    logger.info("\n")
    logger.info("Or by passing a counter of HEdge-strings to the mhgraph() function.")
    logger.info(">>> mhgraph(counter({(1, 2, 3): 1, (1, 2): 1, (2, 3): 2, (3, 1): 1}))")
    logger.info(mhgraph(counter({(1, 2, 3): 1, (1, 2): 1, (2, 3): 2, (3, 1): 1})))
    logger.info("\n")
    logger.info("Given a MHGraph, we can get its vertices using the vertices() function.")
    logger.info(">>> vertices(mhgraph([[1, 2], [3, 1, 12]]))")
    logger.info(vertices(mhgraph([[1, 2], [3, 1, 12]])))
    logger.info("\n")
    logger.info("The degree() function returns the degree of a vertex in a MHGraph.")
    logger.info(">>> degree(2, mhgraph([[1, 2], [3, 1, 2], [1, 2]]))")
    logger.info(degree(Vertex(2), mhgraph([[1, 2], [3, 1, 2], [1, 2]])))
    logger.info("\n")
