"""Searches for one MHGraph inside another, and for isomorphisms between MHGraphs.

The maps between graphs, and the brute-force search for them, come from
[multihypergraph](https://vaibhavkarve.github.io/multihypergraph/morphisms/). A `Morphism` is a
dictionary from the Vertices of one MHGraph to the Vertices of another.
"""

from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import TypeAlias, TypeVar

import more_itertools as mit
from loguru import logger
from multihypergraph.morphisms import Morphism, subgraphs, translate_graph

from graphsat.mhgraph import MHGraph, mhgraph


def graph_image(translation: Mapping[int, int], mhg: MHGraph) -> MHGraph:
    """Return the image of a MHGraph under an injective map of its Vertices.

    Args:
        translation: where each Vertex goes, such as a `Morphism`.
        mhg: the MHGraph to be translated.

    Returns:
        A MHGraph formed by mapping the Vertices of `mhg` using `translation`, while
        keeping the adjacency of Vertices of `mhg` intact.
    """
    return mhgraph(translate_graph(mhg, translation))


# Higher (MH)Graph Operations
# ===========================


def is_immediate_subgraph(mhg1: MHGraph, mhg2: MHGraph) -> bool:
    """Check if the domain MHGraph is an immediate-subgraph of the codomain.

    We say that the domain MHGraph is an `immediate subgraph` of the codomain MHGraph if
    every HEdge in the domain MHGraph (with multiplicity `m`) is in the codomain MHGraph
    with multiplicity no less than `m`.

    Args:
        mhg1: the domain MHGraph.
        mhg2: the codomain MHGraph.

    Returns:
        `True` if every HEdge of `mhg1` with multiplicity `m` is a HEdge of
        `mhg2` with multiplicity no less than `m`, else return `False`.

    """
    return mhg1 <= mhg2


def subgraph_search(
    mhg1: MHGraph, mhg2: MHGraph, *, return_all: bool
) -> tuple[bool, None | Morphism[int] | Iterator[Morphism[int]]]:
    """Brute-force subgraph search algorithm extended to MHGraphs.

    `mhg1` is a `subgraph` of `mhg2` if there is a Morphism from `mhg1` to `mhg2` such that
    every HEdge of `mhg1` maps to a unique HEdge of `mhg2`, also accounting for
    multiplicities. See `multihypergraph.morphisms.subgraphs`.

    Args:
        mhg1: the domain mhgraph.
        mhg2: the codomain mhgraph.
        return_all: if False return only one witness Morphism, else
            return an iterator of all witnesses.

    Returns:
        If `mhg1` is not a subgraph of `mhg2`, then return `(False, None)`.
        If it is a subgraph and `return_all` is False, then return
        `(True, first_morphism_found)`.
        If it is a subgraph and `return_all` is True, then return
        `(True, iterator_of_all_morphisms_found)`.

    """
    # HEdges of each size must be at least as many in the codomain. This rules out most
    # pairs without trying a single map.
    heuristics: dict[str, Callable[[MHGraph], int]]
    heuristics = {
        "# edges-no-mul": lambda mhg: len([h for h in mhg.keys() if len(h) == 2]),
        "# hedges-no-mul": lambda mhg: len([h for h in mhg.keys() if len(h) == 3]),
    }
    if not all(value(mhg1) <= value(mhg2) for value in heuristics.values()):
        return (False, None)

    found: Iterator[Morphism[int]] = subgraphs(mhg1, mhg2)
    first_morph: list[Morphism[int]]
    first_morph, found = mit.spy(found)

    if not first_morph:
        return (False, None)
    if return_all:
        return (True, found)
    return (True, mit.one(first_morph))


def isomorphism_search(
    mhg1: MHGraph, mhg2: MHGraph, *, return_all: bool = False
) -> tuple[bool, None | Morphism[int] | Iterator[Morphism[int]]]:
    """Brute-force isomorphism-search algorithm extended to MHGraphs.

    Use `subgraph_search()` twice to check if `mhg1` is isomorphic to
    `mhg2`. A domain MHGraph and codomain MHGraph are `isomorphic` to each other if
    each is a subgraph of the other.

    Args:
        mhg1: the domain mhgraph.
        mhg2: the codomain mhgraph.
        return_all: if False (default), then return only one witness
            isomorphism else return all.

    Returns:
        If `mhg1` is indeed isomorphic to `mhg2`, and if `return_all` is
        False, then return a `(True, m)`, where `m` is an isomorphism.
        If `return_all` is True, then return `(True, iterator_of_morphisms)`.
        If `mhg1` is not isomorphic to `mhg2`, then return `(False, None)`.

    """
    is_subgraph: bool
    is_subgraph, _ = subgraph_search(mhg1=mhg2, mhg2=mhg1, return_all=False)
    if not is_subgraph:
        return False, None
    return subgraph_search(mhg1, mhg2, return_all=return_all)


Elem = TypeVar("Elem")


def unique_upto_equiv(
    iterable: Iterable[Elem], equiv: Callable[[Elem, Elem], bool]
) -> Iterator[Elem]:
    """Remove elements of iterable that are equivalent to previous elements.

    Args:
        iterable: an iterable of any type (we call this type
            Elem).
        equiv: an equivalence relation on type Elem.

    Returns:
        An iterator without duplicates (under the equivalence relation).

    Complexity:
        The outer loop traverses at most `n` elements. The inner loop traverses:
        0 + 1 + 2 + ... + (n-1) = n(n-1)/2 element at most. Hence, total traversed
        elements = n + n(n-1)/2 = n(n+1)/2 ~ O(n^2).

    Usage:
        This can be called on a iterable of MHGraphs with `equiv=isomorphism_search`.

    Note:
        * This function might behave unpredictably if `equiv` is not an equivalence relation.
        * This function calls more_itertools.unique_everseen on iterable before processing
          it.  This removes any duplicates that can be identified by reflexivity.

    """
    seen: list[Elem] = []
    for element in mit.unique_everseen(iterable):
        equiv_to_seen: Iterator[bool]
        equiv_to_seen = (equiv(element, seen_element) for seen_element in seen)
        if not any(equiv_to_seen):
            seen.append(element)
            yield element


Invariant: TypeAlias = tuple[tuple[tuple[int, int], ...], ...]
"""For each Vertex, the size and multiplicity of every HEdge at it, all sorted."""


def isomorphism_invariant(mhg: MHGraph) -> Invariant:
    """Return a summary of a MHGraph that does not depend on the names of its Vertices.

    Isomorphic MHGraphs have equal invariants, so two MHGraphs with different invariants are
    not isomorphic. The converse does not hold. It is much cheaper than a search for an
    isomorphism.
    """
    incident: defaultdict[int, list[tuple[int, int]]] = defaultdict(list)
    for hedge, multiplicity in mhg.items():
        for vertex in hedge:
            incident[vertex].append((len(hedge), multiplicity))
    return tuple(sorted(tuple(sorted(pairs)) for pairs in incident.values()))


def group_by_invariant(mhgraphs: Iterable[MHGraph]) -> list[list[MHGraph]]:
    """Split MHGraphs into groups with the same `isomorphism_invariant`.

    Isomorphic MHGraphs always land in the same group. So each group can be searched for
    isomorphic copies on its own, such as in a separate process.
    """
    return list(mit.map_reduce(mhgraphs, keyfunc=isomorphism_invariant).values())


def unique_upto_isom(mhgraph_iterable: Iterable[MHGraph]) -> Iterator[MHGraph]:
    """Remove isomorphic duplicates of MHGraphs from the iterable.

    Each MHGraph is compared only with the earlier ones that have the same
    `isomorphism_invariant`.
    """

    def is_isomorphic(mhg1: MHGraph, mhg2: MHGraph) -> bool:
        return isomorphism_search(mhg1, mhg2, return_all=False)[0]

    seen: defaultdict[Invariant, list[MHGraph]] = defaultdict(list)
    for g in mhgraph_iterable:
        similar: list[MHGraph] = seen[isomorphism_invariant(g)]
        if g not in similar and not any(is_isomorphic(g, other) for other in similar):
            similar.append(g)
            yield g


if __name__ == "__main__":
    logger.info("We can perform an isomophism search as follows:")
    logger.info(
        ">>> isomorphism_search(mhgraph([[1, 2, 3], [1, 2]]), mhgraph([[3, 2, 4], [2, 4]]))"
    )
    logger.info(isomorphism_search(mhgraph([[1, 2, 3], [1, 2]]), mhgraph([[3, 2, 4], [2, 4]])))
    logger.info(
        ">>> isomorphism_search(mhgraph([[1, 2, 3], [1, 2]]), "
        "mhgraph([[3, 2, 4], [2, 4]]),return_all=True)"
    )
    logger.info(
        isomorphism_search(
            mhgraph([[1, 2, 3], [1, 2]]), mhgraph([[3, 2, 4], [2, 4]]), return_all=True
        )
    )
