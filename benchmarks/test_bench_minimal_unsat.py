"""Benchmarks of the minimality and saturation checks, in `graphsat.minimal_unsat`."""

from collections.abc import Callable

import pytest
from instances import clear_caches
from pytest_benchmark.fixture import BenchmarkFixture

from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.minimal_unsat import is_minimally_unsat, is_saturated, is_witness_saturated


def staircase(n: int) -> list[list[int]]:
    """The HEdges `1, 12, 123, ..., 12...n, 12...n` of a saturated MHGraph.

    Each HEdge is needed and none can grow, so no check can stop early.
    """
    steps: list[list[int]] = [list(range(1, v + 1)) for v in range(1, n + 1)]
    return [*steps, steps[-1]]


def check_afresh(check: Callable[[MHGraph], bool], g: MHGraph) -> bool:
    """Run `check` without the results of earlier rounds."""
    clear_caches()
    return check(g)


@pytest.mark.benchmark(group="minimal_unsat")
@pytest.mark.parametrize("check", [is_minimally_unsat, is_saturated, is_witness_saturated])
@pytest.mark.parametrize("n", [2, 3, 4])
def test_check(benchmark: BenchmarkFixture, check: Callable[[MHGraph], bool], n: int) -> None:
    assert benchmark(check_afresh, check, mhgraph(staircase(n)))


@pytest.mark.benchmark(group="minimal_unsat")
@pytest.mark.parametrize("n", [2, 3, 4])
def test_not_witness_saturated(benchmark: BenchmarkFixture, n: int) -> None:
    """The slowest answer: every unsatisfiable Cnf on the MHGraph has to be tried."""
    g: MHGraph = mhgraph([*staircase(n), [n]])
    assert not benchmark(check_afresh, is_witness_saturated, g)
