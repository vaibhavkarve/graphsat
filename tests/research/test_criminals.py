from pathlib import Path

import pytest
from hypothesis import given

import graphsat.mhgraph as mhg
from graphsat.graph_rewrite import decompose
from graphsat.mhgraph import MHGraph, mhgraph
from research import config, criminals
from research import dat_management as datm
from tests.conftest import is_satisfiable, small_mhgraphs

SEARCH: config.ArgsType = (3, 1, 4, "Mixed", "Multi")
TRIANGLE: MHGraph = mhgraph([[1, 2], [1, 3], [2, 3]])
FOURFOLD_EDGE: MHGraph = mhgraph([[1, 2]] * 4)
TWO_LOOPS: MHGraph = mhgraph([[2], [2], [2, 3]])


def test_known_criminals_are_unsatisfiable() -> None:
    assert not any(map(is_satisfiable, criminals.CRIMINALS_DEFAULT))


@given(small_mhgraphs)
def test_criminal_status(g: MHGraph) -> None:
    status: criminals.Status
    status, _ = criminals.criminal_status((0, g))
    assert (status == "sat") == is_satisfiable(g)
    has_known: bool = criminals.has_unsat_subgraph(g, criminals.CRIMINALS_DEFAULT)
    assert (status == "unsat-subgraph") == has_known


def test_check_suspects_in_separate_processes() -> None:
    # 60 suspects make two batches of work.
    suspects: list[MHGraph] = [TRIANGLE] * 58 + [FOURFOLD_EDGE, TWO_LOOPS]
    assert list(criminals.check_suspects(iter(suspects))) == [FOURFOLD_EDGE]


@pytest.mark.usefixtures("threads")
def test_check_suspects_and_write_results(data_dir: Path) -> None:
    folder: Path = config.logfolder(SEARCH)
    folder.mkdir()
    suspects: list[MHGraph] = [TRIANGLE, FOURFOLD_EDGE, TWO_LOOPS, FOURFOLD_EDGE]
    datm.write_dat(folder / "suspects.dat", iter(suspects))
    criminals.check_suspects_and_write_results(*SEARCH)
    assert list(datm.read_dat(folder / "criminals.dat")) == [FOURFOLD_EDGE]
    log: str = (folder / "criminals_log.dat").read_text()
    assert [log.count(f": {status}") for status in ("sat", "unsat-subgraph", "criminal")] == [
        1, 1, 2,
    ]  # fmt: skip


def test_write_criminals_leaves_out_known_ones(data_dir: Path) -> None:
    config.logfolder(SEARCH).mkdir()
    found: list[criminals.Criminal] = [
        *criminals.CRIMINALS_DEFAULT,
        criminals.Criminal(FOURFOLD_EDGE),
    ]
    criminals.write_criminals(iter(found), SEARCH)
    assert list(datm.read_dat(config.files("criminals", SEARCH))) == [FOURFOLD_EDGE]


def test_check_criminals_is_not_implemented() -> None:
    with pytest.raises(NotImplementedError):
        criminals.check_criminals(*SEARCH)


def test_criminals_of_a_finished_search() -> None:
    folder: Path = config.DATA_DIR / "5_3_8_Mixed_Uni"
    suspects: set[MHGraph] = set(datm.read_dat(folder / "suspects.dat"))
    found: list[MHGraph] = list(datm.read_dat(folder / "criminals.dat"))
    assert suspects.issuperset(found)
    assert len(found) == 322
    for g in found[::20]:
        assert len(mhg.vertices(g)) == 5
        assert not decompose(g)
        assert not criminals.has_unsat_subgraph(g, criminals.CRIMINALS_DEFAULT)
