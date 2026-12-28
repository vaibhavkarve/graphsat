"""Benchmarks of `graphsat.translation`: listing the Cnfs on a MHGraph, and satchecking."""

from collections import deque
from collections.abc import Callable
from functools import partial

import pytest
from instances import GRAPHS, clear_caches, cycle, random_mhgraph
from normal_form.cnf import Cnf
from pytest_benchmark.fixture import BenchmarkFixture

from graphsat.mhgraph import MHGraph
from graphsat.translation import (
    cnfs_from_mhgraph,
    mhgraph_bruteforce_satcheck,
    mhgraph_disjoint_satcheck,
    mhgraph_from_cnf,
    mhgraph_minisat_satcheck,
    mhgraph_pysat_satcheck,
    simplify_at_leaves_and_loops,
)

SOLVERS: dict[str, Callable[[MHGraph], object]] = {
    "bruteforce": partial(mhgraph_bruteforce_satcheck, randomize=False),
    "pysat": partial(mhgraph_pysat_satcheck, randomize=False),
    "disjoint": mhgraph_disjoint_satcheck,
    "disjoint_batch64": partial(mhgraph_disjoint_satcheck, batch_size=64),
}


@pytest.mark.benchmark(group="cnfs_from_mhgraph")
@pytest.mark.parametrize("name", ["triangle", "k4", "tetrahedron"])
def test_cnfs_from_mhgraph(benchmark: BenchmarkFixture, name: str) -> None:
    def consume(g: MHGraph) -> None:
        deque(cnfs_from_mhgraph(g, randomize=False), maxlen=0)

    benchmark(consume, GRAPHS[name])


@pytest.mark.benchmark(group="mhgraph_from_cnf")
def test_mhgraph_from_cnf(benchmark: BenchmarkFixture) -> None:
    x: Cnf = next(cnfs_from_mhgraph(random_mhgraph(20, 50, 3), randomize=False))
    benchmark(mhgraph_from_cnf, x)


@pytest.mark.benchmark(group="satcheck")
@pytest.mark.parametrize("name", ["triangle", "k4", "butterfly"])
@pytest.mark.parametrize("solver", SOLVERS)
def test_satcheck(benchmark: BenchmarkFixture, solver: str, name: str) -> None:
    def satcheck() -> bool:
        clear_caches()
        return bool(SOLVERS[solver](GRAPHS[name]))

    assert benchmark(satcheck) == (name == "triangle")


@pytest.mark.benchmark(group="satcheck")
def test_satcheck_minisat(benchmark: BenchmarkFixture) -> None:
    # Each of the 64 Cnfs on the triangle starts a new process.
    assert benchmark(mhgraph_minisat_satcheck, GRAPHS["triangle"])


@pytest.mark.benchmark(group="simplify_at_leaves_and_loops")
@pytest.mark.parametrize("n", [10, 40])
def test_simplify_path(benchmark: BenchmarkFixture, n: int) -> None:
    # Without one of its HEdges, a cycle is a path, which simplifies one leaf at a time.
    path: MHGraph = MHGraph(list(cycle(n))[1:])

    def simplify() -> bool | MHGraph:
        clear_caches()
        return simplify_at_leaves_and_loops(path)

    assert benchmark(simplify) is True
