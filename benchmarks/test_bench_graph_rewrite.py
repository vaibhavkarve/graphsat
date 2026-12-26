"""Benchmarks of local graph rewriting, in `graphsat.graph_rewrite`."""

import pytest
from instances import GRAPHS, clear_caches, random_mhgraph
from pytest_benchmark.fixture import BenchmarkFixture

from graphsat.graph_rewrite import decompose, local_rewrite
from graphsat.mhgraph import MHGraph, mhgraph


def decompose_afresh(g: MHGraph) -> bool:
    """Decompose without the results of earlier rounds."""
    clear_caches()
    return bool(decompose(g))


@pytest.mark.benchmark(group="decompose")
@pytest.mark.parametrize("name", GRAPHS)
def test_decompose(benchmark: BenchmarkFixture, name: str) -> None:
    satisfiable: bool = benchmark(decompose_afresh, GRAPHS[name])
    assert satisfiable == (name in {"triangle", "tetrahedron"})


@pytest.mark.benchmark(group="decompose")
@pytest.mark.parametrize("m", [5, 6, 7])
def test_decompose_random(benchmark: BenchmarkFixture, m: int) -> None:
    benchmark(decompose_afresh, random_mhgraph(5, m, 3))


@pytest.mark.benchmark(group="local_rewrite")
@pytest.mark.parametrize("degree", [2, 3])
def test_local_rewrite(benchmark: BenchmarkFixture, degree: int) -> None:
    star: MHGraph = mhgraph([[1, v, v + 1] for v in range(2, 2 + degree)])
    benchmark(local_rewrite, star)
