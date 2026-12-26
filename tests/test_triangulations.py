import pytest
from hypothesis import given

from graphsat.graph import Vertex
from graphsat.mhgraph import MHGraph, mhgraph, vertices
from graphsat.triangulations import SURFACES, triangulation_satcheck
from tests.conftest import is_satisfiable, small_mhgraphs


@pytest.mark.parametrize("name", SURFACES)
def test_surfaces_have_no_boundary(name: str) -> None:
    # Each side of a triangle belongs to exactly two triangles.
    surface: MHGraph = SURFACES[name]
    sides: MHGraph = mhgraph([set(triangle) - {v} for triangle in surface for v in triangle])
    assert all(len(triangle) == 3 for triangle in surface)
    assert set(sides.values()) == {2}


@pytest.mark.parametrize(
    ("name", "characteristic"),
    [("Icosahedron", 2), ("Klein bottle 242", 0), ("Torus", 0)],
)
def test_euler_characteristic(name: str, characteristic: int) -> None:
    surface: MHGraph = SURFACES[name]
    sides: set[frozenset[Vertex]] = {
        frozenset(triangle) - {v} for triangle in surface for v in triangle
    }
    assert len(vertices(surface)) - len(sides) + len(surface) == characteristic


@given(small_mhgraphs)
def test_triangulation_satcheck(g: MHGraph) -> None:
    assert triangulation_satcheck(g) == is_satisfiable(g)
    # Checking fewer partitions can only miss an unsatisfiable one.
    assert triangulation_satcheck(g, hyperbolic_only=True) or not is_satisfiable(g)


def test_hyperbolic_only_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        triangulation_satcheck(mhgraph([[1]]), True)  # ty: ignore[too-many-positional-arguments]
