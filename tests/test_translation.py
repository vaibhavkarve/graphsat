from collections import Counter as counter
from collections.abc import Callable, Iterator
from functools import partial

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st
from normal_form.cnf import Bool, Cnf, clause, cnf, lit, tauto_reduce
from normal_form.sat import cnf_bruteforce_satcheck, cnf_pysat_satcheck

from graphsat.graph import Vertex, vertex
from graphsat.mhgraph import HEdge, MHGraph, degree, hedge, mhgraph, vertices
from graphsat.translation import (
    MHGraphSatResult,
    OversaturatedMHGraph,
    SatMHGraph,
    UnsatMHGraph,
    clauses_from_hedge,
    cnfs_from_hedge,
    cnfs_from_mhgraph,
    has_double_loop,
    hyperbolic_cnfs_from_mhgraph,
    is_hyperbolic,
    is_oversaturated,
    lits_from_vertex,
    mhgraph_bruteforce_satcheck,
    mhgraph_disjoint_satcheck,
    mhgraph_from_cnf,
    mhgraph_hyperbolic_satcheck,
    mhgraph_minisat_satcheck,
    mhgraph_pysat_satcheck,
    number_of_cnfs,
    simplify_at_leaves_and_loops,
    simplify_at_loops,
)
from tests.conftest import is_satisfiable, small_mhgraphs, vertex_strategy


def test_literals_from_vertex() -> None:
    # Typical example
    assert lits_from_vertex(vertex(1)) == (lit(1), lit(-1))


def test_clauses_from_hedge() -> None:
    # Typical example with isolated vertex.
    assert set(clauses_from_hedge(hedge((1,)))) == {clause([1]), clause([-1])}
    # Typical example with edge of size=2.
    assert set(clauses_from_hedge(hedge((1, 2)))) == {
        clause([1, 2]),
        clause([1, -2]),
        clause([-1, 2]),
        clause([-1, -2]),
    }


def test_cnfs_from_hedge() -> None:
    # Typical example with isolated vertex, multiplicity=1.
    assert set(cnfs_from_hedge(hedge([1]), 1)) == {cnf([[1]]), cnf([[-1]])}

    # Typical example with isolated vertex, multiplicity=2.
    assert list(cnfs_from_hedge(hedge([1]), 2)) == [cnf([[1], [-1]])]

    assert not list(cnfs_from_hedge(hedge([1]), 3))  #  exceeds possible multiplicity

    # Typical example with edge of size=2, multiplicity=1.
    assert set(cnfs_from_hedge(hedge({1, 2}), 1)) == {
        cnf([[1, 2]]),
        cnf([[1, -2]]),
        cnf([[-1, 2]]),
        cnf([[-1, -2]]),
    }

    # Typical example with edge of size=2, multiplicity=1.
    assert set(cnfs_from_hedge(hedge({1, 2}), 2)) == {
        cnf([[1, 2], [1, -2]]),
        cnf([[1, 2], [-1, 2]]),
        cnf([[1, 2], [-1, -2]]),
        cnf([[1, -2], [-1, 2]]),
        cnf([[1, -2], [-1, -2]]),
        cnf([[-1, 2], [-1, -2]]),
    }

    # Typical example with edge of size=2, multiplicity=3.
    assert set(cnfs_from_hedge(hedge({1, 2}), 3)) == {
        cnf([[1, 2], [1, -2], [-1, 2]]),
        cnf([[1, 2], [1, -2], [-1, -2]]),
        cnf([[1, 2], [-1, 2], [-1, -2]]),
        cnf([[1, -2], [-1, 2], [-1, -2]]),
    }

    # Typical example with edge of size=2, multiplicity=4.
    assert list(cnfs_from_hedge(hedge({1, 2}), 4)) == [
        cnf([[1, 2], [1, -2], [-1, 2], [-1, -2]])
    ]

    with pytest.raises(ValueError):  # zero multplicity. Raises ValueError when making CNFs.
        list(cnfs_from_hedge(hedge({1, 2}), 0))
    assert not list(cnfs_from_hedge(hedge({1, 2}), 5))  # exceeds allowed multiplicity.


@pytest.mark.parametrize(
    "mhgraph_instance,hedge,multiplicity",
    [
        ([[1]], {1}, 1),
        ([[1]] * 2, {1}, 2),
        ([[1]] * 3, {1}, 3),
        ([[1, 2]], {1, 2}, 1),
        ([[1, 2]] * 2, {1, 2}, 2),
        ([[1, 2]] * 3, {1, 2}, 3),
        ([[1, 2]] * 4, {1, 2}, 4),
        ([[1, 2]] * 5, {1, 2}, 5),
        ([[1, 2, 3]] * 9, {1, 2}, 9),
    ],
)
def test_cnfs_from_mhgraph(
    mhgraph_instance: list[list[int]], hedge: HEdge, multiplicity: int
) -> None:
    assert set(cnfs_from_mhgraph(mhgraph(mhgraph_instance))) == set(
        cnfs_from_hedge(hedge, multiplicity)
    )


def test_mhgraph_bruteforce_satcheck() -> None:
    satchecker: Callable[[MHGraph], MHGraphSatResult] = mhgraph_bruteforce_satcheck
    assert satchecker(mhgraph([[1]]))
    assert not satchecker(mhgraph([[1], [1]]))
    assert satchecker(mhgraph([[1, 2]]))
    assert satchecker(mhgraph([[1, 2], [1, 2]]))
    assert satchecker(mhgraph([[1, 2], [1, 2], [1, 2]]))
    assert not satchecker(mhgraph([[1, 2], [1, 2], [1, 2], [1, 2]]))

    # K4 is unsat.
    assert not satchecker(mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]]))

    # Butterfly is unsat
    assert not satchecker(mhgraph([[1, 2], [1, 3], [2, 3], [2, 4], [2, 5], [4, 5]]))

    assert not satchecker(mhgraph([[1, 2], [1, 2], [1, 2], [1, 3], [2, 3]]))
    assert not satchecker(mhgraph([[1, 2], [1, 2], [2, 3], [2, 3]]))
    assert not satchecker(mhgraph([[1, 2], [1, 2], [2, 3], [2, 4], [3, 4]]))
    assert not satchecker(mhgraph([[1, 2], [1, 2], [1, 3], [1, 4], [2, 3], [2, 4]]))

    assert satchecker(mhgraph([[1, 2, 3]]))
    assert not satchecker(mhgraph(counter({frozenset({1, 2, 3}): 8})))


def test_mhgraph_pysat_satcheck() -> None:
    satchecker: Callable[[MHGraph], MHGraphSatResult] = mhgraph_pysat_satcheck
    assert satchecker(mhgraph([[1]]))
    assert not satchecker(mhgraph([[1]] * 2))
    assert not satchecker(mhgraph([[1]] * 3))

    assert satchecker(mhgraph([[1, 2]] * 1))
    assert satchecker(mhgraph([[1, 2]] * 2))
    assert satchecker(mhgraph([[1, 2]] * 3))
    assert not satchecker(mhgraph([[1, 2]] * 4))
    assert not satchecker(mhgraph([[1, 2]] * 5))
    assert not satchecker(mhgraph([[1, 2]] * 6))

    # K4-e is unsat
    assert satchecker(mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4]]))
    # K4 is unsat.
    assert not satchecker(mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]]))
    # Butterfly is unsat
    assert not satchecker(mhgraph([[1, 2], [1, 3], [2, 3], [2, 4], [2, 5], [4, 5]]))
    # Bowtie is unsat
    assert not satchecker(mhgraph([[1, 2], [1, 3], [2, 3], [2, 4], [4, 5], [4, 6], [5, 6]]))
    # 3-Book is unsat
    assert not satchecker(mhgraph([[1, 2], [1, 3], [2, 3], [1, 4], [2, 4], [1, 5], [2, 5]]))

    assert not satchecker(mhgraph([[1, 2], [1, 2], [1, 2], [1, 3], [2, 3]]))
    assert not satchecker(mhgraph([[1, 2], [1, 2], [2, 3], [2, 3]]))
    assert not satchecker(mhgraph([[1, 2], [1, 2], [2, 3], [2, 4], [3, 4]]))
    assert not satchecker(mhgraph([[1, 2], [1, 2], [1, 3], [1, 4], [2, 3], [2, 4]]))

    assert satchecker(mhgraph([[1, 2, 3]]))
    assert not satchecker(mhgraph(counter({frozenset({1, 2, 3}): 8})))


def test_mhgraph_minisat_satcheck() -> None:
    # Each Cnf starts a process, so these are small graphs.
    assert mhgraph_minisat_satcheck(mhgraph([[1]]))
    assert not mhgraph_minisat_satcheck(mhgraph([[1], [1]]))
    assert not mhgraph_minisat_satcheck(mhgraph([[1], [1], [1]]))
    assert mhgraph_minisat_satcheck(mhgraph([[1, 2], [1, 2], [1, 2]]))
    assert not mhgraph_minisat_satcheck(mhgraph([[1, 2], [1, 2], [1, 2], [1, 2]]))
    assert not mhgraph_minisat_satcheck(mhgraph([[1, 2], [1, 2], [2, 3], [2, 3]]))


def test_mhgraph_from_cnf() -> None:
    with pytest.raises(ValueError):
        mhgraph_from_cnf(cnf([[Bool.TRUE]]))
    with pytest.raises(ValueError):
        mhgraph_from_cnf(cnf([[Bool.FALSE]]))
    with pytest.raises(ValueError):
        mhgraph_from_cnf(cnf([[1, -1]]))
    with pytest.raises(ValueError):
        mhgraph_from_cnf(cnf([[1, Bool.TRUE]]))
    with pytest.raises(ValueError):
        mhgraph_from_cnf(cnf([[1], [Bool.FALSE]]))

    assert mhgraph_from_cnf(cnf([[1]])) == mhgraph([[1]])
    assert mhgraph_from_cnf(cnf([[1, Bool.FALSE]])) == mhgraph([[1]])
    assert mhgraph_from_cnf(cnf([[1], [Bool.TRUE]])) == mhgraph([[1]])
    assert mhgraph_from_cnf(cnf([[1, 2]])) == mhgraph([[1, 2]])
    assert mhgraph_from_cnf(cnf([[-1, 2]])) == mhgraph([[1, 2]])
    assert mhgraph_from_cnf(cnf([[-1, -2]])) == mhgraph([[1, 2]])
    assert mhgraph_from_cnf(cnf([[1], [1, -2]])) == mhgraph([[1]])
    assert mhgraph_from_cnf(cnf([[1, 2], [1, -2]])) == mhgraph([[1, 2], [1, 2]])


@pytest.mark.parametrize("vertices_", [[1], [1, 2], [1, 2, 3]])
def test_is_oversaturated_only_above_two_to_the_size(vertices_: list[int]) -> None:
    most: int = 2 ** len(vertices_)
    assert is_oversaturated(mhgraph([vertices_] * (most - 1))) is None
    assert is_oversaturated(mhgraph([vertices_] * most)) is None
    assert is_oversaturated(mhgraph([vertices_] * (most + 1))) == hedge(vertices_)


def test_is_oversaturated_returns_the_first_such_hedge() -> None:
    mhg: MHGraph = mhgraph([[1, 2]] * 4 + [[2, 3]] * 5 + [[4]] * 3)
    assert is_oversaturated(mhg) == hedge([2, 3])


@given(small_mhgraphs)
def test_satcheckers_agree_with_brute_force_over_assignments(mhg: MHGraph) -> None:
    expected: bool = is_satisfiable(mhg)
    assert bool(mhgraph_pysat_satcheck(mhg)) == expected
    assert bool(mhgraph_bruteforce_satcheck(mhg)) == expected


SATCHECKERS: list[Callable[[MHGraph], MHGraphSatResult]] = [
    mhgraph_pysat_satcheck,
    mhgraph_bruteforce_satcheck,
    mhgraph_minisat_satcheck,
    mhgraph_disjoint_satcheck,
    partial(mhgraph_disjoint_satcheck, batch_size=3),
]


@pytest.mark.parametrize("satchecker", SATCHECKERS)
@settings(max_examples=max(10, settings().max_examples // 10))
@given(mhg=small_mhgraphs)
@example(mhg=mhgraph([[1, 2]]))
@example(mhg=mhgraph([[1], [1]]))
@example(mhg=mhgraph([[1], [1], [1]]))
def test_satcheck_results_carry_evidence(
    satchecker: Callable[[MHGraph], MHGraphSatResult], mhg: MHGraph
) -> None:
    result: MHGraphSatResult = satchecker(mhg)
    assert bool(result) == is_satisfiable(mhg)
    if isinstance(result, UnsatMHGraph):
        # The evidence is a Cnf on this very graph, and it has no satisfying assignment.
        assert result.unsat_cnf.cnf in set(cnfs_from_mhgraph(mhg))
        assert not bool(cnf_bruteforce_satcheck(result.unsat_cnf.cnf))
    if isinstance(result, OversaturatedMHGraph):
        assert result.hedge == is_oversaturated(mhg)
        assert not number_of_cnfs(mhg)


@pytest.mark.parametrize("satchecker", SATCHECKERS)
def test_satcheck_result_of_each_kind(
    satchecker: Callable[[MHGraph], MHGraphSatResult],
) -> None:
    assert satchecker(mhgraph([[1, 2]])) == SatMHGraph()
    unsat: MHGraphSatResult = satchecker(mhgraph([[1], [1]]))
    assert isinstance(unsat, UnsatMHGraph)
    assert not bool(unsat)
    assert unsat.unsat_cnf.cnf == cnf([[1], [-1]])
    oversaturated: MHGraphSatResult = satchecker(mhgraph([[1]] * 3))
    assert oversaturated == OversaturatedMHGraph(hedge([1]))
    assert not oversaturated


@given(small_mhgraphs)
def test_simplifying_keeps_satisfiability(mhg: MHGraph) -> None:
    simplified: bool | MHGraph = simplify_at_leaves_and_loops(mhg)
    if isinstance(simplified, bool):
        assert simplified == is_satisfiable(mhg)
    else:
        assert is_satisfiable(simplified) == is_satisfiable(mhg)
        # No leaves or loops remain.
        assert min(degree(v, simplified) for v in vertices(simplified)) >= 2
        assert min(map(len, simplified)) >= 2


@pytest.mark.parametrize(
    ("hedges", "expected"),
    [
        ([[1]], True),
        ([[1], [1]], False),
        ([[1, 2], [2, 3]], True),
        ([[1], [1, 2], [1, 3]], True),
        ([[1], [1, 2], [2, 3], [1, 3]], False),
        ([[1, 2]] * 2, mhgraph([[1, 2]] * 2)),
    ],
)
def test_simplify_at_leaves_and_loops(
    hedges: list[list[int]], expected: bool | MHGraph
) -> None:
    assert simplify_at_leaves_and_loops(mhgraph(hedges)) == expected


@given(st.from_type(MHGraph))
def test_has_double_loop(mhg: MHGraph) -> None:
    looped: Vertex | None = has_double_loop(mhg)
    if looped is None:
        assert all(len(h) > 1 or multiplicity == 1 for h, multiplicity in mhg.items())
    else:
        assert mhg[hedge([looped])] >= 2


@given(st.from_type(MHGraph), vertex_strategy, st.integers(min_value=2, max_value=4))
def test_has_double_loop_finds_added_loops(mhg: MHGraph, v: Vertex, loops: int) -> None:
    assert has_double_loop(mhgraph([*mhg.elements(), *[[v]] * loops])) is not None


@pytest.mark.parametrize(
    ("hedges", "expected"),
    [
        ([[1], [2, 3]], None),
        ([[1], [2]], None),
        ([[1, 2], [1, 2]], None),
        ([[1], [2], [2], [2, 3]], 2),
        ([[3], [3], [3]], 3),
    ],
)
def test_has_double_loop_examples(hedges: list[list[int]], expected: int | None) -> None:
    assert has_double_loop(mhgraph(hedges)) == expected


def test_simplify_at_loops() -> None:
    assert simplify_at_loops(mhgraph([[1]])) is True
    assert simplify_at_loops(mhgraph([[1], [1], [1, 2]])) is False
    # The loop fixes vertex 1, which leaves a loop at 2.
    assert simplify_at_loops(mhgraph([[1], [1, 2], [2, 3]])) == mhgraph([[2], [2, 3]])


@given(small_mhgraphs)
def test_cnfs_from_mhgraph_are_counted_and_supported(mhg: MHGraph) -> None:
    cnfs: list[Cnf] = list(cnfs_from_mhgraph(mhg, randomize=False))
    assert len(cnfs) == len(set(cnfs)) == number_of_cnfs(mhg)
    # No Cnf is supported on the MHGraph exactly when some HEdge occurs too often.
    offender: HEdge | None = is_oversaturated(mhg)
    assert bool(cnfs) == (offender is None)
    assert offender is None or not list(cnfs_from_hedge(offender, mhg[offender]))
    assert set(cnfs_from_mhgraph(mhg)) == set(cnfs)
    # Translating back gives the same MHGraph, unless the Cnf can be reduced.
    assert all(mhgraph_from_cnf(x) == mhg for x in cnfs if tauto_reduce(x) == x)


@given(mhg=small_mhgraphs, batch_size=st.none() | st.integers(1, 100))
def test_disjoint_satcheck_finds_the_first_unsat_cnf(
    mhg: MHGraph, batch_size: int | None
) -> None:
    result: MHGraphSatResult = mhgraph_disjoint_satcheck(mhg, batch_size=batch_size)
    unsat: Iterator[Cnf] = (
        x for x in cnfs_from_mhgraph(mhg, randomize=False) if not cnf_pysat_satcheck(x)
    )
    if isinstance(result, UnsatMHGraph):
        assert result.unsat_cnf.cnf == next(unsat)
    elif isinstance(result, SatMHGraph):
        assert next(unsat, None) is None


def test_disjoint_satcheck_keeps_large_vertex_names() -> None:
    big: int = 10**6
    result: MHGraphSatResult = mhgraph_disjoint_satcheck(mhgraph([[big], [big]]))
    assert isinstance(result, UnsatMHGraph)
    assert result.unsat_cnf.cnf == cnf([[big], [-big]])


@pytest.mark.parametrize("batch_size", [0, -1])
def test_disjoint_satcheck_refuses_an_empty_batch(batch_size: int) -> None:
    with pytest.raises(ValueError, match="batch_size"):
        mhgraph_disjoint_satcheck(mhgraph([[1]]), batch_size=batch_size)


def test_batch_size_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        mhgraph_disjoint_satcheck(mhgraph([[1]]), 1)  # ty: ignore[too-many-positional-arguments]


def test_randomize_is_keyword_only() -> None:
    triangle: MHGraph = mhgraph([[1, 2], [2, 3], [1, 3]])
    with pytest.raises(TypeError, match="positional argument"):
        cnfs_from_mhgraph(triangle, False)  # ty: ignore[too-many-positional-arguments]
    with pytest.raises(TypeError, match="positional argument"):
        mhgraph_bruteforce_satcheck(triangle, False)  # ty: ignore[too-many-positional-arguments]
    with pytest.raises(TypeError, match="positional argument"):
        mhgraph_pysat_satcheck(triangle, False)


K4: MHGraph = mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])


@pytest.mark.parametrize(
    ("clauses", "expected"),
    [
        ([[1, 2, 3], [1, 2, 4], [1, 3, 4], [2, 3, 4]], False),
        ([[1, 2, 3], [-1, 2, 4], [1, 3, 4], [2, 3, 4]], False),
        ([[1, 2, -3], [-1, -2, -4], [1, -3, 4], [2, 3, -4]], True),
        ([[-1, -2, -3], [-1, -2, -4], [-1, -3, -4], [-2, -3, -4]], False),
    ],
)
def test_is_hyperbolic(clauses: list[list[int]], expected: bool) -> None:
    assert is_hyperbolic(cnf(clauses)) == expected


@pytest.mark.parametrize(
    ("edges", "number"),
    [
        ([[1]], 2),
        ([[1, 2]], 4),
        ([[1, 2]] * 2, 2),
        ([[1, 2]] * 3, 4),
        ([[1, 2]] * 4, 1),
        ([[1, 2, 3]], 8),
        ([[1, 2, 3]] * 8, 1),
        ([[1, 2], [2, 3]], 8),
        ([[1, 2], [2, 3], [1, 3]], 8),
        (list(K4), 2**4 * 3**4),
    ],
)
def test_number_of_hyperbolic_cnfs(edges: list[list[int]], number: int) -> None:
    assert len(list(hyperbolic_cnfs_from_mhgraph(mhgraph(edges)))) == number


def test_unsatisfiable_cnfs_on_k4_are_hyperbolic() -> None:
    assert all(cnf_pysat_satcheck(x) or is_hyperbolic(x) for x in cnfs_from_mhgraph(K4))
    assert not mhgraph_hyperbolic_satcheck(K4)


@given(small_mhgraphs)
def test_mhgraph_hyperbolic_satcheck(g: MHGraph) -> None:
    # An unsatisfiable hyperbolic Cnf makes the graph unsatisfiable.
    assert mhgraph_hyperbolic_satcheck(g) or not is_satisfiable(g)
