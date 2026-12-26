"""Shared Hypothesis settings, strategies and an independent satcheck for the test suite."""

import itertools as it
import multiprocessing
import sys
from collections.abc import Iterator
from multiprocessing.pool import ThreadPool

import pytest
from hypothesis import settings
from hypothesis import strategies as st
from loguru import logger

import graphsat
from graphsat.graph import Edge, Graph, Vertex, edge, graph, vertex
from graphsat.mhgraph import HEdge, HGraph, MHGraph, hedge, hgraph, mhgraph, vertices
from graphsat.translation import number_of_cnfs

# Hypothesis profiles. The default runs 100 examples per property. Pass
# `--hypothesis-profile=thorough` to try 50 times as many examples per property.
settings.register_profile("default", deadline=None)
settings.register_profile("thorough", deadline=None, max_examples=5_000)
settings.load_profile("default")

vertex_strategy: st.SearchStrategy[Vertex] = st.integers(1, 100).map(vertex)
edge_strategy: st.SearchStrategy[Edge] = st.frozensets(
    vertex_strategy, min_size=1, max_size=2
).map(edge)
hedge_strategy: st.SearchStrategy[HEdge] = st.frozensets(
    vertex_strategy, min_size=1, max_size=5
).map(hedge)


def mhgraphs(
    max_vertex: int, max_hedge_size: int, max_hedges: int
) -> st.SearchStrategy[MHGraph]:
    """MHGraphs of up to `max_hedges` HEdges, counted with their multiplicities."""
    hedges: st.SearchStrategy[HEdge] = st.frozensets(
        st.integers(1, max_vertex).map(vertex), min_size=1, max_size=max_hedge_size
    ).map(hedge)
    return st.lists(hedges, min_size=1, max_size=max_hedges).map(mhgraph)


# `st.from_type` strategies for the package's classes, shared by every test module.
st.register_type_strategy(
    Graph, st.frozensets(edge_strategy, min_size=1, max_size=10).map(graph)
)
st.register_type_strategy(
    HGraph, st.frozensets(hedge_strategy, min_size=1, max_size=10).map(hgraph)
)
st.register_type_strategy(MHGraph, mhgraphs(max_vertex=8, max_hedge_size=5, max_hedges=20))

# MHGraphs that are small enough to satcheck by brute force.
small_mhgraphs: st.SearchStrategy[MHGraph] = mhgraphs(
    max_vertex=4, max_hedge_size=3, max_hedges=6
).filter(lambda mhg: number_of_cnfs(mhg) <= 2_000)


def is_satisfiable(mhg: MHGraph) -> bool:
    """Whether every Cnf on `mhg` is satisfiable, and there is at least one.

    This uses neither graphsat's satcheckers nor a solver, so tests can compare those with
    it. A Clause on a HEdge is false for exactly the assignments that give the HEdge's
    vertices one pattern of values. So a choice of Clauses is unsatisfiable exactly if
    their false assignments cover all assignments.
    """
    names: list[Vertex] = sorted(vertices(mhg))
    assignments: list[dict[Vertex, bool]] = [
        dict(zip(names, values, strict=True))
        for values in it.product([False, True], repeat=len(names))
    ]
    covers: set[frozenset[int]] = {frozenset()}
    for hedge_instance, multiplicity in mhg.items():
        corners: list[Vertex] = sorted(hedge_instance)
        falsified: list[frozenset[int]] = [
            frozenset(
                i
                for i, assignment in enumerate(assignments)
                if tuple(assignment[corner] for corner in corners) == pattern
            )
            for pattern in it.product([False, True], repeat=len(corners))
        ]
        covers = {
            cover.union(*choice)
            for cover in covers
            for choice in it.combinations(falsified, multiplicity)
        }
    return bool(covers) and all(len(cover) < len(assignments) for cover in covers)


@pytest.fixture
def restore_logger() -> Iterator[None]:
    """Give the logger its usual settings again after a test that changes them."""
    yield
    logger.remove()
    logger.add(sys.stdout, format=graphsat.CONSOLE_LOGGER_FORMAT)
    logger.enable("graphsat")


@pytest.fixture
def threads(monkeypatch: pytest.MonkeyPatch, restore_logger: None) -> None:
    """Run pools in threads: they start faster, and coverage sees what they run."""
    monkeypatch.setattr(multiprocessing, "Pool", ThreadPool)
