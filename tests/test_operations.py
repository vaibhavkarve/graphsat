import itertools as it
from collections.abc import Callable
from typing import Literal

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st
from normal_form.cnf import FALSE_CNF, TRUE_CNF, Assignment, Bool, Cnf, cnf

from graphsat.mhgraph import GraphNode, MHGraph, mhgraph
from graphsat.operations import (
    KNOWN_RULES,
    Counterexample,
    NotEquisat,
    Side,
    apply_rule,
    graph_and,
    graph_equisat_mod_sphr,
    graph_or,
    graphs_equisat_a_bot,
    make_tree,
    pop2,
    pop3,
    sat_and,
    sat_or,
    satg,
)
from graphsat.sxpr import AtomicSxpr, SatSxpr
from graphsat.translation import cnfs_from_mhgraph
from tests.conftest import is_satisfiable, small_mhgraphs


def test_satg() -> None:
    assert satg(True)
    assert not satg(False)

    assert satg(mhgraph([[1, 2]]))
    assert satg(mhgraph([[1, 2]] * 2))
    assert satg(mhgraph([[1, 2]] * 3))
    assert not satg(mhgraph([[1, 2]] * 4))

    assert satg(AtomicSxpr(sat_and, (True,)))
    assert not satg(AtomicSxpr(sat_and, (True, False)))
    assert satg(SatSxpr(sat_and, (mhgraph([[1]]),)))
    assert not satg(SatSxpr(sat_and, (mhgraph([[1]]), mhgraph([[1]] * 2))))
    assert satg(SatSxpr(sat_and, (True,)))
    assert satg(SatSxpr(sat_or, (mhgraph([[1]] * 2), mhgraph([[1]]))))
    assert not satg(SatSxpr(sat_or, (False, mhgraph([[1]] * 2))))


def test_satg_refuses_other_types() -> None:
    wrong: object = "(1, 2)"
    with pytest.raises(AssertionError):
        satg(wrong)  # ty: ignore[invalid-argument-type]


def test_graph_or() -> None:
    loop: MHGraph = mhgraph([[1]])
    other: MHGraph = mhgraph([[2]])
    edge: set[Cnf] = set(cnfs_from_mhgraph(mhgraph([[1, 2]])))
    assert graph_or(loop, other) == edge
    assert graph_or(set(cnfs_from_mhgraph(loop)), set(cnfs_from_mhgraph(other))) == edge
    # The loop with itself gives a, not a, and "a or not a".
    assert graph_or(loop, loop) == {cnf([[1]]), cnf([[-1]]), TRUE_CNF}


def test_graph_and() -> None:
    edge1: MHGraph = mhgraph([[1, 2]])
    edge2: MHGraph = mhgraph([[2, 3]])
    both: MHGraph = mhgraph([[1, 2], [2, 3]])
    cnfs1: set[Cnf] = set(cnfs_from_mhgraph(edge1))
    cnfs2: set[Cnf] = set(cnfs_from_mhgraph(edge2))
    expected: set[Cnf] = set(cnfs_from_mhgraph(both))
    assert graph_and(edge1, edge2) == both
    assert graph_and(edge1, cnfs2) == expected
    assert graph_and(cnfs1, edge2) == expected
    assert graph_and(cnfs1, cnfs2) == expected
    assert graph_and({FALSE_CNF}, cnfs1) == {FALSE_CNF}


def models(x: Cnf) -> set[tuple[bool, ...]]:
    """Every assignment of variables 1 to 4 that satisfies `x`, found by brute force."""

    def true(literal: int | Bool, values: tuple[bool, ...]) -> bool:
        if isinstance(literal, Bool):
            return literal is Bool.TRUE
        return values[abs(literal) - 1] == (literal > 0)

    return {
        values
        for values in it.product([False, True], repeat=4)
        if all(any(true(literal, values) for literal in c) for c in x)
    }


def agrees(assignment: Assignment, values: tuple[bool, ...]) -> bool:
    return all(values[v - 1] == (b is Bool.TRUE) for v, b in assignment.items())


cnf_sets: st.SearchStrategy[set[Cnf]] = st.sets(
    st.lists(
        st.lists(st.sampled_from([-4, -3, -2, -1, 1, 2, 3, 4]), min_size=1, max_size=3),
        min_size=1,
        max_size=4,
    ).map(cnf),
    max_size=4,
)


@given(graph1=cnf_sets, graph2=cnf_sets)
@example(graph1=set(), graph2=set())
@example(graph1={FALSE_CNF}, graph2={cnf([[1]])})
@example(graph1={TRUE_CNF, cnf([[1]])}, graph2={cnf([[1]])})
@example(graph1={cnf([[1]])}, graph2={TRUE_CNF, cnf([[2]])})
def test_graphs_equisat_a_bot(graph1: set[Cnf], graph2: set[Cnf]) -> None:
    result: Literal[True] | Counterexample = graphs_equisat_a_bot(graph1, graph2)
    unmatched: set[Cnf] = {
        x1 for x1 in graph1 if not any(models(x2) <= models(x1) for x2 in graph2)
    }
    assert bool(result) == (not unmatched)
    if isinstance(result, Counterexample):
        assert result.cnf in unmatched
        assert result.assignments.keys() == graph2
        for x2, assignment in result.assignments.items():
            # The assignment makes the unmatched Cnf false, but x2 can still be true.
            assert not any(agrees(assignment, values) for values in models(result.cnf))
            assert any(agrees(assignment, values) for values in models(x2))


def test_graph_equisat_mod_sphr() -> None:
    edge: MHGraph = mhgraph([[1, 2]])
    double: MHGraph = mhgraph([[1, 2]] * 2)
    assert graph_equisat_mod_sphr(edge, edge)
    assert graph_equisat_mod_sphr(edge, set(cnfs_from_mhgraph(edge)))
    assert graph_equisat_mod_sphr(set(cnfs_from_mhgraph(edge)), edge)
    assert not graph_equisat_mod_sphr(edge, double)


def test_graph_equisat_mod_sphr_says_which_side_failed() -> None:
    weak: set[Cnf] = {cnf([[1, 2]])}
    both: set[Cnf] = {cnf([[1, 2]]), cnf([[1]])}
    # Every Cnf of `weak` is in `both`, but nothing in `weak` implies "1".
    for graph1, graph2, side in [(both, weak, Side.GRAPH1), (weak, both, Side.GRAPH2)]:
        result: Literal[True] | NotEquisat = graph_equisat_mod_sphr(graph1, graph2)
        assert isinstance(result, NotEquisat)
        assert bool(result) is False
        assert result.side is side
        assert result.counterexample.cnf == cnf([[1]])
        assert bool(result.counterexample) is False


def children(rule: GraphNode) -> list[MHGraph]:
    return [child.graph for child in rule.children]


@pytest.mark.parametrize("rule", KNOWN_RULES, ids=lambda rule: str(rule.graph))
def test_known_rules_rewrite_their_own_graph(rule: GraphNode) -> None:
    assert apply_rule(rule.graph, rule) == children(rule)


@pytest.mark.parametrize("pop", [pop2, pop3])
def test_pop_needs_a_multi_edge(pop: Callable[[int], GraphNode]) -> None:
    with pytest.raises(AssertionError):
        pop(1)


@pytest.mark.parametrize("rule", KNOWN_RULES, ids=lambda rule: str(rule.graph))
@given(rest=small_mhgraphs)
@settings(max_examples=max(10, settings().max_examples // 4))
def test_known_rules_keep_satisfiability(rule: GraphNode, rest: MHGraph) -> None:
    # Glue the rule to the rest of a graph, away from its free vertex.
    around: MHGraph = mhgraph([[v + 1 for v in h] for h in rest.elements()])
    whole: MHGraph = mhgraph(rule.graph + around)
    rewritten: list[MHGraph] = [mhgraph(child + around) for child in children(rule)]
    assert is_satisfiable(whole) == all(map(is_satisfiable, rewritten))


def test_apply_rule_that_does_not_fit() -> None:
    smooth: GraphNode = KNOWN_RULES[0]
    # The rule needs a path of two edges.
    edge: MHGraph = mhgraph([[1, 2]])
    assert apply_rule(edge, smooth) == [edge]
    # K4 has such paths, but all their middle vertices have degree 3.
    k4: MHGraph = mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
    assert apply_rule(k4, smooth) == [k4]


@given(small_mhgraphs)
def test_leaves_of_a_tree_decide_satisfiability(mhg: MHGraph) -> None:
    leaves: list[MHGraph] = [leaf.graph for leaf in make_tree(mhg).leaves]
    assert is_satisfiable(mhg) == all(map(is_satisfiable, leaves))


def test_make_tree() -> None:
    # Smoothing a triangle leaves a double edge, which pops to a loop.
    tree: GraphNode = make_tree(mhgraph([[1, 2], [2, 3], [1, 3]]))
    assert [leaf.graph.total() for leaf in tree.leaves] == [1]
    assert [leaf.depth for leaf in tree.leaves] == [3]
