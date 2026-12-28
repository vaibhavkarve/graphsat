"""Benchmarks of subgraph search and isomorphism search in `graphsat.morphism`."""

import pytest
from instances import GRAPHS, cycle, random_mhgraph
from pytest_benchmark.fixture import BenchmarkFixture

from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.morphism import isomorphism_search, subgraph_search, unique_upto_isom


def relabeled(g: MHGraph) -> MHGraph:
    """Return an isomorphic copy, whose Vertices are numbered backward."""
    return mhgraph([[9 - v for v in hedge] for hedge in g.elements()])


@pytest.mark.benchmark(group="subgraph_search")
@pytest.mark.parametrize("name", ["triangle", "k4", "butterfly"])
def test_subgraph_search(benchmark: BenchmarkFixture, name: str) -> None:
    benchmark(subgraph_search, GRAPHS[name], random_mhgraph(7, 14, 2), return_all=False)


@pytest.mark.benchmark(group="subgraph_search")
def test_subgraph_search_without_result(benchmark: BenchmarkFixture) -> None:
    # A cycle on 8 Vertices has no triangle, so the search tries every map.
    found: bool
    found, _ = benchmark(subgraph_search, GRAPHS["triangle"], cycle(8), return_all=False)
    assert not found


@pytest.mark.benchmark(group="isomorphism_search")
@pytest.mark.parametrize("name", ["k4", "butterfly", "bowtie"])
def test_isomorphism_search(benchmark: BenchmarkFixture, name: str) -> None:
    g: MHGraph = GRAPHS[name]
    found: bool
    found, _ = benchmark(isomorphism_search, g, relabeled(g), return_all=False)
    assert found


@pytest.mark.benchmark(group="unique_upto_isom")
def test_unique_upto_isom(benchmark: BenchmarkFixture) -> None:
    graphs: list[MHGraph] = [random_mhgraph(5, 4, 2, seed) for seed in range(20)]
    benchmark(lambda: list(unique_upto_isom(graphs)))


@pytest.mark.benchmark(group="unique_upto_isom")
def test_unique_upto_isom_many(benchmark: BenchmarkFixture) -> None:
    graphs: list[MHGraph] = [random_mhgraph(5, 6, 3, seed) for seed in range(200)]
    benchmark(lambda: list(unique_upto_isom(graphs)))
