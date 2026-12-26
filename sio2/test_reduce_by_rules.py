#!/usr/bin/env python3.9
"""Unit tests for `reduce_by_rules.py`"""
import dat_management as datm
import reduce_by_rules as rbr

import graphsat.mhgraph as mhg
import graphsat.morphism as morph


def test_reduce_using_all_rules():
    # K4 is already as small as the rules can make it.
    k4: mhg.MHGraph = mhg.mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
    assert rbr.reduce_using_all_rules(k4) == [k4]

    # Smoothing the triangle 123 leaves the unsat graph (1)².
    butterfly: mhg.MHGraph = mhg.mhgraph([[1, 2], [1, 3], [2, 3], [1, 4], [1, 5], [4, 5]])
    assert all(len(mhg.vertices(g)) == 1 for g in rbr.reduce_using_all_rules(butterfly))
    assert rbr.reduce_using_all_rules(butterfly)

    # Satisfiable results are left out.
    assert rbr.reduce_using_all_rules(mhg.mhgraph([[1, 2]])) == []


def test_criminals_reduced_is_up_to_date():
    folder: str = '5_3_8_Mixed_Uni/'
    criminals = datm.read_dat(folder + 'criminals.dat')
    reduced = list(datm.read_dat(folder + 'criminals_reduced.dat'))
    expected = list(morph.unique_upto_isom(rbr.reduce_all_mhgraph(criminals)))
    assert len(reduced) == len(expected) == 76
    assert all(any(morph.isomorphism_search(g, h, return_all=False)[0] for h in reduced)
               for g in expected)
