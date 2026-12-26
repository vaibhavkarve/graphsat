"""Unit tests for `hyperbolic_guess.py`"""

from hypothesis import given
from normal_form import cnf, sat

import graphsat.mhgraph as mhg
from graphsat import graph, translation
from research.hyperbolic_guess import (
    generate_hyperbolic_cnfs,
    hyperbolic_filter,
    mhgraph_hyperbolic_satcheck,
)
from tests.conftest import is_satisfiable, small_mhgraphs


def test_hyperbolic_filter() -> None:
    g: mhg.MHGraph = mhg.mhgraph([[1, 2, 3], [1, 2, 4], [1, 3, 4], [2, 3, 4]])
    vertices: frozenset[graph.Vertex] = mhg.vertices(g)

    x1: cnf.Cnf = cnf.cnf([[1, 2, 3], [1, 2, 4], [1, 3, 4], [2, 3, 4]])
    x2: cnf.Cnf = cnf.cnf([[1, 2, 3], [-1, 2, 4], [1, 3, 4], [2, 3, 4]])
    x3: cnf.Cnf = cnf.cnf([[1, 2, -3], [-1, -2, -4], [1, -3, 4], [2, 3, -4]])
    x4: cnf.Cnf = cnf.cnf([[-1, -2, -3], [-1, -2, -4], [-1, -3, -4], [-2, -3, -4]])

    assert not hyperbolic_filter(vertices, x1)
    assert not hyperbolic_filter(vertices, x2)
    assert hyperbolic_filter(vertices, x3)
    assert not hyperbolic_filter(vertices, x4)


def test_generate_hyperbolic_cnfs() -> None:
    g: mhg.MHGraph = mhg.mhgraph([[1]])
    assert len(list(generate_hyperbolic_cnfs(g))) == 2

    g = mhg.mhgraph([[1, 2]])
    assert len(list(generate_hyperbolic_cnfs(g))) == 4

    g = mhg.mhgraph([[1, 2]] * 2)
    assert len(list(generate_hyperbolic_cnfs(g))) == 2

    g = mhg.mhgraph([[1, 2]] * 3)
    assert len(list(generate_hyperbolic_cnfs(g))) == 4

    g = mhg.mhgraph([[1, 2]] * 4)
    assert len(list(generate_hyperbolic_cnfs(g))) == 1

    g = mhg.mhgraph([[1, 2]])
    assert len(list(generate_hyperbolic_cnfs(g))) == 4

    g = mhg.mhgraph([[1, 2, 3]])
    assert len(list(generate_hyperbolic_cnfs(g))) == 8

    g = mhg.mhgraph([[1, 2, 3]] * 8)
    assert len(list(generate_hyperbolic_cnfs(g))) == 1

    g = mhg.mhgraph([[1, 2], [2, 3]])
    assert len(list(generate_hyperbolic_cnfs(g))) == 8

    g = mhg.mhgraph([[1, 2], [2, 3], [1, 3]])
    assert len(list(generate_hyperbolic_cnfs(g))) == 8

    k4: mhg.MHGraph = mhg.mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
    vertices: frozenset[graph.Vertex] = mhg.vertices(k4)
    assert len(list(generate_hyperbolic_cnfs(k4))) == 2**4 * 3**4

    # This checks that every unsatisfiable Cnf on K4 is hyperbolic.
    for x in translation.cnfs_from_mhgraph(k4):
        assert sat.cnf_pysat_satcheck(x) or hyperbolic_filter(vertices, x)


@given(small_mhgraphs)
def test_mhgraph_hyperbolic_satcheck(g: mhg.MHGraph) -> None:
    # An unsatisfiable hyperbolic Cnf makes the graph unsatisfiable.
    assert mhgraph_hyperbolic_satcheck(g) or not is_satisfiable(g)


def test_mhgraph_hyperbolic_satcheck_finds_k4() -> None:
    k4: mhg.MHGraph = mhg.mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
    assert not mhgraph_hyperbolic_satcheck(k4)
