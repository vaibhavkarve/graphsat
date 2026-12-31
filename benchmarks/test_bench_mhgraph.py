"""Benchmarks of building MHGraphs and looking around a Vertex, in `graphsat.mhgraph`."""

from collections.abc import Callable
from typing import TypeAlias

import pytest
from instances import random_mhgraph
from pytest_benchmark.fixture import BenchmarkFixture

from graphsat.graph import Vertex, vertex
from graphsat.mhgraph import (
    HEdge,
    MHGraph,
    degree,
    link,
    mhgraph,
    pick_max_degree_vertex,
    sphr,
    weight,
)

Part: TypeAlias = Callable[[MHGraph, Vertex], tuple[HEdge, ...]]


@pytest.mark.benchmark(group="mhgraph")
@pytest.mark.parametrize("m", [10, 100])
def test_mhgraph(benchmark: BenchmarkFixture, m: int) -> None:
    edges: list[list[int]] = [list(h) for h in random_mhgraph(10, m, 3).elements()]
    benchmark(mhgraph, edges)


@pytest.mark.benchmark(group="degree")
@pytest.mark.parametrize("m", [10, 100])
def test_degree(benchmark: BenchmarkFixture, m: int) -> None:
    benchmark(degree, vertex(1), random_mhgraph(10, m, 3))


@pytest.mark.benchmark(group="pick_max_degree_vertex")
@pytest.mark.parametrize("m", [10, 100])
def test_pick_max_degree_vertex(benchmark: BenchmarkFixture, m: int) -> None:
    benchmark(pick_max_degree_vertex, random_mhgraph(10, m, 3))


@pytest.mark.benchmark(group="link and sphr")
@pytest.mark.parametrize("m", [10, 100])
@pytest.mark.parametrize("part", [link, sphr])
def test_parts(benchmark: BenchmarkFixture, part: Part, m: int) -> None:
    g: MHGraph = random_mhgraph(10, m, 3)
    benchmark(part, g, pick_max_degree_vertex(g))


@pytest.mark.benchmark(group="weight")
@pytest.mark.parametrize("m", [10, 100])
def test_weight(benchmark: BenchmarkFixture, m: int) -> None:
    benchmark(weight, random_mhgraph(10, m, 3))
