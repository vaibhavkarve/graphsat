"""Benchmarks of `graphsat.operations` and `graphsat.graph_collapse`."""

import pytest
from instances import GRAPHS, random_mhgraph
from normal_form.cnf import Cnf
from pytest_benchmark.fixture import BenchmarkFixture

from graphsat.graph_collapse import create_grouping
from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.operations import graph_or, graphs_equisat_a_bot, make_tree
from graphsat.translation import cnfs_from_mhgraph

ONE_EDGE: MHGraph = mhgraph([[1, 2]])
TWO_EDGES: MHGraph = mhgraph([[2, 3], [3, 4]])
TWO_TRIANGLES: MHGraph = mhgraph([[2, 3, 4], [3, 4, 5]])


@pytest.mark.benchmark(group="graph_or")
@pytest.mark.parametrize("size", [2, 3])
def test_graph_or(benchmark: BenchmarkFixture, size: int) -> None:
    benchmark(graph_or, ONE_EDGE, {2: TWO_EDGES, 3: TWO_TRIANGLES}[size])


@pytest.mark.benchmark(group="graphs_equisat_a_bot")
def test_graphs_equisat_a_bot(benchmark: BenchmarkFixture) -> None:
    cnfs: set[Cnf] = set(cnfs_from_mhgraph(GRAPHS["triangle"], randomize=False))
    benchmark(graphs_equisat_a_bot, cnfs, cnfs)


@pytest.mark.benchmark(group="create_grouping")
def test_create_grouping(benchmark: BenchmarkFixture) -> None:
    benchmark(create_grouping, graph_or(ONE_EDGE, TWO_TRIANGLES))


@pytest.mark.benchmark(group="make_tree")
@pytest.mark.parametrize("name", ["triangle", "k4", "butterfly", "bowtie"])
def test_make_tree(benchmark: BenchmarkFixture, name: str) -> None:
    benchmark(make_tree, GRAPHS[name])


@pytest.mark.benchmark(group="make_tree")
def test_make_tree_of_a_random_graph(benchmark: BenchmarkFixture) -> None:
    benchmark(make_tree, random_mhgraph(5, 6, 3))
