import multiprocessing
import sys
from collections.abc import Iterator
from multiprocessing.pool import ThreadPool
from pathlib import Path

import pytest
from loguru import logger

from research import config


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """An empty folder that takes the place of research/data/. Also resets the logger."""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    yield tmp_path
    logger.remove()
    logger.add(sys.stderr)
    logger.enable("graphsat")


@pytest.fixture
def threads(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run pools in threads: they start faster, and coverage sees what they run."""
    monkeypatch.setattr(multiprocessing, "Pool", ThreadPool)
