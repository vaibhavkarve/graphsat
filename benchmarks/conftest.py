"""Pytest configuration for the benchmarks."""

import os
import random

import pytest

import graphsat


def pytest_report_header() -> list[str]:
    """Show which copy of the package is timed, and the hash seed.

    Set orders depend on string hashing, and some searches take very different times for
    different set orders. Runs are comparable only with the same seed, so `just bench` and
    `just bench-compare` set ``PYTHONHASHSEED=0``.
    """
    return [
        f"benchmarking graphsat from {graphsat.__path__[0]}",
        f"PYTHONHASHSEED={os.environ.get('PYTHONHASHSEED', 'random')}",
    ]


@pytest.fixture(autouse=True)
def fixed_seed() -> None:
    """Make functions that try Cnfs in a random order use the same order in every run."""
    random.seed(0)
