#!/usr/bin/env python3.9
"""Unit tests for `dat_management.py` and the commands that overwrite dat files."""
import combine_criminals as combine
import dat_management as datm
import pytest
import readable_criminals as readable

import graphsat.mhgraph as mhg

G: mhg.MHGraph = mhg.mhgraph([[1, 2], [2, 3]])


def test_write_dat(tmp_path):
    dat = str(tmp_path / 'test.dat')
    datm.write_dat(dat, iter([G, G]))
    assert list(datm.read_dat(dat)) == [G, G]
    datm.write_dat(dat, iter([]))
    assert list(datm.read_dat(dat)) == []


def test_write_dat_keeps_old_file_on_error(tmp_path):
    def broken():
        yield G
        raise RuntimeError

    dat = str(tmp_path / 'test.dat')
    datm.write_dat(dat, iter([G]))
    with pytest.raises(RuntimeError):
        datm.write_dat(dat, broken())
    assert list(datm.read_dat(dat)) == [G]


def test_empty_input_overwrites_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / '5_3_8_Mixed_Uni'
    folder.mkdir()
    (folder / 'criminals_reduced.dat').touch()
    datm.write_dat('criminals_default.dat', iter([G]))
    outputs = [tmp_path / 'criminals_combined.dat',
               tmp_path / 'criminals_combined_human.dat',
               folder / 'criminals_reduced_human.dat']
    for output in outputs:
        output.write_text('old')

    with pytest.raises(ValueError, match='is empty'):
        combine.combine_criminals()
    with pytest.raises(ValueError, match='is empty'):
        readable.write_criminals_reduced_to_human_readable(5, 3, 8, 'Mixed', 'Uni')
    assert [output.read_text() for output in outputs] == ['old'] * 3
