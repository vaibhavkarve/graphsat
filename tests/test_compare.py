"""Test how the benchmarks are reported and compared."""

import json
import sys
from pathlib import Path

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

import graphsat
from benchmarks import compare, conftest

BASE: dict[str, float] = {"f::same": 1.0, "f::worse": 0.001, "f::better": 0.002, "f::old": 1.0}
HEAD: dict[str, float] = {"f::same": 1.1, "f::worse": 0.002, "f::better": 0.001, "f::new": 1.0}


def write_json(path: Path, times: dict[str, float]) -> str:
    """Write times as pytest-benchmark does, and return the path."""
    benchmarks: list[dict[str, object]] = [
        {"fullname": name, "stats": {"min": time}} for name, time in times.items()
    ]
    path.write_text(json.dumps({"benchmarks": benchmarks}))
    return str(path)


def test_header_names_the_timed_copy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    assert conftest.pytest_report_header() == [
        f"benchmarking graphsat from {graphsat.__path__[0]}",
        "PYTHONHASHSEED=0",
    ]


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(2.0, "2 s"), (0.0123456, "12.3 ms"), (0.0000015, "1.5 µs")],
)
def test_format_seconds(seconds: float, expected: str) -> None:
    assert compare.format_seconds(seconds) == expected


@given(st.floats(0.01, 100), st.floats(0.01, 10))
def test_verdict_is_symmetric(ratio: float, threshold: float) -> None:
    opposite: dict[str, str] = {"slower": "faster", "faster": "slower", "": ""}
    # Skip ratios so close to the threshold that rounding decides.
    assume(all(abs(ratio / edge - 1) > 1e-9 for edge in (1 + threshold, 1 / (1 + threshold))))
    there: str = compare.verdict(ratio, threshold)
    assert compare.verdict(1 / ratio, threshold) == opposite[there]


def test_compare() -> None:
    lines: list[str]
    warnings: list[str]
    lines, warnings = compare.compare(BASE, HEAD, 0.2)
    assert "1 slower and 1 faster by more than 20%" in lines[2]
    assert "| `same` | 1 s | 1.1 s | 1.10x |  |" in lines
    assert "| `worse` | 1 ms | 2 ms | 2.00x | :red_circle: slower |" in lines
    assert "| `better` | 2 ms | 1 ms | 0.50x | :green_circle: faster |" in lines
    assert "| `old` | 1 s | removed | | |" in lines
    assert "| `new` | new | 1 s | | |" in lines
    assert warnings == ["::warning title=Benchmark regression::worse is 2.00x slower"]


@pytest.mark.parametrize("github", [False, True])
def test_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    github: bool,
) -> None:
    summary: Path = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    files: list[str] = [
        write_json(tmp_path / "base.json", BASE),
        write_json(tmp_path / "head.json", HEAD),
    ]
    monkeypatch.setattr(sys, "argv", ["compare.py", *files, *["--github"] * github])
    compare.main()
    output: str = capsys.readouterr().out
    assert output.startswith("## Benchmarks\n")
    assert ("::warning" in output) == github
    assert summary.exists() == github
