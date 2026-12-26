"""Unit tests for `reduce_by_rules.py`"""

from pathlib import Path

import graphsat.mhgraph as mhg
import graphsat.morphism as morph
from research import config
from research import dat_management as datm
from research import reduce_by_rules as rbr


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
