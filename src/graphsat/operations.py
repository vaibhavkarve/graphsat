"""Functions for working with graph-satisfiability and various graph parts."""

import itertools as it
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import Enum
from typing import Literal, assert_never, cast

from multipledispatch import dispatch
from normal_form import cnf, prop, sat

import graphsat.morphism as morph
from graphsat import translation
from graphsat.graph import Vertex, vertex
from graphsat.mhgraph import GraphNode, MHGraph, degree, graph_union, mhgraph
from graphsat.sxpr import AtomicSxpr, SatSxpr


# A bool is a known sat status, not a flag.
def satg(arg: bool | MHGraph | SatSxpr[bool | MHGraph]) -> bool:  # noqa: FBT001
    """Sat-solve if it is a graph. Else just return the bool."""
    match arg:
        case bool():
            return arg
        case MHGraph():
            return bool(translation.mhgraph_pysat_satcheck(arg))
        case SatSxpr():
            return satg(arg.reduce())
        case _ as unreachable:
            assert_never(unreachable)


def sat_and(
    # A bool is a known sat status, not a flag.
    graph1: bool | MHGraph | AtomicSxpr,  # noqa: FBT001
    graph2: bool | MHGraph | AtomicSxpr,  # noqa: FBT001
) -> bool:
    """Return the conjunction of the sat-status of each graph."""
    return satg(graph1) and satg(graph2)


def sat_or(
    # A bool is a known sat status, not a flag.
    graph1: bool | MHGraph | AtomicSxpr,  # noqa: FBT001
    graph2: bool | MHGraph | AtomicSxpr,  # noqa: FBT001
) -> bool:
    """Return the disjunction of the sat-status of each graph."""
    return satg(graph1) or satg(graph2)


def graph_or(graph1: MHGraph | set[cnf.Cnf], graph2: MHGraph | set[cnf.Cnf]) -> set[cnf.Cnf]:
    """Disjunction of the Cartesian product of Cnfs."""
    if not isinstance(graph1, set):
        graph1 = set(translation.cnfs_from_mhgraph(mhgraph(graph1)))
    if not isinstance(graph2, set):
        graph2 = set(translation.cnfs_from_mhgraph(mhgraph(graph2)))

    product: Iterator[tuple[cnf.Cnf, cnf.Cnf]] = it.product(graph1, graph2)
    disjunction: Iterator[cnf.Cnf] = it.starmap(prop.cnf_or_cnf, product)
    disjunction_reduced: Iterator[cnf.Cnf] = map(cnf.tauto_reduce, disjunction)
    return set(disjunction_reduced)


@dispatch(MHGraph, MHGraph)
def graph_and(graph1: MHGraph, graph2: MHGraph) -> MHGraph:
    """Conjunction of two MHGraphs: their union, which adds multiplicities."""
    return graph_union(graph1, graph2)


# ty can't follow the overloads of multipledispatch.
@dispatch(MHGraph, set)
def graph_and(graph1: MHGraph, set2: set[cnf.Cnf]) -> set[cnf.Cnf]:
    """Conjunction of each Cnf on a MHGraph with each Cnf of a set."""
    set1: set[cnf.Cnf] = set(translation.cnfs_from_mhgraph(mhgraph(graph1)))
    return graph_and(set1, set2)


@dispatch(set, MHGraph)
def graph_and(set1: set[cnf.Cnf], mhgraph2: MHGraph) -> set[cnf.Cnf]:
    """Conjunction of each Cnf of a set with each Cnf on a MHGraph."""
    return graph_and(mhgraph2, set1)


@dispatch(set, set)
def graph_and(set1: set[cnf.Cnf], set2: set[cnf.Cnf]) -> set[cnf.Cnf]:
    """Conjunction of the Cartesian product of two sets of Cnfs.

    Either argument can also be a MHGraph, which stands for the set of all Cnfs on it. For
    two MHGraphs, the result is a MHGraph: their union.
    """
    product: it.product[tuple[cnf.Cnf, cnf.Cnf]] = it.product(set1, set2)
    conjunction: it.starmap[cnf.Cnf] = it.starmap(prop.cnf_and_cnf, product)
    conjunction_reduced: map[cnf.Cnf] = map(cnf.tauto_reduce, conjunction)
    return set(conjunction_reduced)


@dataclass(frozen=True)
class Counterexample:
    """A Cnf of one set that no Cnf of the other set implies. It counts as false.

    Attributes:
       cnf: the Cnf x₁ of the first set.
       assignments: for every Cnf x₂ of the second set, an Assignment that makes x₁ false
          and that x₂ can survive: x₂ stays satisfiable after the Assignment is made.
    """

    cnf: cnf.Cnf
    assignments: dict[cnf.Cnf, cnf.Assignment] = field(hash=False)

    def __bool__(self) -> Literal[False]:
        """Return `False`, since the check failed."""
        return False


class Side(Enum):
    """One of the two arguments of `graph_equisat_mod_sphr`."""

    GRAPH1 = "graph1"
    GRAPH2 = "graph2"


@dataclass(frozen=True)
class NotEquisat:
    """Why `graph_equisat_mod_sphr` could not show two graphs equisatisfiable.

    It counts as false.

    Attributes:
       side: the argument that `counterexample.cnf` belongs to. No Cnf of the other
          argument implies it.
       counterexample: the Cnf, with an Assignment for every Cnf of the other argument.
    """

    side: Side
    counterexample: Counterexample

    def __bool__(self) -> Literal[False]:
        """Return `False`, since the check failed."""
        return False


def graphs_equisat_a_bot(
    graph1: set[cnf.Cnf], graph2: set[cnf.Cnf]
) -> Literal[True] | Counterexample:
    """Check ∀ x₁ ∈ G₁, ∃ x₂ ∈ G₂, ∀ a ∈ A, x₁[a] ~ ⊥ → x₂[a] ~ ⊥.

    In words: every Cnf of `graph1` is implied by some Cnf of `graph2`.

    Args:
       graph1: the set of Cnfs G₁.
       graph2: the set of Cnfs G₂.

    Return:
       `True`, or a `Counterexample` that holds a Cnf x₁ for which no x₂ works.
    """

    def falsified(cnf_instance: cnf.Cnf, assignment: cnf.Assignment) -> bool:
        return not sat.cnf_pysat_satcheck(cnf.assign(cnf_instance, assignment))

    for cnf1 in graph1:
        # The assignments a with x₁[a] ~ ⊥, over the variables of x₁ itself.
        falsifying: list[cnf.Assignment] = [
            a for a in sat.generate_assignments(cnf1) if falsified(cnf1, a)
        ]
        escapes: dict[cnf.Cnf, cnf.Assignment] = {}
        for cnf2 in graph2:
            escape: cnf.Assignment | None = next(
                (a for a in falsifying if not falsified(cnf2, a)), None
            )
            if escape is None:
                break
            escapes[cnf2] = escape
        else:
            return Counterexample(cnf1, escapes)
    return True


def graph_equisat_mod_sphr(
    graph1: MHGraph | set[cnf.Cnf], graph2: MHGraph | set[cnf.Cnf]
) -> Literal[True] | NotEquisat:
    """Check graphs are equisat by the A⊥ criterion.

    This helps us conclude that Sphr∧G₁ is equisat to Sphr∧G₂ by the ⊥
    criterion.

    Args:
       graph1: a MHGraph, or a set of Cnfs.
       graph2: a MHGraph, or a set of Cnfs.

    Return:
       `True`, or a `NotEquisat` that says which side failed and holds a counterexample.
    """
    if not isinstance(graph1, set):
        graph1 = set(translation.cnfs_from_mhgraph(mhgraph(graph1)))
    if not isinstance(graph2, set):
        graph2 = set(translation.cnfs_from_mhgraph(mhgraph(graph2)))

    assert graph1 and graph2
    forward: Literal[True] | Counterexample = graphs_equisat_a_bot(graph1, graph2)
    if isinstance(forward, Counterexample):
        return NotEquisat(Side.GRAPH1, forward)
    backward: Literal[True] | Counterexample = graphs_equisat_a_bot(graph2, graph1)
    if isinstance(backward, Counterexample):
        return NotEquisat(Side.GRAPH2, backward)
    return True


EDGE_SMOOTH: GraphNode = GraphNode(
    mhgraph([[1, 2], [1, 3]]), free=vertex(1), children=[mhgraph([[2, 3]])]
)

HEDGE_SMOOTH: GraphNode = GraphNode(
    mhgraph([[1, 2, 3], [1, 2, 4]]), free=vertex(1), children=[mhgraph([[2, 3, 4]])]
)

R1: GraphNode = GraphNode(
    mhgraph([[1, 2, 3], [1, 2]]), free=vertex(1), children=[mhgraph([[2, 3]])]
)

R2: GraphNode = GraphNode(
    mhgraph([[1, 2, 3], [1, 2], [1, 3]]),
    free=vertex(1),
    children=[mhgraph([[2]]), mhgraph([[3]])],
)


R4: GraphNode = GraphNode(
    mhgraph([[1, 2, 3], [1, 2, 4], [1, 3, 4]]),
    free=vertex(1),
    children=[mhgraph([[2, 3]]), mhgraph([[2, 4]]), mhgraph([[3, 4]])],
)

R5: GraphNode = GraphNode(
    mhgraph([[1, 2, 3], [1, 4]]), free=vertex(1), children=[mhgraph([[2, 3, 4]])]
)

R7: GraphNode = GraphNode(
    mhgraph([[1, 2, 3], [1, 2, 3], [1, 2], [1, 3]]),
    free=vertex(1),
    children=[mhgraph([[2, 3]] * 3)],
)


LEAF1: GraphNode = GraphNode(mhgraph([[1]]), free=vertex(1), children=[])


def pop2(n: int) -> GraphNode:
    """Pop a simple-leaf vertex."""
    assert n > 1
    return GraphNode(
        mhgraph([[1, 2]] * n), free=vertex(1), children=[mhgraph([[2]] * (n // 2))]
    )


def pop3(n: int) -> GraphNode:
    """Pop a hyper-leaf vertex."""
    assert n > 1
    return GraphNode(
        mhgraph([[1, 2, 3]] * n),
        free=vertex(1),
        children=[mhgraph([[2, 3]] * (n // 2))],
    )


KNOWN_RULES: list[GraphNode] = (
    [EDGE_SMOOTH, HEDGE_SMOOTH]
    + [R1, R2, R4, R5, R7]
    + [pop2(n) for n in range(2, 5)]
    + [pop3(n) for n in range(2, 9)]
)
"""The reduction rules that `make_tree` applies, in this order.

Each rule is a tree of height one. A graph that contains the root is satisfiable exactly if it
is satisfiable with the root replaced by each of the children in turn. The rule only applies if
no other edge contains its free vertex.
"""


def apply_rule(graph: MHGraph, rule: GraphNode) -> list[MHGraph]:
    """Apply the given reduction rule if possible.

    If the rule does not fit anywhere, the result is a list of `graph` alone. If it does,
    then `graph` is satisfiable exactly if every MHGraph in the result is.

    ```text
    S : MHGraph -> R : list MHGraph
    fv : free Vertex of S

    S <= mhgraph
    - If no, then return mhgraph unchanged.
    - If yes, then store every way in which O is a subgraph of mhgraph.

    Run loop on "m"  m can fit O inside mhgraph.
    mO : MHGraph inside mhgraph
    mfv : Vertex of mO as well as mhgraph
    mReplace : MHGraph

    deg(fv, O) : this number should be preserved.
    Check deg(mfv, mhgraph) == deg(fv, O).
    - If no, then check the next "m".
    - If yes, then do the rewrite.
    mhgraph ->   mhgraph - mO + mReplace
    ```
    """
    is_subgraph: bool
    sub_morphs: None | morph.Morphism | Iterator[morph.Morphism]
    is_subgraph, sub_morphs = morph.subgraph_search(rule.graph, graph, return_all=True)
    if not is_subgraph:
        return [graph]

    for sub_morph in cast(Iterator[morph.Morphism], sub_morphs):
        mapped_free: Vertex
        mapped_free = sub_morph[rule.free]
        if degree(mapped_free, graph) != degree(rule.free, rule.graph):
            continue

        mapped_parent: MHGraph
        mapped_parent = morph.graph_image(sub_morph, rule.graph)

        mapped_children: Iterator[MHGraph]
        mapped_children = (
            morph.graph_image(sub_morph, child.graph) for child in rule.children
        )

        return [mhgraph(graph - mapped_parent + child) for child in mapped_children]
    return [graph]


def make_tree(mhgraph_instance: MHGraph, parent: None | GraphNode = None) -> GraphNode:
    """Make a tree starting at mhgraph_instance as root.

    Each node is rewritten with the first of the `KNOWN_RULES` that fits. The root is
    satisfiable exactly if every leaf is.
    """
    node: GraphNode = GraphNode(mhgraph_instance, parent=parent or GraphNode(mhgraph_instance))

    for rule in KNOWN_RULES:
        reduction: list[MHGraph] = apply_rule(mhgraph_instance, rule)
        if reduction[0] != mhgraph_instance:
            for child in reduction:
                make_tree(child, parent=node)
            return node
    return node
