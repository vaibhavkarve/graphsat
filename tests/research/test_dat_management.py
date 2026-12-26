"""Unit tests for `dat_management.py` and the commands that overwrite dat files."""

from collections.abc import Iterator
from pathlib import Path

import pytest

import graphsat.mhgraph as mhg
from research import combine_criminals as combine
from research import config
from research import dat_management as datm
from research import readable_criminals as readable

G: mhg.MHGraph = mhg.mhgraph([[1, 2], [2, 3]])


def test_write_dat(tmp_path: Path) -> None:
    dat: Path = tmp_path / 'test.dat'
    datm.write_dat(dat, iter([G, G]))
    assert list(datm.read_dat(dat)) == [G, G]
    datm.write_dat(dat, iter([]))
    assert list(datm.read_dat(dat)) == []


def test_write_dat_keeps_old_file_on_error(tmp_path: Path) -> None:
    def broken() -> Iterator[mhg.MHGraph]:
        yield G
        raise RuntimeError

    dat: Path = tmp_path / 'test.dat'
    datm.write_dat(dat, iter([G]))
    with pytest.raises(RuntimeError):
        datm.write_dat(dat, broken())
    assert list(datm.read_dat(dat)) == [G]


def test_empty_input_overwrites_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, 'DATA_DIR', tmp_path)
    folder: Path = tmp_path / '5_3_8_Mixed_Uni'
    folder.mkdir()
    (folder / 'criminals_reduced.dat').touch()
    datm.write_dat(tmp_path / 'criminals_default.dat', iter([G]))
    outputs: list[Path] = [
        tmp_path / 'criminals_combined.dat',
        tmp_path / 'criminals_combined_human.dat',
        folder / 'criminals_reduced_human.dat',
    ]
    for output in outputs:
        output.write_text('old')

    with pytest.raises(ValueError, match='is empty'):
        combine.combine_criminals()
    with pytest.raises(ValueError, match='is empty'):
        readable.write_criminals_reduced_to_human_readable(5, 3, 8, 'Mixed', 'Uni')
    assert [output.read_text() for output in outputs] == ['old'] * 3
