"""Fixed MHGraphs for the benchmarks.

The random ones come from a seeded generator, so the base branch and the pull request are
timed on exactly the same input.
"""

import random

from graphsat.graph_rewrite import decompose
from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.translation import mhgraph_pysat_satcheck, simplify_at_loops

GRAPHS: dict[str, MHGraph] = {
    "triangle": mhgraph([[1, 2], [1, 3], [2, 3]]),
    "k4": mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]]),
    "butterfly": mhgraph([[1, 2], [1, 3], [2, 3], [3, 4], [3, 5], [4, 5]]),
    "bowtie": mhgraph([[1, 2], [1, 3], [2, 3], [3, 4], [4, 5], [4, 6], [5, 6]]),
    "tetrahedron": mhgraph([[1, 2, 3], [1, 2, 4], [1, 3, 4], [2, 3, 4]]),
}
"""Well-known graphs. All but the triangle and the tetrahedron are unsatisfiable."""


def random_mhgraph(
    num_vertices: int, num_hedges: int, hedge_size: int, seed: int = 0
) -> MHGraph:
    """Return a random MHGraph whose HEdges all have the same size.

    Args:
        num_vertices: the HEdges use Vertices ``1`` to ``num_vertices``.
        num_hedges: how many HEdges to make, counted with multiplicity.
        hedge_size: the number of Vertices in each HEdge.
        seed: the seed of the random generator.

    Returns:
        A MHGraph. It leaves out the Vertices that no HEdge happens to use.

    """
    rng: random.Random = random.Random(seed)
    names: range = range(1, num_vertices + 1)
    return mhgraph([rng.sample(names, hedge_size) for _ in range(num_hedges)])


def cycle(num_vertices: int) -> MHGraph:
    """Return the cycle on Vertices ``1`` to ``num_vertices``, which is satisfiable."""
    return mhgraph([[v, v % num_vertices + 1] for v in range(1, num_vertices + 1)])


def clear_caches() -> None:
    """Forget the results that graphsat stores, which would make every later round instant."""
    decompose.cache_clear()
    mhgraph_pysat_satcheck.cache_clear()
    simplify_at_loops.cache_clear()
