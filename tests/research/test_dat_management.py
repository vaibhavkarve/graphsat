"""Unit tests for `dat_management.py` and the commands that overwrite dat files."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from loguru import logger

import graphsat.mhgraph as mhg
from research import combine_criminals as combine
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


def test_read_dat_refuses_empty_lines() -> None:
    with pytest.raises(ValueError, match='empty line'):
        datm.str_to_mhgraph('')


def test_str_to_mhgraph() -> None:
    assert datm.str_to_mhgraph('(1, 2), (2, 3)') == G
    assert datm.str_to_mhgraph('((1, 2), (2, 3))') == G


@pytest.mark.parametrize('file_name', [None, 'other.log'])
def test_log_function(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch, file_name: str | None
) -> None:
    monkeypatch.chdir(data_dir)
    datm.log_function('decompose', file_name).success('kept')
    logger.success('left out')
    assert (data_dir / (file_name or 'decompose')).read_text() == 'kept\n'


def test_empty_input_overwrites_nothing(data_dir: Path) -> None:
    folder: Path = data_dir / '5_3_8_Mixed_Uni'
    folder.mkdir()
    (folder / 'criminals_reduced.dat').touch()
    datm.write_dat(data_dir / 'criminals_default.dat', iter([G]))
    outputs: list[Path] = [
        data_dir / 'criminals_combined.dat',
        data_dir / 'criminals_combined_human.dat',
        folder / 'criminals_reduced_human.dat',
    ]
    for output in outputs:
        output.write_text('old')

    with pytest.raises(ValueError, match='is empty'):
        combine.combine_criminals()
    with pytest.raises(ValueError, match='is empty'):
        readable.write_criminals_reduced_to_human_readable(5, 3, 8, 'Mixed', 'Uni')
    assert [output.read_text() for output in outputs] == ['old'] * 3


def test_combine_criminals(data_dir: Path) -> None:
    renamed: mhg.MHGraph = mhg.mhgraph([[4, 5], [4, 7]])
    triangle: mhg.MHGraph = mhg.mhgraph([[1, 2], [1, 3], [2, 3]])
    datm.write_dat(data_dir / 'criminals_default.dat', iter([G]))
    for name, found in (('5_3_8_Mixed_Uni', [renamed]), ('5_3_9_Mixed_Uni', [triangle])):
        (data_dir / name).mkdir()
        datm.write_dat(data_dir / name / 'criminals_reduced.dat', iter(found))
    combine.combine_criminals()
    # `renamed` is isomorphic to G.
    combined: str = (data_dir / 'criminals_combined.dat').read_text()
    assert combined == f'{G}\n{triangle}\n'
    human: list[str] = (data_dir / 'criminals_combined_human.dat').read_text().splitlines()
    assert human[0] == '(1,2),(2,3)'
    assert 'Tri(1, 2, 3)' in human[1]
