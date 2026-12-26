"""An implementation of the Local graph rewriting algorithm.

[`decompose`][graphsat.graph_rewrite.decompose] returns evidence, not a bare bool. A
satisfiable MHGraph gives a `SatMHGraph`, which counts as true. An unsatisfiable one gives a
proof, which counts as false. A proof is one of:

- a `DoubleLoop`: removing leaves and loops leaves two loops at one vertex (its `find()`
  method says which),
- an `OversaturatedSphere`: the HEdges away from the splitting vertex are oversaturated,
- an `UnsatPartition`: one way of splitting the link at a vertex gives no satisfiable graph.
  Its `reason` is either an `EntangledUnsat` (three Cnfs that clash) or a `NeitherPart`
  (a proof for each of the two parts).
"""

# Imports from standard library.
import functools as ft
import itertools as it
from collections import defaultdict
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import Literal, TypeAlias, cast

# Imports from third-paty modules.
import more_itertools as mit
from loguru import logger

# Importing because single-dispatch does not do well with imported
# types.
from normal_form import cnf, prop, sat

# Imports from local modules.
import graphsat.graph_collapse as gcol
import graphsat.mhgraph as mhg
import graphsat.operations as op
from graphsat import graph, translation
from graphsat.mhgraph import HEdge, MHGraph, mhgraph
from graphsat.translation import OversaturatedMHGraph, SatMHGraph

# Proofs that a MHGraph is unsatisfiable
# ======================================


@dataclass(frozen=True, slots=True)
class DoubleLoop:
    """Removing leaves and loops leaves two loops at one vertex. It counts as false.

    No assignment satisfies two loops at one vertex.

    Attributes:
        graph: the MHGraph from which leaves and loops were removed.
    """

    graph: MHGraph

    def __bool__(self) -> Literal[False]:
        """Return `False`, since the MHGraph is unsatisfiable."""
        return False

    def find(self) -> "tuple[MHGraph, graph.Vertex]":
        """Remove leaves and loops again, until a double loop shows up.

        [`decompose`][graphsat.graph_rewrite.decompose] leaves this work to be done only when
        you ask, so that it costs no time otherwise.

        Returns:
            The simpler MHGraph, which is satisfiable exactly if `graph` is, and its vertex
            with at least two loops.
        """
        simpler: MHGraph = self.graph
        # Only a double loop gives False, so each step before it gives another MHGraph.
        while (vertex := translation.has_double_loop(simpler)) is None:
            step: bool | MHGraph = translation.simplify_at_leaves(simpler)
            if step == simpler:
                step = translation.simplify_at_loops(simpler)
            simpler = cast(MHGraph, step)
        return simpler, vertex


@dataclass(frozen=True, slots=True)
class OversaturatedSphere:
    """The HEdges away from a vertex are oversaturated. It counts as false.

    Attributes:
        graph: the MHGraph that was split.
        vertex: the vertex at which it was split.
        hedge: a HEdge without `vertex` that occurs more often than there are Clauses on it.
    """

    graph: MHGraph
    vertex: graph.Vertex
    hedge: HEdge

    def __bool__(self) -> Literal[False]:
        """Return `False`, since the MHGraph is unsatisfiable."""
        return False


@dataclass(frozen=True, slots=True)
class EntangledUnsat:
    """Cnfs on the sphere and on both parts of a link that clash. It counts as false.

    Neither `sphr_cnf ∧ hyp1_cnf` nor `sphr_cnf ∧ hyp2_cnf` is satisfiable.

    Attributes:
        sphr_cnf: a Cnf on the HEdges away from the splitting vertex.
        hyp1_cnf: a Cnf on the first part of the link.
        hyp2_cnf: a Cnf on the second part of the link.
    """

    sphr_cnf: cnf.Cnf
    hyp1_cnf: cnf.Cnf
    hyp2_cnf: cnf.Cnf

    def __bool__(self) -> Literal[False]:
        """Return `False`, since the Cnfs clash."""
        return False


@dataclass(frozen=True, slots=True)
class NeitherPart:
    """Neither of two parts gives a satisfiable MHGraph. It counts as false.

    Each attribute says why one part fails, when taken together with the HEdges away from the
    splitting vertex (if there are any). It is an `OversaturatedMHGraph` if the part alone has
    too many copies of a HEdge, and else the proof that
    [`decompose`][graphsat.graph_rewrite.decompose] returns.

    Attributes:
        first: why the first part fails.
        second: why the second part fails.
    """

    first: "UnsatProof | OversaturatedMHGraph"
    second: "UnsatProof | OversaturatedMHGraph"

    def __bool__(self) -> Literal[False]:
        """Return `False`, since neither part is satisfiable."""
        return False


@dataclass(frozen=True, slots=True)
class UnsatPartition:
    """A way of splitting the link at a vertex that gives no satisfiable MHGraph.

    One such partition shows that `graph` is unsatisfiable. It counts as false.

    Attributes:
        graph: the MHGraph that was split.
        vertex: the vertex at which it was split.
        hyp1: the first part of the link.
        hyp2: the second part of the link.
        reason: why this partition has no satisfiable MHGraph.
    """

    graph: MHGraph
    vertex: graph.Vertex
    hyp1: tuple[HEdge, ...]
    hyp2: tuple[HEdge, ...]
    reason: EntangledUnsat | NeitherPart

    def __bool__(self) -> Literal[False]:
        """Return `False`, since the MHGraph is unsatisfiable."""
        return False


UnsatProof: TypeAlias = DoubleLoop | OversaturatedSphere | UnsatPartition
"""Why [`decompose`][graphsat.graph_rewrite.decompose] found a MHGraph unsatisfiable."""

DecomposeResult: TypeAlias = SatMHGraph | UnsatProof
"""What [`decompose`][graphsat.graph_rewrite.decompose] returns."""

# Decomposition
# =============


def get_head_and_cnfs(
    list_hedges: tuple[mhg.HEdge, ...],
) -> tuple[list[cnf.Cnf], Iterator[cnf.Cnf]]:
    """Return first and all Cnfs supported on a list of HEdges."""
    cnfs: Iterator[cnf.Cnf]
    cnfs = translation.cnfs_from_mhgraph(mhg.mhgraph(list_hedges))
    return mit.spy(cnfs)


def decompose_pair(
    hyp1_hyp2: tuple[list[mhg.HEdge], list[mhg.HEdge]],
) -> SatMHGraph | NeitherPart:
    """Check whether either part is satisfiable.

    Returns:
        A `SatMHGraph` (true) if either part is satisfiable, else a `NeitherPart` (false).
    """
    hyp1: list[mhg.HEdge]
    hyp2: list[mhg.HEdge]
    hyp1, hyp2 = hyp1_hyp2
    return satcheck_independent(mhg.mhgraph(hyp1), mhg.mhgraph(hyp2))


def satcheck_independent(sphr_hyp1: MHGraph, sphr_hyp2: MHGraph) -> SatMHGraph | NeitherPart:
    """Satcheck as if the pieces are independent.

    This is a heuristic check.  The entangled version is SAT if this
    function returns a true value.

    Returns:
        A `SatMHGraph` (true) if either MHGraph is satisfiable, else a `NeitherPart` (false)
        with the proof for each.
    """
    logger.trace(f"Start heuristic for {sphr_hyp1} ∨ {sphr_hyp2}")
    first: DecomposeResult = decompose(sphr_hyp1)
    if isinstance(first, SatMHGraph):
        return first
    second: DecomposeResult = decompose(sphr_hyp2)
    if isinstance(second, SatMHGraph):
        return second
    return NeitherPart(first, second)


def satcheck_entangled(
    cnfs_sphr: Iterator[cnf.Cnf], cnfs_hyp1: Iterator[cnf.Cnf], cnfs_hyp2: list[cnf.Cnf]
) -> SatMHGraph | EntangledUnsat:
    """Satcheck entangled decomposition terms.

    Check that ∀xₛ ∈ cnfs_sphr, ∀xₕ₁ ∈ cnfs_hyp1 and ∀xₕ₂ ∈
    cnfs_hyp2 we have (xₛ ∧ xₕ₁) ∼ ⊤ *or* (xₛ ∧ xₕ₂) ∼ ⊤.

    Returns:
        A `SatMHGraph` (true) if this holds. Else an `EntangledUnsat` (false) with the first
        `xₛ`, `xₕ₁` and `xₕ₂` found for which it fails.
    """
    for x_sph, x_hyp1 in it.product(cnfs_sphr, cnfs_hyp1):
        x_sph_hyp1: cnf.Cnf = prop.cnf_and_cnf(x_sph, x_hyp1)

        if not sat.cnf_pysat_satcheck(x_sph_hyp1):
            for x_hyp2 in cnfs_hyp2:
                x_sph_hyp2: cnf.Cnf = prop.cnf_and_cnf(x_sph, x_hyp2)
                if not sat.cnf_pysat_satcheck(x_sph_hyp2):
                    return EntangledUnsat(x_sph, x_hyp1, x_hyp2)
    return SatMHGraph()


def compute_all_two_partitions_of_link(
    mhg_: MHGraph, vertex: graph.Vertex, *, guarantee_nonempty: bool = True
) -> Iterator[tuple[list[mhg.HEdge], list[mhg.HEdge]]]:
    """Compute the link and then all nonempty 2-paritions of the link."""
    link: tuple[mhg.HEdge, ...] = mhg.link(mhg_, vertex)
    logger.trace(f"{link = }")

    # because link = [] iff mhg_ only has loops incident at vertex.
    assert link, "Link should be nonempty."

    if guarantee_nonempty:
        # because user is expected to simplify at all degree 1 vertices.
        assert len(link) > 1, (
            "Simplify graph using "
            " `translation.simplify_at_leaves_and_loops` or"
            " set the guarantee_nonempty flag to False."
        )

    # All 2-partitions of the link. Guaranteed to be a nonempty iter if
    # guarantee_nonempty is set to True (default).
    return cast(Iterator[tuple[list[mhg.HEdge], list[mhg.HEdge]]], mit.set_partitions(link, 2))


def local_rewrite(
    mhg_: MHGraph, vertex: graph.Vertex = graph.vertex(1), *, print_full: bool = False
) -> gcol.Grouping:
    """Rewrite under the assumption that the graph is only partially known.

    This function will perform a local rewrite at vertex while only affecting
    edges incident on that vertex. It will assume that `mhg_` only represents a
    part of the full graph.

    The result is a dict of Cnfs grouped by their MHGraphs. Since some of
    these Cnf-sets are completely covered by a single MHGraph, wherever
    possible, we replace entire sets of Cnfs with smaller MHGraphs that are
    created in the rewrite.

    If `print_full` is True then print the full table, else (default) print
    only the column headers and complete/incomplete.
    """
    extra_hedge: mhg.HEdge = mhg.hedge([999])

    sphr: set[mhg.HEdge] = set(mhg.sphr(mhg_, vertex))
    sphr = sphr | {extra_hedge}
    logger.trace(f"            sphr = {sphr - {extra_hedge}}")
    sphr_mhg_: mhg.MHGraph = mhg.mhgraph(sphr)

    two_partitions: Iterator[tuple[list[mhg.HEdge], list[mhg.HEdge]]]
    two_partitions = compute_all_two_partitions_of_link(mhg_, vertex)

    rewritten_cnfs: set[cnf.Cnf] = set()
    for hyp1, hyp2 in two_partitions:
        hyp1_hyp2: set[cnf.Cnf] = op.graph_or(mhgraph(hyp1), mhgraph(hyp2))
        sphr_hyp: set[cnf.Cnf] = op.graph_and(sphr_mhg_, hyp1_hyp2)

        rewritten_cnfs |= sphr_hyp

    grouping: gcol.Grouping = gcol.create_grouping(set(rewritten_cnfs))

    if not print_full:
        grouping_new: defaultdict[str, list[MHGraph | gcol.TF_Graph]] = defaultdict(list)
        for k, v in grouping.items():
            if v == "Complete":
                grouping_new["Complete"].append(k)
            else:
                grouping_new["Incomplete"].append(k)
        print(dict(grouping_new))
    else:
        print("\n", gcol.grouping_table(grouping))
    return grouping


def satcheck_partition(
    mhg_: mhg.MHGraph,
    sphr: Sequence[mhg.HEdge],
    hyp1_hyp2: tuple[list[HEdge], list[HEdge]],
) -> SatMHGraph | EntangledUnsat | NeitherPart:
    """Check whether the partition term is satisfiable.

    Returns:
        A `SatMHGraph` (true) if it is, else an `EntangledUnsat` or a `NeitherPart` (false).
    """
    hyp1: list[HEdge]
    hyp2: list[HEdge]
    hyp1, hyp2 = hyp1_hyp2

    hyp1_oversaturated: HEdge | None = translation.is_oversaturated(mhg.mhgraph(hyp1))
    hyp2_oversaturated: HEdge | None = translation.is_oversaturated(mhg.mhgraph(hyp2))

    if hyp1_oversaturated and hyp2_oversaturated:
        logger.trace(
            f"{hyp1 = } and {hyp2 = } are over-saturated at {hyp1_oversaturated} "
            f"and {hyp2_oversaturated}."
        )
        return NeitherPart(
            OversaturatedMHGraph(hyp1_oversaturated),
            OversaturatedMHGraph(hyp2_oversaturated),
        )

    sphr_union_hyp1: MHGraph = mhg.graph_union(sphr, tuple(hyp1))
    sphr_union_hyp2: MHGraph = mhg.graph_union(sphr, tuple(hyp2))

    if hyp1_oversaturated:
        logger.trace(f"{hyp1 = } is over-saturated at {hyp1_oversaturated}.")
        result2: DecomposeResult = decompose(sphr_union_hyp2)
        if isinstance(result2, SatMHGraph):
            return result2
        return NeitherPart(OversaturatedMHGraph(hyp1_oversaturated), result2)

    if hyp2_oversaturated:
        logger.trace(f"{hyp2 = } is over-saturated at {hyp2_oversaturated}.")
        result1: DecomposeResult = decompose(sphr_union_hyp1)
        if isinstance(result1, SatMHGraph):
            return result1
        return NeitherPart(result1, OversaturatedMHGraph(hyp2_oversaturated))

    # Perform heuristic check
    independent: SatMHGraph | NeitherPart
    independent = satcheck_independent(sphr_union_hyp1, sphr_union_hyp2)
    if isinstance(independent, SatMHGraph):
        logger.trace(
            f"{sphr_union_hyp1} ∨ {sphr_union_hyp2} is SAT, determined by heuristic check."
        )
        return independent

    cnfs_hyp1: Iterator[cnf.Cnf] = translation.cnfs_from_mhgraph(mhg.mhgraph(hyp1))
    cnfs_hyp2: Iterator[cnf.Cnf] = translation.cnfs_from_mhgraph(mhg.mhgraph(hyp2))
    cnfs_sphr: Iterator[cnf.Cnf] = translation.cnfs_from_mhgraph(mhg.mhgraph(sphr))

    entangled: SatMHGraph | EntangledUnsat
    entangled = satcheck_entangled(cnfs_sphr, cnfs_hyp1, list(cnfs_hyp2))
    if not entangled:
        logger.trace(f"{mhg_} is UNSAT, determined by satcheck_entangled()")
    return entangled


def decompose_at_vertex(
    mhg_: MHGraph, vertex: graph.Vertex, *, hyperbolic_only: bool = False
) -> SatMHGraph | OversaturatedSphere | UnsatPartition:
    """Decompose mhg at a specified vertex.

    Returns:
        A `SatMHGraph` (true) if every partition of the link gives a satisfiable MHGraph. Else
        an `OversaturatedSphere` or the first `UnsatPartition` (both false).
    """
    # sphr is empty iff every HEdge of mhg is incident on vertex.
    sphr: tuple[mhg.HEdge, ...] = mhg.sphr(mhg_, vertex)
    logger.trace(f"       {sphr = }")

    two_partitions: Iterator[tuple[list[HEdge], list[HEdge]]]
    two_partitions = compute_all_two_partitions_of_link(mhg_, vertex)

    if hyperbolic_only:
        # Filter out only maximally hyperbolic two_partitions.
        two_partitions = filter(
            lambda parts: abs(len(parts[0]) - len(parts[1])) <= 1, two_partitions
        )

    check: Callable[
        [tuple[list[HEdge], list[HEdge]]], SatMHGraph | EntangledUnsat | NeitherPart
    ]
    if not sphr:
        # iff every HEdge of mhg is incident on vertex.
        # i.e. if mhg is a star-graph around the vertex.
        check = decompose_pair
    else:
        sphr_oversaturated: HEdge | None = translation.is_oversaturated(mhg.mhgraph(sphr))
        if sphr_oversaturated:
            logger.trace(f"{sphr = } is over-saturated at {sphr_oversaturated}.")
            return OversaturatedSphere(mhg_, vertex, sphr_oversaturated)
        check = ft.partial(satcheck_partition, mhg_, sphr)

    # Conjunction over all partitions.  hyp1 and hyp2 guaranteed to be
    # nonempty.
    for hyp1, hyp2 in two_partitions:
        reason: SatMHGraph | EntangledUnsat | NeitherPart = check((hyp1, hyp2))
        if not isinstance(reason, SatMHGraph):
            return UnsatPartition(mhg_, vertex, tuple(hyp1), tuple(hyp2), reason)

    logger.trace(f"{mhg_} is SAT")
    return SatMHGraph()


@ft.lru_cache(maxsize=1024)
def decompose(mhg_: MHGraph, *, hyperbolic_only: bool = False) -> DecomposeResult:
    """Decompose using entangled graph-rewrite terms at max-degree vertex.

    We decompose and then reduce using `satcheck_entangled()` before returning
    the result.

    Args:
        mhg_: a MHGraph.
        hyperbolic_only: check only the partitions of each link into parts of nearly the same
            size. An unsatisfiable MHGraph may then be reported as satisfiable, but not the
            other way around. It applies to the first split only.

    Returns:
        A `SatMHGraph` (true) if `mhg_` is satisfiable, else an `UnsatProof` (false).
    """
    mhg_simp: bool | MHGraph = translation.simplify_at_leaves_and_loops(mhg_)
    if isinstance(mhg_simp, bool):
        # mhg either a) has two or more loops at a vertex, or b) is
        # isomorphic to a single-loop graph or c) has only leaf edges.
        logger.trace(
            f"{mhg_} is {'SAT' if mhg_simp else 'UNSAT'},"
            " determined by simplifying at leaves and loops."
        )
        return SatMHGraph() if mhg_simp else DoubleLoop(mhg_)

    mhg_ = mhg_simp
    # mhg_ now has no loops.
    assert all(len(hedge) > 1 for hedge in mhg_.keys()), (
        "simplify_at_leaves_and_loops() failed to simplify all loops."
    )
    # mhg_ now has no leaves.
    assert all(mhg.degree(v, mhg_) > 1 for v in mhg.vertices(mhg_)), (
        "simplify_at_leaves_and_loops() failed to simplify all leaves."
    )

    vert: graph.Vertex = mhg.pick_max_degree_vertex(mhg_)
    logger.trace("")
    logger.trace(f"                {mhg_ = }")
    logger.trace(f"                {vert = }")

    return decompose_at_vertex(mhg_, vert, hyperbolic_only=hyperbolic_only)


def square(a: int, b: int, c: int, d: int, x: int) -> mhg.MHGraph:
    """Create a square of four hedges of size 3."""
    return mhg.mhgraph([[a, b, x], [b, c, x], [c, d, x], [d, a, x]])


if __name__ == "__main__":
    import sys
    from time import time

    logger.remove()
    logger.add(sys.stdout, level=0)
    time0: float = time()
    # (124 ∧ 134 ∧ 135 ∧ 152)
    G: MHGraph = mhg.mhgraph([[1, 2, 4], [1, 3, 4], [1, 3, 5], [1, 2, 5]])
    lrw: gcol.Grouping = local_rewrite(G, graph.vertex(1), print_full=False)
    print()
    print(gcol.grouping_table(lrw))
    logger.info(f"Total time taken = {round(time() - time0, 2)}s")
