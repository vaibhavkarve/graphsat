"""Functions for sat-checking Graphs, and MHGraphs; and translating between Cnfs and MHGraphs.

## Connection between Cnfs and MHGraphs

For every Cnf, we can construct an associated MHGraph by replacing all variables and
their negations by vertices of the same name.

## Satisfiability of a MHGraph

A MHGraph is satisfiable if it has at least one Cnf supported on it and every Cnf
supported on the MHGraph is also satisfiable.  This module implements three different
MHGraph sat-solvers:

1. mhgraph_bruteforce_satcheck: easiest to understand and reason about.
2. mhgraph_pysat_satcheck: faster.
3. mhgraph_disjoint_satcheck: joins all the Cnfs into one, and solves that.
4. mhgraph_minisat_satcheck: slowest.

Each of these returns evidence, not a bare bool. A satisfiable MHGraph gives a `SatMHGraph`,
which counts as true. An unsatisfiable one gives an `UnsatMHGraph`, which holds a Cnf on the
graph that no assignment satisfies, or an `OversaturatedMHGraph`, which holds the HEdge that
occurs too often for any Cnf to be supported on the graph. Both of these count as false, so a
result can be used directly in an `if` statement.

"""

import functools as ft
import itertools as it
import math
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import Literal, TypeAlias, cast

import more_itertools as mit
from loguru import logger
from normal_form.cnf import (
    FALSE_CNF,
    TRUE_CNF,
    Clause,
    Cnf,
    Lit,
    absolute_value,
    clause,
    cnf,
    lit,
    neg,
    tauto_reduce,
)
from normal_form.sat import (
    SatResult,
    UnsatCnf,
    cnf_bruteforce_satcheck,
    cnf_minisat_satcheck,
    cnf_pysat_satcheck,
)
from pysat.solvers import Minisat22
from tqdm import tqdm

from graphsat import graph
from graphsat.mhgraph import (
    HEdge,
    MHGraph,
    degree,
    graph_union,
    hedge,
    link,
    mhgraph,
    pick_min_degree_vertex,
    sphr,
    vertices,
)

# Functions for generating Cnfs from MHGraphs
# ===========================================


def lits_from_vertex(vertex: graph.Vertex) -> tuple[Lit, Lit]:
    """Return a Lit as well as its negation from a Vertex.

    Args:
        vertex: a Vertex.

    Returns:
        `vertex` and `neg(vertex)` after casting each to Lit.

    """
    positive_lit: Lit = lit(vertex)
    return positive_lit, neg(positive_lit)


def clauses_from_hedge(hedge: HEdge) -> tuple[Clause, ...]:
    r"""Return all Clauses supported on a HEdge.

    Args:
        hedge: a HEdge.

    Returns:
        An iterator of Clause consisting of the $2^{|\texttt{hedge}|}$ Clauses
        that are supported on `hedge`.

    """
    lits_positive_and_negative: Iterator[tuple[Lit, Lit]]
    lits_positive_and_negative = map(lits_from_vertex, hedge)

    lit_combinations: Iterator[tuple[Lit, ...]]
    lit_combinations = it.product(*lits_positive_and_negative)

    return tuple(map(clause, lit_combinations))


def cnfs_from_hedge(hedge: HEdge, multiplicity: int) -> Iterator[Cnf]:
    r"""Return all Cnfs supported on a HEdge with multiplicity.

    Args:
        hedge: a HEdge.
        multiplicity: an integer in the range
            $\{1, \ldots, 2^{|hedge|}\}$.

    Returns:
        An iterator of Cnf consisting of the $\binom{2^{|hedge|}}{multiplicity}$
        Cnfs supported on a HEdge `hedge` with multiplicity `multiplicity`.

    Edge case:
        Returns an empty iterator if `multiplicity` greater than $2^{|hedge|}$.

    Raises:
        ValueError: If `multiplicity` is less than 1.

    """
    clause_possibilities: tuple[Clause, ...]
    clause_possibilities = clauses_from_hedge(hedge)

    clause_tuples: Iterator[tuple[Clause, ...]]
    clause_tuples = it.combinations(clause_possibilities, r=multiplicity)

    return map(cnf, clause_tuples)


def cnfs_from_mhgraph(mhgraph_instance: MHGraph, *, randomize: bool = True) -> Iterator[Cnf]:
    r"""Return all Cnfs supported on a MHGraph.

    Args:
        mhgraph_instance: a MHGraph.
        randomize: if True (default) then return all cnfs in a
            shuffled order.

    Returns:
        An iterator of Cnf consisting of the
        $\displaystyle\prod_{hedge}\binom{2^{|hedge|}}{multiplicity}$ Cnfs supported
        on the MHGraph `mhgraph_instance`.

    Edge case:
        If `mhgraph_instance` is over-saturated (i.e. if it has a HEdge with multiplicity
        greater than $2^{|hedge|}$, then this function returns an empty iterator.
    """
    cnf_iterators: Iterator[Iterator[Cnf]]
    cnf_iterators = it.starmap(cnfs_from_hedge, mhgraph_instance.items())

    # Iterator[tuple[Cnf, ...]] <: Iterator[tuple[frozenset[Clause], ...]]
    cnf_tuples: Iterator[tuple[Cnf, ...]]
    cnf_tuples = it.product(*cnf_iterators)

    clause_frozensets: Iterator[frozenset[Clause]]
    clause_frozensets = it.starmap(frozenset.union, cnf_tuples)

    if not randomize:
        return map(cnf, clause_frozensets)

    return map(cnf, mit.random_permutation(clause_frozensets))


def number_of_cnfs(mhgraph_instance: MHGraph) -> int:
    """Return the number of Cnfs supported on a MHGraph.

    Returns `0` in case of over-saturated graphs.
    """
    return math.prod(math.comb(2 ** len(h), m) for h, m in mhgraph_instance.items())


# Function for generating MHGraphs from Cnfs
# ==========================================


def mhgraph_from_cnf(cnf_instance: Cnf) -> MHGraph:
    """Return the MHGraph that supports a given Cnf.

    This function first tautologically reduces the Cnf using `tauto_reduce()`.
    This ensures no self-loops or collapsed HEdges in the final MHGraph.

    Args:
        cnf_instance: a Cnf that does not tautologically reduce to
            `cnf([[Bool.TRUE]])` or `cnf([[Bool.FALSE]])`.

    Returns:
        The MHGraph that supports `cnf_instance`.

    Raises:
        ValueError: If `cnf_instance` is trivially `True` or trivially `False`
            after performing tautological reductions.

    """
    reduced_cnf: Cnf = tauto_reduce(cnf_instance)

    if reduced_cnf in {TRUE_CNF, FALSE_CNF}:
        raise ValueError("Cnf reduced to trivial True/False & has no supporting MHGraph.")

    # Literals are plain ints (or Bools), so absolute_value gives the Variable itself.
    cnf_with_abs_variables: list[frozenset[Lit]] = [
        frozenset({absolute_value(literal) for literal in clause_instance})
        for clause_instance in reduced_cnf
    ]
    for fset in cnf_with_abs_variables:
        assert all(isinstance(value, int) for value in fset)

    return mhgraph(cast(list[frozenset[int]], cnf_with_abs_variables))


# Function for simplifying MHGraphs before sat-solving
# ====================================================


def is_oversaturated(mhg: MHGraph) -> HEdge | None:
    r"""Return an HEdge that occurs too often for any Cnf to be supported on `mhg`.

    An HEdge of size $n$ supports only $2^n$ different Clauses, so it is oversaturated if
    its multiplicity is more than $2^n$.

    Args:
        mhg: a MHGraph.

    Returns:
        The first oversaturated HEdge of `mhg`, or `None` if there is none. An HEdge is never
        empty, so it is truthy, and the result can be used directly in an `if` statement.

    """
    return next((hedge for hedge, mult in mhg.items() if mult > 2 ** len(hedge)), None)


def simplify_at_leaves(mhg: MHGraph) -> bool | MHGraph:
    """If the graph contains a degree-one vertex, then remove that HEdge.

    This results in a graph that is equisatisfiable to the first.

    Edge cases:

        * if every HEdges is a leaf edge, then return True.

        * In the limit, the resulting mhgraph is guaranteed to have all vertices be
          degree >= 2.

    """
    leaf_vertex: graph.Vertex = pick_min_degree_vertex(mhg)
    if degree(leaf_vertex, mhg) > 1:
        return mhg
    sphr_: tuple[HEdge, ...] = sphr(mhg, leaf_vertex)
    if not sphr_:
        return True
    return mhgraph(sphr_)


def has_double_loop(mhg: MHGraph) -> graph.Vertex | None:
    """Return a vertex that supports two or more loops in mhg.

    If no such vertex exists, return None. A Vertex is a positive integer, so the result
    is truthy exactly when mhg has a double loop.

    """
    return next((v for v in vertices(mhg) if mhg.get(hedge([v]), 0) >= 2), None)


def supports_single_loop(mhg: MHGraph) -> bool | graph.Vertex:
    """Return a vertex that supports a loop in mhg.

    If no such vertex exists, return False.

    """
    loops: list[graph.Vertex]
    loops = [vertex for vertex in vertices(mhg) if hedge([vertex]) in mhg]
    logger.trace(f"{loops = }")
    return loops[0] if loops else False


@ft.cache
def simplify_at_loops(mhg: MHGraph) -> bool | MHGraph:
    """If the graph contains a self loop, then project away from vertex.

    This results in a graph that is equisatisfiable to the first.
    """
    double_loop_vertex: graph.Vertex | None = has_double_loop(mhg)
    if double_loop_vertex is not None:
        logger.trace(f"{mhg} simplified to False: double loop at {double_loop_vertex}.")
        return False

    vertex: bool | graph.Vertex = supports_single_loop(mhg)
    if not vertex:
        logger.trace(f"{mhg} has no loops")
        return mhg

    vertex = cast(graph.Vertex, vertex)
    logger.trace(f"{vertex = }")

    sphr_: tuple[HEdge, ...] = sphr(mhg, vertex)

    link_: tuple[HEdge, ...] = link(mhg, vertex)

    if not link_ and not sphr_:
        # iff mhg is isomorphic to a bunch of loops at the vertex.  But since we
        # already ruled out double loops (or higher), we can be sure that mhg has
        # only one loop.
        assert len(list(mhg.elements())) == 1
        logger.trace(f"{mhg} simplified to True")
        return True

    sphr_link: MHGraph = graph_union(sphr_, link_)
    logger.info(f"{mhg} simplified to {sphr_link}")
    return sphr_link


@logger.catch
def simplify_at_leaves_and_loops(mhg: MHGraph) -> bool | MHGraph:
    """Call both simplify_at_leaves() and simplify_at_loops().

    This resultant graph is always equisatisfiable to the input graph.

    """
    simplified: bool | MHGraph = simplify_at_leaves(mhg)
    if simplified == mhg:
        # Leaf simplification done. Try loop simplification.
        simplified = simplify_at_loops(mhg)
    if isinstance(simplified, bool) or simplified == mhg:
        # Reached a bool or a fixed point. No further simplification possible.
        return simplified
    return simplify_at_leaves_and_loops(simplified)


# Functions for Checking Satisfiability of MHGraphs
# =================================================


@dataclass(frozen=True, slots=True)
class SatMHGraph:
    """The result of sat-checking a satisfiable MHGraph. It counts as true.

    It holds no evidence, since a MHGraph is satisfiable only if every Cnf on it is.
    """

    def __bool__(self) -> Literal[True]:
        """Return `True`, since the MHGraph is satisfiable."""
        return True


@dataclass(frozen=True, slots=True)
class UnsatMHGraph:
    """The result of finding an unsatisfiable Cnf on a MHGraph. It counts as false.

    Attributes:
        unsat_cnf: a Cnf supported on the MHGraph that no assignment satisfies. Its
            `unsat_core()` method finds the Clauses that clash.
    """

    unsat_cnf: UnsatCnf

    def __bool__(self) -> Literal[False]:
        """Return `False`, since the MHGraph is unsatisfiable."""
        return False


@dataclass(frozen=True, slots=True)
class OversaturatedMHGraph:
    """The result of sat-checking an oversaturated MHGraph. It counts as false.

    No Cnf is supported on such a MHGraph (see `is_oversaturated`).

    Attributes:
        hedge: a HEdge that occurs more often than there are Clauses on it.
    """

    hedge: HEdge

    def __bool__(self) -> Literal[False]:
        """Return `False`, since the MHGraph is unsatisfiable."""
        return False


MHGraphSatResult: TypeAlias = SatMHGraph | UnsatMHGraph | OversaturatedMHGraph
"""What each function that sat-checks every Cnf on a MHGraph returns."""


def _first_unsat(results: Iterable[SatResult]) -> SatMHGraph | UnsatMHGraph:
    """Stop at the first unsatisfiable Cnf, and keep it as evidence.

    Args:
        results: the results of sat-checking the Cnfs on a MHGraph, which is not
            oversaturated.

    Returns:
        An `UnsatMHGraph` for the first `UnsatCnf`, or `SatMHGraph` if there is none.
    """
    return next(
        (UnsatMHGraph(result) for result in results if isinstance(result, UnsatCnf)),
        SatMHGraph(),
    )


def _satcheck(
    mhgraph_instance: MHGraph,
    cnf_satcheck: Callable[[Cnf], SatResult],
    cnfs: Iterable[Cnf],
) -> MHGraphSatResult:
    """Sat-check a MHGraph, given a Cnf satchecker and the Cnfs supported on the MHGraph.

    Args:
        mhgraph_instance: a MHGraph.
        cnf_satcheck: the function that sat-checks one Cnf.
        cnfs: the Cnfs supported on `mhgraph_instance`. It is not read if the MHGraph
            is oversaturated.

    Returns:
        The evidence for whether `mhgraph_instance` is satisfiable.
    """
    oversaturated: HEdge | None = is_oversaturated(mhgraph_instance)
    if oversaturated is not None:
        return OversaturatedMHGraph(oversaturated)
    return _first_unsat(map(cnf_satcheck, cnfs))


def mhgraph_bruteforce_satcheck(
    mhgraph_instance: MHGraph, *, randomize: bool = True
) -> MHGraphSatResult:
    """Use brute-force to check satisfiability of a MHGraph.

    Note:
        Brute-forcing is the most sub-optimal strategy
        possible. Do not use this function on large MHGraphs. (Anything
        more than 6 Vertices or 6 HEdges is large.)

    Args:
        mhgraph_instance: a MHGraph.
        randomize: if True (default) then generate all cnfs in
            a shuffled order. This changes which unsatisfiable Cnf is found.

    Returns:
        A `SatMHGraph` (true) if `mhgraph_instance` is satisfiable. Else an
        `UnsatMHGraph` or an `OversaturatedMHGraph` (both false).

    """
    return _satcheck(
        mhgraph_instance,
        cnf_bruteforce_satcheck,
        cnfs_from_mhgraph(mhgraph_instance, randomize=randomize),
    )


@ft.cache
def mhgraph_pysat_satcheck(
    mhgraph_instance: MHGraph, *, randomize: bool = True
) -> MHGraphSatResult:
    """Use the `pysat` library's Minisat22 solver to check satisfiability of a MHGraph.

    Args:
        mhgraph_instance: a MHGraph.
        randomize: if True (default) then generate all cnfs in a shuffled order. This
            changes which unsatisfiable Cnf is found.

    Returns:
        A `SatMHGraph` (true) if `mhgraph_instance` is satisfiable. Else an
        `UnsatMHGraph` or an `OversaturatedMHGraph` (both false).

    Edge case:
        * If `mhgraph_instance` is over-saturated, then the number of Cnfs on it is zero,
          and this function immediately returns an `OversaturatedMHGraph`.
    """
    progress_bar: tqdm[Cnf] = tqdm(
        cnfs_from_mhgraph(mhgraph_instance, randomize=randomize),
        desc="pysat()",
        total=number_of_cnfs(mhgraph_instance),
        leave=False,
    )
    return _satcheck(mhgraph_instance, cnf_pysat_satcheck, progress_bar)


_IntCnf: TypeAlias = tuple[tuple[int, ...], ...]
"""The Clauses of a Cnf as plain ints, the form that PySAT solves."""


def _satisfiable_together(cnfs: Sequence[_IntCnf], num_vertices: int) -> bool:
    """Whether Cnfs are all satisfiable, found by solving one big Cnf.

    Each Cnf gets Variables of its own: those of the Cnf at index `i` are moved up by
    `i * num_vertices`. So the big Cnf is satisfiable exactly if every one of `cnfs` is.

    Args:
        cnfs: the Clauses of each Cnf, on Variables `1` to `num_vertices`.
        num_vertices: the largest Variable that the Cnfs use.

    Returns:
        Whether the big Cnf is satisfiable.
    """
    with Minisat22() as solver:
        for index, clauses in enumerate(cnfs):
            shift: int = index * num_vertices
            solver.append_formula(
                [lit + shift if lit > 0 else lit - shift for lit in clause_instance]
                for clause_instance in clauses
            )
        return solver.solve()


def _first_unsat_of(cnfs: Sequence[_IntCnf], num_vertices: int) -> _IntCnf:
    """Find the first unsatisfiable Cnf among `cnfs`, by solving halves of the list.

    Args:
        cnfs: the Clauses of each Cnf. At least one of them is unsatisfiable.
        num_vertices: the largest Variable that the Cnfs use.

    Returns:
        The Clauses of the first unsatisfiable Cnf.
    """
    while len(cnfs) > 1:
        half: int = len(cnfs) // 2
        first: Sequence[_IntCnf] = cnfs[:half]
        cnfs = cnfs[half:] if _satisfiable_together(first, num_vertices) else first
    return cnfs[0]


def mhgraph_disjoint_satcheck(
    mhgraph_instance: MHGraph, *, batch_size: int | None = None
) -> MHGraphSatResult:
    """Sat-check a MHGraph by solving its Cnfs together, as one big Cnf.

    Each Cnf on the MHGraph is translated to Variables that no other Cnf uses, and the
    big Cnf has the Clauses of all of them. It is satisfiable exactly if every Cnf on the
    MHGraph is. PySAT's Minisat22 solver solves it.

    Args:
        mhgraph_instance: a MHGraph.
        batch_size: how many Cnfs to join into each big Cnf. `None` (default) joins all
            of them into one, which has `number_of_cnfs(mhgraph_instance)` times as many
            Clauses as the MHGraph has HEdges. A small number, such as 64, uses much less
            memory, and can stop at the first unsatisfiable batch.

    Returns:
        A `SatMHGraph` (true) if `mhgraph_instance` is satisfiable. Else an
        `UnsatMHGraph` or an `OversaturatedMHGraph` (both false). The `UnsatMHGraph`
        holds the first unsatisfiable Cnf, in the order of
        `cnfs_from_mhgraph(mhgraph_instance, randomize=False)`.

    Raises:
        ValueError: If `batch_size` is less than 1.

    """
    if batch_size is not None and batch_size < 1:
        raise ValueError("batch_size should be at least 1.")
    oversaturated: HEdge | None = is_oversaturated(mhgraph_instance)
    if oversaturated is not None:
        return OversaturatedMHGraph(oversaturated)

    # Number the vertices 1 to n, so that the big Cnf skips no Variables.
    names: list[graph.Vertex] = sorted(vertices(mhgraph_instance))
    numbers: dict[int, int] = {name: number for number, name in enumerate(names, start=1)}
    # The same Cnfs as `cnfs_from_mhgraph` makes, in the same order, but as plain ints.
    choices: list[Iterator[_IntCnf]] = [
        it.combinations(
            it.product(*((numbers[v], -numbers[v]) for v in edge)),
            multiplicity,
        )
        for edge, multiplicity in mhgraph_instance.items()
    ]
    cnfs: Iterator[_IntCnf]
    cnfs = (tuple(it.chain.from_iterable(choice)) for choice in it.product(*choices))

    for batch in mit.chunked(cnfs, batch_size):
        if not _satisfiable_together(batch, len(names)):
            unsat: Cnf = cnf(
                [names[x - 1] if x > 0 else -names[-x - 1] for x in clause_instance]
                for clause_instance in _first_unsat_of(batch, len(names))
            )
            return _first_unsat([cnf_pysat_satcheck(unsat)])
    return SatMHGraph()


def is_hyperbolic(cnf_instance: Cnf) -> bool:
    """Return True if every Variable occurs positively about as often as negatively.

    The two numbers may differ by at most one.
    """
    signs: Counter[Lit] = Counter()
    for literal in it.chain.from_iterable(cnf_instance):
        signs[absolute_value(literal)] += 1 if literal > 0 else -1
    return all(abs(difference) <= 1 for difference in signs.values())


def hyperbolic_cnfs_from_mhgraph(mhgraph_instance: MHGraph) -> Iterator[Cnf]:
    """Return the Cnfs supported on a MHGraph that are hyperbolic (see `is_hyperbolic`).

    These are the Cnfs that are most likely to be unsatisfiable.
    """
    return filter(is_hyperbolic, cnfs_from_mhgraph(mhgraph_instance))


def mhgraph_hyperbolic_satcheck(mhgraph_instance: MHGraph) -> bool:
    """Use the `pysat` library to check only the hyperbolic Cnfs of a MHGraph.

    Args:
        mhgraph_instance: a MHGraph.

    Returns:
        `False` if some hyperbolic Cnf is unsatisfiable. Then the MHGraph is unsatisfiable. If
        this returns `True`, then the MHGraph may still have another unsatisfiable Cnf.

    """
    return all(map(cnf_pysat_satcheck, hyperbolic_cnfs_from_mhgraph(mhgraph_instance)))


def mhgraph_minisat_satcheck(mhgraph_instance: MHGraph) -> MHGraphSatResult:
    """Use the `subprocess` library to launch `minisat.c` and sat-check a MHGraph.

    Args:
        mhgraph_instance: a MHGraph.

    Returns:
        A `SatMHGraph` (true) if `mhgraph_instance` is satisfiable. Else an
        `UnsatMHGraph` or an `OversaturatedMHGraph` (both false).

    """
    return _satcheck(
        mhgraph_instance, cnf_minisat_satcheck, cnfs_from_mhgraph(mhgraph_instance)
    )


if __name__ == "__main__":
    logger.info(
        "mhgraph_pysat_satcheck() finds all Cnfs supported on a MHGraph\n"
        + " " * 61
        + "and then sat-checks them using the pysat satchecker."
    )
    logger.info(">>> mhgraph_pysat_satcheck()(mhgraph([[1, 2], [2, 3]]))")
    logger.success(mhgraph_pysat_satcheck(mhgraph([[1, 2], [2, 3]])))
    logger.info("True output indicates that this MHGraph only supports satisfiable Cnfs.")
    logger.info("\n")
    logger.info("Given a Cnf we can also ask for its supporting MHGraph.")
    logger.info(">>> mhgraph_from_cnf(cnf([[1, -2], [2, 3, 4], [1, 2]]))")
    logger.success(mhgraph_from_cnf(cnf([[1, -2], [2, 3, 4], [1, 2]])))
