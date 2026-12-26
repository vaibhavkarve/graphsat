"""Unit tests for `reduce_by_rules.py`"""

from pathlib import Path

import pytest
from hypothesis import given
from loguru import logger

import graphsat.mhgraph as mhg
import graphsat.morphism as morph
from research import config
from research import dat_management as datm
from research import reduce_by_rules as rbr
from tests.conftest import is_satisfiable, small_mhgraphs


def test_reduce_using_all_rules() -> None:
    # K4 is already as small as the rules can make it.
    k4: mhg.MHGraph = mhg.mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
    assert rbr.reduce_using_all_rules(k4) == [k4]

    # Smoothing the triangle 123 leaves the unsat graph (1)².
    butterfly: mhg.MHGraph = mhg.mhgraph([[1, 2], [1, 3], [2, 3], [1, 4], [1, 5], [4, 5]])
    assert all(len(mhg.vertices(g)) == 1 for g in rbr.reduce_using_all_rules(butterfly))
    assert rbr.reduce_using_all_rules(butterfly)

    # Satisfiable results are left out.
    assert rbr.reduce_using_all_rules(mhg.mhgraph([[1, 2]])) == []


def test_criminals_reduced_is_up_to_date() -> None:
    folder: Path = config.DATA_DIR / '5_3_8_Mixed_Uni'
    criminals: list[mhg.MHGraph] = list(datm.read_dat(folder / 'criminals.dat'))
    reduced: list[mhg.MHGraph] = list(datm.read_dat(folder / 'criminals_reduced.dat'))
    expected: list[mhg.MHGraph] = list(
        morph.unique_upto_isom(rbr.reduce_all_mhgraph(criminals))
    )
    assert len(reduced) == len(expected) == 76
    assert all(
        any(morph.isomorphism_search(g, h, return_all=False)[0] for h in reduced)
        for g in expected
    )


@given(small_mhgraphs)
def test_reductions_are_unsatisfiable(g: mhg.MHGraph) -> None:
    reductions: list[mhg.MHGraph] = rbr.reduce_using_all_rules(g)
    assert not any(map(is_satisfiable, reductions))
    assert bool(reductions) != is_satisfiable(g)


def test_criminals_to_reductions() -> None:
    messages: list[str] = []
    sink: int = logger.add(messages.append, format="{message}")
    rbr.criminals_to_reductions([mhg.mhgraph([[1, 2]] * 4)])
    logger.remove(sink)
    assert messages == ["(1, 2)\u2074 reduced to (2)\u00b2\n"]


@pytest.mark.usefixtures("threads")
def test_write_reduced_criminals(data_dir: Path) -> None:
    search: config.ArgsType = (2, 1, 5, "Pure", "Multi")
    config.logfolder(search).mkdir()
    fourfold: list[mhg.MHGraph] = [mhg.mhgraph([[1, 2]] * 4), mhg.mhgraph([[3, 4]] * 4)]
    datm.write_dat(config.files("criminals", search), iter(fourfold))
    rbr.write_reduced_criminals(*search)
    # Both become a double loop, and isomorphic copies are left out.
    reduced: list[mhg.MHGraph] = list(datm.read_dat(config.files("criminals_reduced", search)))
    assert [list(g.values()) for g in reduced] == [[2]]
