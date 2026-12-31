"""Minimal, saturated and witness-saturated unsatisfiable MHGraphs.

A MHGraph is unsatisfiable if some Cnf supported on it is unsatisfiable. It is

- *minimally unsatisfiable* if, besides, deleting any one of its HEdges leaves a
  satisfiable MHGraph. A HEdge of multiplicity 3 counts as three HEdges.
- *saturated* if it is minimally unsatisfiable, and adding a Vertex to any one of its
  HEdges gives a satisfiable MHGraph. The Vertex is one that the MHGraph has and the HEdge
  doesn't.

A new Vertex would be in no other HEdge, so its Clause could always be made true. So
allowing new Vertices too would not change which MHGraphs are saturated.

A MHGraph is *witness-saturated* if some Cnf on it is saturated. That Cnf is the witness. A
saturated MHGraph is witness-saturated, since every unsatisfiable Cnf on it is saturated. A
witness-saturated MHGraph need not be saturated.

`is_minimally_unsat` and `is_saturated` are the MHGraph forms of the functions of the
same names in `normal_form.sat`, which check one Cnf.

A MHGraph can have far too many Cnfs to check one at a time. So these functions ask a SAT
solver to pick the Clauses of an unsatisfiable Cnf on the MHGraph, if there is one. Before
that, they rule out MHGraphs with cheap tests.

An oversaturated MHGraph has no Cnf on it, and is none of the three. With one HEdge fewer,
it still has all the Clauses on some HEdge, which clash.
"""

import itertools as it
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from typing import TypeAlias

from pysat.card import CardEnc, EncType
from pysat.formula import CNFPlus
from pysat.solvers import Minisat22

from graphsat.graph import Vertex
from graphsat.mhgraph import HEdge, MHGraph, hedge, mhgraph, vertices
from graphsat.translation import is_oversaturated

_Selectors: TypeAlias = dict[HEdge, list[int]]
"""For each HEdge, one solver variable for each Clause on it.

A Clause is named by the values that make it false: the Clause at index `i` is false
exactly if the bits of `i` are the values of the HEdge's vertices.
"""


@dataclass(frozen=True, slots=True)
class _ClauseChoice:
    """The start of a SAT problem whose solutions choose the Clauses of a Cnf on a MHGraph.

    An assignment to the MHGraph's vertices is an `int` with one bit for each of them.

    Attributes:
        order: the vertices, where `order[i]` has bit `i` of an assignment.
        selectors: the variable that says whether each Clause is chosen.
        top: the largest variable used so far.
    """

    order: list[Vertex]
    selectors: _Selectors
    top: int

    def index(self, assignment: int, hedge_instance: HEdge) -> int:
        """The index of the Clause on `hedge_instance` that `assignment` makes false."""
        return sum(
            (assignment >> self.order.index(vertex) & 1) << bit
            for bit, vertex in enumerate(sorted(hedge_instance))
        )

    def falsified(self) -> list[list[int]]:
        """For each assignment, the variables of the Clauses that it makes false."""
        return [
            [chosen[self.index(a, e)] for e, chosen in self.selectors.items()]
            for a in range(2 ** len(self.order))
        ]


def _clause_choice(mhg: MHGraph) -> _ClauseChoice:
    """Give a variable to each Clause on each HEdge of `mhg`."""
    selectors: _Selectors = {}
    top: int = 0
    for hedge_instance in mhg:
        size: int = 2 ** len(hedge_instance)
        selectors[hedge_instance] = list(range(top + 1, top + size + 1))
        top += size
    return _ClauseChoice(sorted(vertices(mhg)), selectors, top)


def _fix_signs(choice: _ClauseChoice) -> Iterator[list[int]]:
    """Clauses that skip Cnfs that differ only by negating variables.

    Negating a variable throughout a Cnf keeps it on the same MHGraph, and changes neither
    whether it is satisfiable nor whether it is saturated. Take the HEdges in turn, and for
    each one the vertices that no earlier HEdge has. Negating those, we can require that
    one of the chosen Clauses on the HEdge is false only if they are all false.
    """
    seen: set[Vertex] = set()
    for hedge_instance, chosen in choice.selectors.items():
        new_bits: int = sum(
            1 << bit for bit, vertex in enumerate(sorted(hedge_instance)) if vertex not in seen
        )
        seen.update(hedge_instance)
        yield [variable for i, variable in enumerate(chosen) if not i & new_bits]


def _has_unsat_cnf(mhg: MHGraph) -> bool:
    """Whether some Cnf on a MHGraph, which is not oversaturated, is unsatisfiable.

    The solver chooses at most as many Clauses on each HEdge as its multiplicity, so that
    every assignment makes a chosen Clause false. Any further Clauses that make up the
    multiplicity leave the Cnf unsatisfiable.
    """
    choice: _ClauseChoice = _clause_choice(mhg)
    top: int = choice.top
    with Minisat22(bootstrap_with=choice.falsified()) as solver:
        solver.append_formula(_fix_signs(choice))
        for hedge_instance, chosen in choice.selectors.items():
            if mhg[hedge_instance] < len(chosen):
                at_most: CNFPlus = CardEnc.atmost(
                    chosen, bound=mhg[hedge_instance], top_id=top, encoding=EncType.seqcounter
                )
                solver.append_formula(at_most.clauses)
                top = max(top, at_most.nv)
        return solver.solve()


def _exactly(choice: _ClauseChoice, mhg: MHGraph) -> Iterator[list[int]]:
    """Clauses that choose exactly as many Clauses on each HEdge as its multiplicity."""
    top: int = choice.top
    for hedge_instance, chosen in choice.selectors.items():
        exactly: CNFPlus = CardEnc.equals(
            chosen, bound=mhg[hedge_instance], top_id=top, encoding=EncType.seqcounter
        )
        yield from exactly.clauses
        top = max(top, exactly.nv)


def _witnesses(choice: _ClauseChoice, once: list[int]) -> Iterator[list[int]]:
    """Clauses that make the chosen Cnf saturated, if it is unsatisfiable.

    An unsatisfiable Cnf is saturated exactly if, for each Clause `c` of it and each
    Variable `v` that `c` lacks, both values of `v` are taken by assignments that make `c`
    false and every other Clause true. Lengthening `c` by a literal of `v` then gives a Cnf
    that one of the two satisfies. If `c` has all the Variables, there must be one
    assignment that makes `c` alone false, or `c` could be deleted.

    Args:
        choice: the variables that choose the Clauses.
        once: for each assignment, a variable that is allowed to be true only if the
            assignment makes exactly one chosen Clause false.

    Yields:
        The clauses of the SAT problem.
    """
    falsified: list[list[int]] = choice.falsified()
    for used, chosen in zip(once, falsified, strict=True):
        for first, second in it.combinations(chosen, 2):
            yield [-used, -first, -second]
    for position, (hedge_instance, chosen) in enumerate(choice.selectors.items()):
        missing: list[int] = [
            bit for bit, v in enumerate(choice.order) if v not in hedge_instance
        ]
        falsifying: dict[int, list[int]] = {selector: [] for selector in chosen}
        for a, clauses in enumerate(falsified):
            falsifying[clauses[position]].append(a)
        for selector, alone in falsifying.items():
            if not missing:
                yield [-selector, *(once[a] for a in alone)]
            for bit, value in it.product(missing, (0, 1)):
                yield [-selector, *(once[a] for a in alone if a >> bit & 1 == value)]


def _has_saturated_cnf(mhg: MHGraph) -> bool:
    """Whether some Cnf on a MHGraph, which is not oversaturated, is saturated."""
    choice: _ClauseChoice = _clause_choice(mhg)
    exactly: list[list[int]] = list(_exactly(choice, mhg))
    top: int = max([choice.top, *map(abs, it.chain.from_iterable(exactly))])
    once: list[int] = list(range(top + 1, top + 1 + 2 ** len(choice.order)))
    with Minisat22(bootstrap_with=choice.falsified()) as solver:
        solver.append_formula(_fix_signs(choice))
        solver.append_formula(exactly)
        solver.append_formula(_witnesses(choice, once))
        return solver.solve()


def _weight_below_one(mhg: MHGraph) -> bool:
    """Whether the weight of a MHGraph, the sum of `2 ** -len(e)` over its HEdges, is < 1.

    A Clause on a HEdge `e` is false for a share `2 ** -len(e)` of all assignments. So if
    the weight is below 1, some assignment satisfies every Clause of every Cnf on the
    MHGraph.
    """
    largest: int = max(map(len, mhg))
    return sum(m * 2 ** (largest - len(e)) for e, m in mhg.items()) < 2**largest


def _is_satisfiable(mhg: MHGraph) -> bool:
    """Whether every Cnf on `mhg`, which is not oversaturated, is satisfiable."""
    return _weight_below_one(mhg) or not _has_unsat_cnf(mhg)


def _could_be_minimal(mhg: MHGraph) -> bool:
    """Cheap tests that every minimally unsatisfiable Cnf passes, on the MHGraph of it.

    Such a Cnf has more Clauses than variables (Tarsi's lemma), and no variable that is in
    only one Clause. It is also unsatisfiable, so the weight of its MHGraph is at least 1.
    """
    degrees: Counter[Vertex] = Counter(it.chain.from_iterable(mhg.elements()))
    return (
        is_oversaturated(mhg) is None
        and not _weight_below_one(mhg)
        and len(list(mhg.elements())) > len(degrees)
        and min(degrees.values()) > 1
    )


def _without_one(mhg: MHGraph, deleted: HEdge) -> list[HEdge]:
    """The HEdges of `mhg`, each as often as it occurs, less one copy of `deleted`."""
    copies: list[HEdge] = list(mhg.elements())
    copies.remove(deleted)
    return copies


def deletions(mhg: MHGraph) -> Iterator[MHGraph]:
    """The MHGraphs that deleting one HEdge of `mhg` can give.

    Args:
        mhg: a MHGraph with at least two HEdges, counted with their multiplicities.

    Yields:
        One MHGraph for each distinct HEdge of `mhg`.
    """
    for deleted in mhg:
        yield mhgraph(_without_one(mhg, deleted))


def enlargements(mhg: MHGraph) -> Iterator[MHGraph]:
    """The MHGraphs that adding a Vertex of `mhg` to one of its HEdges can give.

    Args:
        mhg: a MHGraph.

    Yields:
        One MHGraph for each distinct HEdge of `mhg` and each Vertex of `mhg` that the
        HEdge doesn't have. Some of them can be the same as others.
    """
    for shorter in mhg:
        for added in sorted(vertices(mhg) - set(shorter)):
            yield mhgraph([*_without_one(mhg, shorter), hedge([*shorter, added])])


def is_minimally_unsat(mhg: MHGraph) -> bool:
    """Whether a MHGraph is minimally unsatisfiable.

    Args:
        mhg: a MHGraph.

    Returns:
        `True` if `mhg` is unsatisfiable, and deleting any one of its HEdges leaves a
        satisfiable MHGraph.
    """
    if not _could_be_minimal(mhg):
        return False
    # An unsatisfiable MHGraph has at least two HEdges, so no deletion is empty. No
    # deletion is oversaturated, as `mhg` isn't.
    return not _is_satisfiable(mhg) and all(map(_is_satisfiable, deletions(mhg)))


def is_saturated(mhg: MHGraph) -> bool:
    """Whether a MHGraph is saturated: unsatisfiable, with no HEdge that can grow.

    Args:
        mhg: a MHGraph.

    Returns:
        `True` if `mhg` is unsatisfiable, and adding a Vertex to any one of its HEdges
        gives a satisfiable MHGraph.
    """
    # An enlargement of a minimally unsatisfiable MHGraph is never oversaturated: that
    # would take a HEdge that already has every Clause on it, next to another HEdge.
    return is_minimally_unsat(mhg) and all(map(_is_satisfiable, enlargements(mhg)))


def is_witness_saturated(mhg: MHGraph) -> bool:
    """Whether some Cnf on a MHGraph is saturated.

    One SAT call searches for the witness, instead of listing the Cnfs on `mhg`.

    Args:
        mhg: a MHGraph.

    Returns:
        `True` if there is a saturated Cnf on `mhg`.
    """
    # A saturated Cnf is minimally unsatisfiable, so it passes the same cheap tests.
    return _could_be_minimal(mhg) and _has_saturated_cnf(mhg)
