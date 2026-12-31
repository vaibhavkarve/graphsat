import pickle
from collections import Counter as counter
from fractions import Fraction
from random import Random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from multihypergraph.objects import edge

from graphsat.graph import Graph, Vertex, vertex
from graphsat.mhgraph import (
    GraphNode,
    HEdge,
    HGraph,
    MHGraph,
    degree,
    graph_from_mhgraph,
    graph_union,
    hedge,
    hgraph,
    hgraph_from_mhgraph,
    link,
    mhgraph,
    mhgraph_from_graph,
    pick_max_degree_vertex,
    pick_min_degree_vertex,
    sphr,
    star,
    vertices,
    weight,
)
from tests.conftest import hedge_strategy, is_satisfiable, small_mhgraphs, vertex_strategy


def test__repr() -> None:
    assert repr(mhgraph([[1, 2], [2, 3], [3, 2]])) == "(1, 2)¹,(2, 3)²"
    assert (
        repr(mhgraph([[1, 2, 3], [3], [2, 1]] + [[4]] * 10))
        == "(3)¹,(4)^10,(1, 2)¹,(1, 2, 3)¹"
    )


@given(st.from_type(MHGraph), st.randoms())
def test__repr_ignores_the_order_of_hedges(instance: MHGraph, random: Random) -> None:
    hedges: list[HEdge] = list(instance.elements())
    random.shuffle(hedges)
    assert repr(mhgraph(hedges)) == repr(instance)


def test_mhgraph_counts_multiplicities() -> None:
    assert mhgraph(counter({(1, 2): 2, (1, 3): 1})) == mhgraph([[1, 2], [2, 1], [1, 3]])


def test_fromkeys_is_refused() -> None:
    with pytest.raises(NotImplementedError):
        MHGraph.fromkeys([hedge([1])])


@given(st.lists(st.integers(min_value=1), min_size=1))
def test_hedge_on_list_of_integers_input(instance: list[int]) -> None:
    pytest.raises(ValueError, hedge, [])
    pytest.raises(ValueError, hedge, [0])
    assert hedge(instance) == counter(set(instance))


@given(hedge_strategy)
def test_hedge_on_hedge_input(instance: HEdge) -> None:
    assert hedge(instance) == instance


@given(hedge_strategy)
def test_hedge_equals_the_plain_edge(instance: HEdge) -> None:
    plain: HEdge = edge(sorted(instance))
    assert instance == plain
    assert plain == instance
    assert hash(instance) == hash(plain)
    assert pickle.loads(pickle.dumps(instance)) == instance


@given(st.lists(hedge_strategy, min_size=1))
def test_hgraph_on_list_of_hedge_input(instance: list[HEdge]) -> None:
    pytest.raises(ValueError, hgraph, [])
    assert hgraph(instance) == frozenset(instance)
    assert hgraph(hgraph(instance)) == hgraph(instance)


@given(st.from_type(HGraph))
def test_hgraph_on_hgraph_input(instance: HGraph) -> None:
    assert hgraph(instance) == frozenset(instance)
    assert hgraph(hgraph(instance)) == hgraph(instance)


@given(st.lists(hedge_strategy, min_size=1))
def test_mhgraph_on_list_of_hedge_input(instance: list[HEdge]) -> None:
    pytest.raises(ValueError, mhgraph, [])
    assert mhgraph(instance) == counter(instance)
    assert mhgraph(mhgraph(instance)) == mhgraph(counter(instance))
    assert hash(mhgraph(instance))


@given(st.from_type(MHGraph))
def test_mhgraph_on_mhgraph_input(instance: MHGraph) -> None:
    # Test if instance is hashable.
    hash(instance)
    assert mhgraph(instance) == counter(instance)
    assert mhgraph(mhgraph(instance)) == mhgraph(counter(instance))


@given(st.one_of(st.from_type(HGraph), st.from_type(MHGraph)))
def test_vertices(instance: HGraph | MHGraph) -> None:
    assert vertices(instance) == {
        vertex_instance for edge_instance in instance for vertex_instance in edge_instance
    }


@pytest.mark.parametrize("vertex_instance,degree_output", [(2, 3), (1, 2), (4, 1), (5, 0)])
def test_degree(vertex_instance: int, degree_output: int) -> None:
    assert (
        degree(vertex(vertex_instance), mhgraph([[1, 2], [3, 4, 2], [1, 2]])) == degree_output
    )


@given(st.from_type(MHGraph), st.from_type(MHGraph))
def test_graph_union(instance1: MHGraph, instance2: MHGraph) -> None:
    union: MHGraph = graph_union(instance1, instance2)
    assert union == counter(instance1) + counter(instance2)
    assert graph_union(tuple(instance1.elements()), tuple(instance2.elements())) == union


@given(st.from_type(Graph))
def test_graph_from_mhgraph(graph_instance: Graph) -> None:
    # `graph_from_mhgraph ∘ mhgraph = id` on type Graph.
    assert graph_from_mhgraph(mhgraph(graph_instance)) == graph_instance


def test_graph_from_mhgraph_refuses_other_mhgraphs() -> None:
    with pytest.raises(AssertionError, match="Multi-edges"):
        graph_from_mhgraph(mhgraph([[1, 2], [1, 2]]))
    with pytest.raises(ValueError, match="hyperedge"):
        graph_from_mhgraph(mhgraph([[1, 2, 3]]))


@given(st.from_type(MHGraph))
def test_hgraph_from_mhgraph(instance: MHGraph) -> None:
    assert hgraph_from_mhgraph(instance) == set(instance)


@given(st.from_type(MHGraph), st.data())
def test_star_link_and_sphr(instance: MHGraph, data: st.DataObject) -> None:
    v: Vertex = data.draw(st.sampled_from(sorted(vertices(instance))))
    # The star and the sphere split the HEdges between them.
    assert counter(star(instance, v)) + counter(sphr(instance, v)) == instance
    assert len(star(instance, v)) == degree(v, instance)
    # The link is the star without the vertex, and without its loops.
    assert not any(v in h for h in link(instance, v))
    assert len(link(instance, v)) == degree(v, instance) - instance[hedge([v])]


@given(st.from_type(MHGraph))
def test_pick_vertex_by_degree(instance: MHGraph) -> None:
    degrees: list[int] = [degree(v, instance) for v in vertices(instance)]
    assert degree(pick_max_degree_vertex(instance), instance) == max(degrees)
    assert degree(pick_min_degree_vertex(instance), instance) == min(degrees)


@given(st.from_type(Graph))
def test_mhgraph_from_graph(graph_instance: Graph) -> None:
    assert isinstance(mhgraph_from_graph(graph_instance), MHGraph)


@given(st.from_type(MHGraph), vertex_strategy)
def test_graphnode(mhgraph_instance: MHGraph, vertex_instance: Vertex) -> None:
    gn: GraphNode = GraphNode(graph_instance=mhgraph_instance, free=vertex_instance)
    assert str(gn) == repr(gn) == f" {mhgraph_instance} @{vertex_instance}"


def test_graphnode_prints_its_children() -> None:
    gn: GraphNode = GraphNode(mhgraph([[1, 2], [1, 3]]), children=[mhgraph([[2, 3]])])
    assert str(gn) == " (1, 2)¹,(1, 3)¹ @1\n└──  (2, 3)¹ "


def test_graphnode_draws_a_tree() -> None:
    root: GraphNode = GraphNode(mhgraph([[1]]))
    first: GraphNode = GraphNode(mhgraph([[2]]), parent=root, children=[mhgraph([[3]])])
    last: GraphNode = GraphNode(mhgraph([[4]]), parent=root)
    assert str(root) == " (1)¹ @1\n├──  (2)¹ \n│   └──  (3)¹ \n└──  (4)¹ "
    assert root.leaves == (first.children[0], last)
    assert [leaf.depth for leaf in root.leaves] == [2, 1]


def test__weight() -> None:
    assert weight(mhgraph([[1, 2], [1, 2], [1, 2, 3], [4]])) == Fraction(9, 8)
    assert weight(hgraph([[1, 2, 3], [4]])) == Fraction(5, 8)


@given(st.from_type(MHGraph))
def test__weight_is_the_sum_over_hedges(mhg: MHGraph) -> None:
    assert weight(mhg) == sum(Fraction(1, 2 ** len(h)) for h in mhg.elements())


@given(small_mhgraphs.filter(lambda mhg: weight(mhg) < 1))
@settings(max_examples=max(10, settings().max_examples // 10))
def test__weight_below_one_is_satisfiable(mhg: MHGraph) -> None:
    assert is_satisfiable(mhg)
