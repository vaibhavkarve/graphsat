import os
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from graphsat.mhgraph import MHGraph, mhgraph
from research import __main__ as main
from research import config
from research import dat_management as datm

SEARCH: list[str] = ["3", "1", "5", "Mixed", "Multi"]
NAME: str = "3_1_5_Mixed_Multi"
FOURFOLD_EDGE: MHGraph = mhgraph([[1, 2]] * 4)
SUSPECTS: list[MHGraph] = [mhgraph([[1, 2], [1, 3], [2, 3]]), FOURFOLD_EDGE]


def run(*arguments: str) -> None:
    """Run a command, and fail if it does."""
    result: Result = CliRunner().invoke(main.app, arguments, catch_exceptions=False)
    assert result.exit_code == 0, result.output


@pytest.fixture
def fake_sage(data_dir: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A folder with a `sage` and a `conda` that only write their arguments to a file."""
    folder: Path = tmp_path_factory.mktemp("bin")
    for name in ("sage", "conda"):
        script: Path = folder / name
        script.write_text(
            "#!/bin/sh\n"
            f'echo "{name}" "$@" > "{folder}/called"\n'
            f'echo "$PYTHONPATH" >> "{folder}/called"\n'
            f'echo "(1, 2)" > "{data_dir / NAME / "suspects.dat"}"\n'
        )
        script.chmod(0o755)
    return folder


@pytest.mark.usefixtures("threads")
def test_whole_search(data_dir: Path) -> None:
    run("folder", *SEARCH)
    datm.write_dat(data_dir / NAME / "suspects.dat", iter(SUSPECTS))
    datm.write_dat(data_dir / "criminals_default.dat", iter([mhgraph([[1], [1]])]))
    run("criminals", *SEARCH)
    assert list(datm.read_dat(data_dir / NAME / "criminals.dat")) == [FOURFOLD_EDGE]
    run("reduce-criminals", *SEARCH)
    run("readable-criminals", *SEARCH)
    assert (data_dir / NAME / "criminals_reduced_human.dat").read_text() == "(2)²\n"
    run("combine-criminals")
    # The reduced criminal is isomorphic to the one that was already known.
    assert (data_dir / "criminals_combined.dat").read_text() == "(1)²\n"


def test_folder_and_clean(data_dir: Path) -> None:
    run("folder", *SEARCH)
    assert (data_dir / NAME).is_dir()
    # An existing folder stays as it is.
    (data_dir / NAME / "suspects.dat").touch()
    run("folder", *SEARCH)
    assert (data_dir / NAME / "suspects.dat").exists()
    run("clean", *SEARCH)
    assert not (data_dir / NAME).exists()
    run("clean", *SEARCH)


@pytest.mark.parametrize(
    ("use_conda", "expected"), [(False, "sage "), (True, "conda run -p ")]
)
def test_all_calls_sage(
    fake_sage: Path, monkeypatch: pytest.MonkeyPatch, use_conda: bool, expected: str
) -> None:
    monkeypatch.setenv("PATH", f"{fake_sage}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(main, "USE_CONDA", use_conda)
    run("all", *SEARCH)
    command: str
    python_path: str
    command, python_path = (fake_sage / "called").read_text().splitlines()
    assert command.startswith(expected)
    assert command.endswith(f"{main.SUSPECTS_SCRIPT} {' '.join(SEARCH)}")
    # So that the script can import `research`.
    assert (Path(python_path) / "research" / "config.py").exists()


def test_suspects_fails_if_sage_does(fake_sage: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (fake_sage / "sage").write_text("#!/bin/sh\nexit 1\n")
    monkeypatch.setenv("PATH", f"{fake_sage}{os.pathsep}{os.environ['PATH']}")
    with pytest.raises(subprocess.CalledProcessError):
        run("suspects", *SEARCH)


def test_simplify_graph_rewrite_output(capsys: pytest.CaptureFixture[str]) -> None:
    main.simplify_graph_rewrite_output()
    assert "Cnf" in capsys.readouterr().out


def test_data_folder_is_the_one_in_the_repository() -> None:
    assert (config.DATA_DIR / config.CRIMINALS_DEFAULT_DAT).exists()
