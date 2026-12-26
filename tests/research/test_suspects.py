"""Test suspects.sage with a stand-in for nauty, because SageMath is not on PyPI."""

import importlib.machinery
import importlib.util
import itertools as it
import sys
from collections.abc import Iterator
from importlib.machinery import ModuleSpec, SourceFileLoader
from pathlib import Path
from types import ModuleType

import pytest

from graphsat.mhgraph import MHGraph, mhgraph
from research import config
from research import dat_management as datm
from research.__main__ import SUSPECTS_SCRIPT


class HypergraphGenerators:
    """Lists the hypergraphs with a given number of edges, numbered from 0 as nauty does."""

    def nauty(
        self,
        *,
        number_of_sets: int,
        number_of_vertices: int,
        set_max_size: int,
        set_min_size: int,
        **options: object,
    ) -> Iterator[tuple[tuple[int, ...], ...]]:
        assert options["vertex_min_degree"] == 2
        assert options["connected"]
        edges: list[tuple[int, ...]] = [
            edge[::-1]
            for size in range(set_min_size, set_max_size + 1)
            for edge in it.combinations(range(number_of_vertices), size)
        ]
        return it.combinations(edges, number_of_sets)


@pytest.fixture
def suspects(monkeypatch: pytest.MonkeyPatch, threads: None) -> ModuleType:
    """The script suspects.sage, as a module."""
    generators: ModuleType = ModuleType("sage.graphs.hypergraph_generators")
    monkeypatch.setattr(
        generators, "HypergraphGenerators", HypergraphGenerators, raising=False
    )
    for name in ("sage", "sage.graphs"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    monkeypatch.setitem(sys.modules, generators.__name__, generators)
    loader: SourceFileLoader = SourceFileLoader("suspects", str(SUSPECTS_SCRIPT))
    spec: ModuleSpec | None = importlib.util.spec_from_loader("suspects", loader)
    assert spec is not None
    module: ModuleType = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_renumber_vertices(suspects: ModuleType) -> None:
    assert suspects.renumber_vertices(((2, 1, 0), (3, 0))) == "[[1, 4], [1, 2, 3]]"


@pytest.mark.parametrize(
    ("mixed", "expected"),
    [
        ("Pure", [[[1, 2, 3]]]),
        ("Mixed", [[[1, 2]], [[1, 3]], [[2, 3]], [[1, 2, 3]]]),
    ],
)
def test_write_suspects(
    suspects: ModuleType, data_dir: Path, mixed: str, expected: list[list[list[int]]]
) -> None:
    # The upper end of the edge range, 2, is not included.
    config.logfolder((3, 1, 2, mixed, "Uni")).mkdir()
    suspects.write_suspects(3, 1, 2, mixed, "Uni")
    found: list[MHGraph] = list(
        datm.read_dat(config.files("suspects", (3, 1, 2, mixed, "Uni")))
    )
    assert found == list(map(mhgraph, expected))
