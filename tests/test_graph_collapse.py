import itertools as it

import pytest
from hypothesis import given
from hypothesis import strategies as st
from normal_form.cnf import FALSE_CNF, TRUE_CNF, Cnf, cnf

from graphsat.graph_collapse import (
    create_grouping,
    group_set_cnf_by_mhgraph,
    group_trivial_cnf,
    missing_cnf,
    print_grouping_table,
)
from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.translation import cnfs_from_mhgraph, number_of_cnfs
from tests.conftest import small_mhgraphs


def test_missing_cnf_examples() -> None:
    assert missing_cnf({cnf([[1]])}, mhgraph([[1]])) == cnf([[-1]])
    assert missing_cnf({cnf([[1]]), cnf([[-1]])}, mhgraph([[1]])) is None
    assert missing_cnf(set(), mhgraph([[1], [1], [1]])) is None


@given(graph=small_mhgraphs.filter(number_of_cnfs), data=st.data())
def test_missing_cnf_is_first_one_left_out(graph: MHGraph, data: st.DataObject) -> None:
    cnfs: list[Cnf] = list(it.islice(cnfs_from_mhgraph(graph, randomize=False), 20))
    left_out: set[Cnf] = data.draw(st.sets(st.sampled_from(cnfs), min_size=1))
    assert missing_cnf(set(cnfs) - left_out, graph) == next(x for x in cnfs if x in left_out)


@given(graph=small_mhgraphs)
def test_missing_cnf_of_complete_set(graph: MHGraph) -> None:
    assert missing_cnf(set(cnfs_from_mhgraph(graph)), graph) is None


def test_group_trivial_cnf() -> None:
    assert not group_trivial_cnf(set())
    assert group_trivial_cnf({TRUE_CNF}) == {"TRUE_Graph": {TRUE_CNF}}
    assert group_trivial_cnf({FALSE_CNF}) == {"FALSE_Graph": {FALSE_CNF}}
    assert group_trivial_cnf({TRUE_CNF, FALSE_CNF}) == {
        "TRUE_Graph": {TRUE_CNF},
        "FALSE_Graph": {FALSE_CNF},
    }
    assert group_trivial_cnf({TRUE_CNF, cnf([[1]])}) == group_trivial_cnf({TRUE_CNF})


def test_group_set_cnf_by_mhgraph() -> None:
    s1: set[Cnf] = {cnf([[1, 2]]), cnf([[-1, -2]])}
    g1: MHGraph = mhgraph([[1, 2]])

    s2: set[Cnf] = {cnf([[1, 2, 3]]), cnf([[-1, -2, -3]])}
    g2: MHGraph = mhgraph([[1, 2, 3]])

    assert group_set_cnf_by_mhgraph(set()) == {}
    assert group_set_cnf_by_mhgraph(s1) == {g1: s1}
    assert group_set_cnf_by_mhgraph(s2) == {g2: s2}
    assert group_set_cnf_by_mhgraph(s1 | s2) == {g1: s1, g2: s2}


def test_create_grouping() -> None:
    loop: MHGraph = mhgraph([[1]])
    edge: MHGraph = mhgraph([[1, 2]])
    cnfs: set[Cnf] = {cnf([[1]]), cnf([[-1]]), cnf([[1, 2]]), TRUE_CNF, FALSE_CNF}
    assert create_grouping(cnfs) == {
        loop: "Complete",
        edge: {cnf([[1, 2]])},
        "TRUE_Graph": {TRUE_CNF},
        "FALSE_Graph": {FALSE_CNF},
    }


def test_print_grouping_table(capsys: pytest.CaptureFixture[str]) -> None:
    print_grouping_table({cnf([[1, 2]]), cnf([[1]]), cnf([[-1]])})
    output: str = capsys.readouterr().out
    assert "(1, 2)¹" in output
    assert str(cnf([[1, 2]])) in output
    assert "Complete" in output
