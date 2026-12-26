from collections.abc import Iterator

import pytest
from hypothesis import given
from normal_form.cnf import Cnf, cnf
from normal_form.prop import cnf_and_cnf
from normal_form.sat import cnf_pysat_satcheck

from graphsat import mhgraph, translation
from graphsat.graph import Vertex, vertex
from graphsat.graph_collapse import Grouping
from graphsat.graph_rewrite import (
    DecomposeResult,
    DoubleLoop,
    EntangledUnsat,
    NeitherPart,
    OversaturatedSphere,
    UnsatPartition,
    UnsatProof,
    compute_all_two_partitions_of_link,
    decompose,
    decompose_at_vertex,
    decompose_pair,
    get_head_and_cnfs,
    local_rewrite,
    satcheck_entangled,
    satcheck_independent,
    satcheck_partition,
    square,
)
from graphsat.mhgraph import HEdge, MHGraph, degree, graph_union, hedge, link, sphr
from graphsat.translation import (
    OversaturatedMHGraph,
    SatMHGraph,
    cnfs_from_mhgraph,
    is_oversaturated,
    mhgraph_from_cnf,
)
from tests.conftest import is_satisfiable, small_mhgraphs


def check_proof(g: MHGraph, proof: UnsatProof) -> None:
    """Fail unless `proof` shows, step by step, that `g` is unsatisfiable."""
    assert not bool(proof)
    assert not is_satisfiable(g)
    simplified: bool | MHGraph = translation.simplify_at_leaves_and_loops(g)
    if isinstance(proof, DoubleLoop):
        assert simplified is False
        assert proof.graph == g
        looped: MHGraph
        at: Vertex
        looped, at = proof.find()
        assert looped.get(hedge([at]), 0) >= 2
        assert not is_satisfiable(looped)
        return
    assert proof.graph == simplified
    assert degree(proof.vertex, proof.graph) > 1
    rest: tuple[HEdge, ...] = sphr(proof.graph, proof.vertex)
    if isinstance(proof, OversaturatedSphere):
        assert proof.hedge in rest
        assert rest.count(proof.hedge) > 2 ** len(proof.hedge)
        return
    assert sorted(map(str, [*proof.hyp1, *proof.hyp2])) == sorted(
        map(str, link(proof.graph, proof.vertex))
    )
    if isinstance(proof.reason, EntangledUnsat):
        cnfs: tuple[Cnf, Cnf, Cnf] = (
            proof.reason.sphr_cnf,
            proof.reason.hyp1_cnf,
            proof.reason.hyp2_cnf,
        )
        assert tuple(map(mhgraph_from_cnf, cnfs)) == tuple(
            map(mhgraph.mhgraph, (rest, proof.hyp1, proof.hyp2))
        )
        assert not cnf_pysat_satcheck(cnf_and_cnf(cnfs[0], cnfs[1]))
        assert not cnf_pysat_satcheck(cnf_and_cnf(cnfs[0], cnfs[2]))
        return
    for part, why in ((proof.hyp1, proof.reason.first), (proof.hyp2, proof.reason.second)):
        if isinstance(why, OversaturatedMHGraph):
            assert is_oversaturated(mhgraph.mhgraph(part)) is not None
        else:
            check_proof(
                graph_union(rest, part) if rest else mhgraph.mhgraph(part),
                why,
            )


@given(small_mhgraphs)
def test_decompose_proves_that_a_graph_is_unsatisfiable(mhg: MHGraph) -> None:
    decompose.cache_clear()
    result: DecomposeResult = decompose(mhg)
    if not isinstance(result, SatMHGraph):
        check_proof(mhg, result)


@pytest.mark.parametrize(
    "hedges",
    [
        [[1], [1]],
        # Removing the loop at 1 leaves two loops at 2.
        [[1], [1, 2], [1, 2]],
        [[1, 2]] * 4,
        # K4.
        [[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]],
        # Butterfly.
        [[1, 2], [1, 3], [2, 3], [2, 4], [2, 5], [4, 5]],
        # An oversaturated sphere.
        [[2, 3]] * 5 + [[1, v] for v in (2, 3, 4, 5)] * 2,
        # One part of a split is oversaturated.
        [[1, 2]] * 5 + [[1, 3], [2, 3]],
        # A star with many copies of one HEdge.
        [[1, 2, 3]] * 9,
    ],
)
def test_proofs_of_well_known_graphs(hedges: list[list[int]]) -> None:
    g: MHGraph = mhgraph.mhgraph(hedges)
    result: DecomposeResult = decompose(g)
    assert not isinstance(result, SatMHGraph)
    check_proof(g, result)


def test_the_kind_of_proof() -> None:
    looped: DecomposeResult = decompose(mhgraph.mhgraph([[1], [1, 2], [1, 2]]))
    assert isinstance(looped, DoubleLoop)
    # Removing the loop at 1 leaves two loops at 2.
    assert looped.find() == (mhgraph.mhgraph([[2], [2]]), vertex(2))
    oversaturated: MHGraph = mhgraph.mhgraph([[2, 3]] * 5 + [[1, v] for v in (2, 3, 4, 5)] * 2)
    assert decompose(oversaturated) == OversaturatedSphere(
        oversaturated, vertex(1), hedge([2, 3])
    )
    assert isinstance(
        decompose_at_vertex(mhgraph.mhgraph([[1, 2]] * 4), vertex(1)), UnsatPartition
    )


def test_the_parts_of_a_pair() -> None:
    loop: list[HEdge] = [hedge([1])]
    double_loop: list[HEdge] = loop * 2
    assert decompose_pair((loop, double_loop)) == SatMHGraph()
    assert decompose_pair((double_loop, loop)) == SatMHGraph()
    why: DoubleLoop = DoubleLoop(mhgraph.mhgraph(double_loop))
    assert decompose_pair((double_loop, double_loop)) == NeitherPart(why, why)
    assert satcheck_independent(
        mhgraph.mhgraph(double_loop), mhgraph.mhgraph(double_loop)
    ) == NeitherPart(why, why)


def test_decompose() -> None:
    assert decompose(mhgraph.mhgraph([[1]]))
    assert not decompose(mhgraph.mhgraph([[1]] * 2))
    assert not decompose(mhgraph.mhgraph([[1]] * 3))

    assert decompose(mhgraph.mhgraph([[1, 2]] * 1))
    assert decompose(mhgraph.mhgraph([[1, 2]] * 2))
    assert decompose(mhgraph.mhgraph([[1, 2]] * 3))
    assert not decompose(mhgraph.mhgraph([[1, 2]] * 4))
    assert not decompose(mhgraph.mhgraph([[1, 2]] * 5))
    assert not decompose(mhgraph.mhgraph([[1, 2]] * 6))

    # K4-e is sat
    assert decompose(mhgraph.mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4]]))
    # K4 is unsat.
    assert not decompose(mhgraph.mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]]))
    # Butterfly is unsat
    assert not decompose(mhgraph.mhgraph([[1, 2], [1, 3], [2, 3], [2, 4], [2, 5], [4, 5]]))
    # Bowtie is unsat
    assert not decompose(
        mhgraph.mhgraph([[1, 2], [1, 3], [2, 3], [2, 4], [4, 5], [4, 6], [5, 6]])
    )
    # 3-Book is unsat
    assert not decompose(
        mhgraph.mhgraph([[1, 2], [1, 3], [2, 3], [1, 4], [2, 4], [1, 5], [2, 5]])
    )

    assert not decompose(mhgraph.mhgraph([[1, 2], [1, 2], [1, 2], [1, 3], [2, 3]]))
    assert not decompose(mhgraph.mhgraph([[1, 2], [1, 2], [2, 3], [2, 3]]))
    assert not decompose(mhgraph.mhgraph([[1, 2], [1, 2], [2, 3], [2, 4], [3, 4]]))
    assert not decompose(mhgraph.mhgraph([[1, 2], [1, 2], [1, 3], [1, 4], [2, 3], [2, 4]]))


@given(small_mhgraphs)
def test_decompose_agrees_with_brute_force(mhg: MHGraph) -> None:
    decompose.cache_clear()
    assert bool(decompose(mhg)) == is_satisfiable(mhg)


@given(small_mhgraphs)
def test_hyperbolic_decompose_never_misses_a_satisfiable_graph(mhg: MHGraph) -> None:
    # It checks only some partitions, so it can say "satisfiable" by mistake, but never
    # the opposite.
    if is_satisfiable(mhg):
        assert decompose(mhg, hyperbolic_only=True)


def test_decompose_at_a_vertex_of_every_hedge() -> None:
    # Every HEdge contains the vertex of highest degree, so its sphere is empty.
    assert decompose(mhgraph.mhgraph([[1, 2, 3], [1, 2, 4], [1, 3, 4]]))


def test_decompose_with_an_oversaturated_sphere() -> None:
    # Five HEdges on (2, 3), away from vertex 1, which has the highest degree.
    assert not decompose(mhgraph.mhgraph([[2, 3]] * 5 + [[1, v] for v in (2, 3, 4, 5)] * 2))


def test_get_head_and_cnfs() -> None:
    head: list[Cnf]
    cnfs: Iterator[Cnf]
    head, cnfs = get_head_and_cnfs((hedge([1, 2]),))
    every: list[Cnf] = list(cnfs)
    assert head == every[:1]
    assert set(every) == set(cnfs_from_mhgraph(mhgraph.mhgraph([[1, 2]])))


def test_satcheck_entangled() -> None:
    a: Cnf = cnf([[1]])
    not_a: Cnf = cnf([[-1]])
    assert satcheck_entangled(iter([a]), iter([a]), [not_a])
    assert satcheck_entangled(iter([a]), iter([not_a]), [a])
    assert satcheck_entangled(iter([a]), iter([not_a]), [a, not_a]) == EntangledUnsat(
        a, not_a, not_a
    )


@pytest.mark.parametrize(
    ("sphr", "hyp1", "hyp2", "expected"),
    [
        ([[2, 3]], [[2]] * 3, [[3]] * 3, False),  # Both parts are over-saturated.
        ([[2, 3]], [[2]] * 3, [[3]], True),  # Only the other part counts.
        ([[2, 3]] * 3, [[2]] * 3, [[3]], False),
        ([[2, 3]], [[3]], [[2]] * 3, True),
        ([[2, 3]] * 3, [[3]], [[2]] * 3, False),
        ([[2, 3]], [[2]], [[3]], True),  # One part is satisfiable on its own.
        # Neither part is satisfiable on its own, so the shared sphere decides.
        ([[2, 3]] * 2, [[2]], [[3]], True),
        ([[2, 3]] * 3, [[2]], [[2]], False),
    ],
)
def test_satcheck_partition(
    sphr: list[list[int]], hyp1: list[list[int]], hyp2: list[list[int]], expected: bool
) -> None:
    parts: tuple[list[HEdge], list[HEdge]] = (list(map(hedge, hyp1)), list(map(hedge, hyp2)))
    whole: MHGraph = mhgraph.mhgraph([*sphr, *([1, *h] for h in [*hyp1, *hyp2])])
    assert bool(satcheck_partition(whole, tuple(map(hedge, sphr)), parts)) == expected


def test_two_partitions_of_link() -> None:
    star: MHGraph = mhgraph.mhgraph([[1, 2], [1, 3], [1, 4], [2, 3]])
    partitions: list[tuple[list[HEdge], list[HEdge]]]
    partitions = list(compute_all_two_partitions_of_link(star, vertex(1)))
    assert len(partitions) == 3
    assert all(
        {*part1, *part2} == {hedge([2]), hedge([3]), hedge([4])} for part1, part2 in partitions
    )


def test_two_partitions_of_a_link_with_one_hedge() -> None:
    leaf: MHGraph = mhgraph.mhgraph([[1, 2]])
    with pytest.raises(AssertionError, match="Simplify graph"):
        compute_all_two_partitions_of_link(leaf, vertex(1))
    partitions: Iterator[object] = compute_all_two_partitions_of_link(
        leaf, vertex(1), guarantee_nonempty=False
    )
    assert not list(partitions)


def test_local_rewrite(capsys: pytest.CaptureFixture[str]) -> None:
    # Smoothing: (1, 2) and (1, 3) rewrite to (2, 3). The vertex 999 stands for the rest.
    rewritten: Grouping = local_rewrite(mhgraph.mhgraph([[1, 2], [1, 3]]))
    smooth: MHGraph = mhgraph.mhgraph([[2, 3], [999]])
    assert rewritten == {smooth: "Complete"}
    assert capsys.readouterr().out == f"{{'Complete': [{smooth}]}}\n"

    assert local_rewrite(mhgraph.mhgraph([[1, 2], [1, 3]]), print_full=True) == rewritten
    assert "Complete" in capsys.readouterr().out


def test_local_rewrite_reports_incomplete_groups(capsys: pytest.CaptureFixture[str]) -> None:
    local_rewrite(mhgraph.mhgraph([[1, 2], [1, 3], [1, 2, 3]]))
    partial: MHGraph = mhgraph.mhgraph([[2, 3], [2, 3], [999]])
    assert f"'Incomplete': [{partial}]" in capsys.readouterr().out


def test_square() -> None:
    assert square(1, 2, 3, 4, 5) == mhgraph.mhgraph(
        [[1, 2, 5], [2, 3, 5], [3, 4, 5], [4, 1, 5]]
    )


def test_bool_options_are_keyword_only() -> None:
    edge: MHGraph = mhgraph.mhgraph([[1, 2]])
    with pytest.raises(TypeError, match="positional argument"):
        decompose(edge, True)
    with pytest.raises(TypeError, match="positional argument"):
        local_rewrite(edge, vertex(1), True)  # ty: ignore[too-many-positional-arguments]
