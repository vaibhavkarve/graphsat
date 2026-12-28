"""Functions for finding criminals: small unsatisfiable graphs.

A search starts from a list of [suspects][graphsat.suspects].

1. [`find_criminals`][graphsat.criminals.find_criminals] keeps the suspects that are
   unsatisfiable and have no known criminal as a subgraph.
2. [`reduce_criminals`][graphsat.criminals.reduce_criminals] makes them smaller with the
   reduction rules of `graphsat.operations`.
"""

import multiprocessing as mp
from collections.abc import Collection, Iterable, Iterator
from multiprocessing.pool import Pool
from typing import Literal, NamedTuple, TypeAlias, cast

import more_itertools as mit
from loguru import logger
from tqdm import tqdm

from graphsat.graph_rewrite import decompose
from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.morphism import (
    Morphism,
    group_by_invariant,
    subgraph_search,
    unique_upto_isom,
)
from graphsat.operations import make_tree
from graphsat.translation import is_oversaturated

Status: TypeAlias = Literal["no-cnf", "unsat-subgraph", "sat", "criminal"]

KNOWN_CRIMINALS: tuple[MHGraph, ...] = (
    mhgraph([[1], [1]]),
    mhgraph([[1], [1, 2], [2]]),
    mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]]),
)
"""The criminals that every search starts from.

A graph that contains one of them is not a new criminal.
"""


class UnsatSubgraph(NamedTuple):
    """A known criminal that is a subgraph of a suspect, and where it is.

    The `morphism` maps the vertices of the `criminal` to vertices of the suspect.
    """

    criminal: MHGraph
    morphism: Morphism


def silence_rewrites() -> None:
    """Stop logging every step of a rewrite."""
    for module in ("graph_rewrite", "morphism", "translation"):
        logger.disable(f"graphsat.{module}")


def worker_pool() -> Pool:
    """Return a pool of processes that don't log every step of a rewrite."""
    # A new process may get its arguments by pickling, which the logger itself does not allow.
    return mp.Pool(initializer=silence_rewrites)


def has_unsat_subgraph(suspect: MHGraph, criminals: Iterable[MHGraph]) -> UnsatSubgraph | None:
    """Find a criminal that is a subgraph of the suspect.

    Returns:
        The first such criminal, with a Morphism that shows where it is in the suspect. Return
        `None` if none of the criminals is a subgraph. Only `None` is falsy, so the result also
        works as a condition.
    """
    for criminal in criminals:
        # With return_all=False, a subgraph comes with a single Morphism.
        morphism: Morphism[int] | None = cast(
            "Morphism[int] | None",
            subgraph_search(criminal, suspect, return_all=False)[1],
        )
        if morphism is not None:
            return UnsatSubgraph(criminal, morphism)
    return None


def criminal_status(suspect: MHGraph) -> Status:
    """Check whether a suspect is a new criminal.

    Returns:
        - `"no-cnf"` if an edge occurs so often that there is no Cnf on the graph,
        - `"unsat-subgraph"` if one of the `KNOWN_CRIMINALS` is a subgraph of it,
        - `"sat"` if it is satisfiable,
        - `"criminal"` otherwise.
    """
    if is_oversaturated(suspect):
        return "no-cnf"
    if has_unsat_subgraph(suspect, KNOWN_CRIMINALS):
        return "unsat-subgraph"
    return "sat" if decompose(suspect) else "criminal"


def find_criminals(suspects: Collection[MHGraph]) -> Iterator[MHGraph]:
    """Yield the suspects that are new criminals, in order, and log the status of each suspect.

    The suspects are checked in parallel, with a progress bar.
    """
    with worker_pool() as pool:
        statuses: Iterator[Status] = pool.imap(criminal_status, suspects, chunksize=50)
        progress: Iterable[tuple[MHGraph, Status]] = tqdm(
            zip(suspects, statuses, strict=True),
            desc="find_criminals()",
            total=len(suspects),
            leave=False,
        )
        for index, (suspect, status) in enumerate(progress, start=1):
            logger.trace(f"#{index}: {status}")
            if status == "criminal":
                yield suspect


def reduce_criminal(criminal: MHGraph) -> list[MHGraph]:
    """Apply the known rules to a graph until none fits. Return the unsatisfiable results.

    A rule can split a graph into several smaller graphs, some of which are satisfiable. Those
    are not criminals, so they are left out. So are graphs with no Cnf on them, in which an
    edge occurs more often than there are distinct clauses on it. The result can be empty.
    """
    leaves: Iterator[MHGraph] = (leaf.graph for leaf in make_tree(criminal).leaves)
    return [g for g in leaves if not is_oversaturated(g) and not decompose(g)]


def without_copies(mhgraphs: list[MHGraph]) -> list[MHGraph]:
    """Leave out isomorphic copies. This is `unique_upto_isom` for a process pool."""
    return list(unique_upto_isom(mhgraphs))


def reduce_criminals(criminals: Iterable[MHGraph]) -> Iterator[MHGraph]:
    """Reduce all criminals, and leave out isomorphic copies of the results.

    Both steps run in parallel. The results are in the order in which they were first found.
    """
    with worker_pool() as pool:
        # Some criminals take far longer than others, so hand them out one at a time.
        reductions: list[list[MHGraph]] = pool.map(reduce_criminal, criminals, chunksize=1)
        leaves: list[MHGraph] = list(mit.unique_everseen(mit.flatten(reductions)))
        groups: list[list[MHGraph]] = group_by_invariant(leaves)
        kept: set[MHGraph] = set(mit.flatten(pool.map(without_copies, groups, chunksize=1)))
    return filter(kept.__contains__, leaves)
