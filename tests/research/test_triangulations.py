from pathlib import Path

import pytest
from loguru import logger
from normal_form.cnf import Cnf

import graphsat.mhgraph as mhg
from graphsat.graph import Vertex
from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.operations import graph_or
from research import dat_management as datm
from research import triangulations


@pytest.mark.parametrize("name", triangulations.SURFACES)
def test_surfaces_have_no_boundary(name: str) -> None:
    # Each side of a triangle belongs to exactly two triangles.
    surface: MHGraph = triangulations.SURFACES[name]
    sides: MHGraph = mhgraph([triangle - {v} for triangle in surface for v in triangle])
    assert all(len(triangle) == 3 for triangle in surface)
    assert set(sides.values()) == {2}


@pytest.mark.parametrize(
    ("name", "characteristic"),
    [("Icosahedron", 2), ("Klein bottle 242", 0), ("Torus", 0)],
)
def test_euler_characteristic(name: str, characteristic: int) -> None:
    surface: MHGraph = triangulations.SURFACES[name]
    sides: set[frozenset[Vertex]] = {triangle - {v} for triangle in surface for v in triangle}
    assert len(mhg.vertices(surface)) - len(sides) + len(surface) == characteristic


@pytest.mark.parametrize("hyperbolic_only", [False, True])
def test_satcheck_triangulations(data_dir: Path, hyperbolic_only: bool) -> None:
    satisfiable: MHGraph = mhgraph([[1, 2, 3], [2, 3, 4]])
    unsatisfiable: MHGraph = mhgraph([[1, 2]] * 4)
    datm.write_dat(data_dir / "triangulations.dat", iter([satisfiable, unsatisfiable]))
    messages: list[str] = []
    logger.add(messages.append, format="{message}")
    triangulations.satcheck_triangulations(hyperbolic_only=hyperbolic_only)
    assert f"{satisfiable} ~ T\n" in messages
    assert f"{unsatisfiable} ~ F\n" in messages


def test_compute_graph_or(capsys: pytest.CaptureFixture[str]) -> None:
    triangulations.compute_graph_or()
    cnfs: set[Cnf] = graph_or(mhgraph([[2, 3]]), mhgraph([[3, 4], [4, 5]]))
    numbered: list[str] = capsys.readouterr().out.split("\n\n")[0].splitlines()
    assert numbered == [f"{i} {x}" for i, x in enumerate(cnfs)]
