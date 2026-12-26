"""Settings that every step of a search shares: its parameters, files and logs."""

import time
from pathlib import Path
from typing import Annotated, TypeAlias

import typer
from loguru import logger

START_TIME: float = time.time()


# Parameters
# ==========

NumVertices: TypeAlias = Annotated[int, typer.Argument(help="Number of vertices.")]
MinEdges: TypeAlias = Annotated[int, typer.Argument(help="Lower end of the edge range.")]
MaxEdges: TypeAlias = Annotated[
    int, typer.Argument(help="Upper end of the edge range, not included.")
]
Mixed: TypeAlias = Annotated[
    str, typer.Argument(help='"Mixed" for edges of size 2 and 3, or "Pure" for size 3.')
]
Multi: TypeAlias = Annotated[
    str, typer.Argument(help='"Multi" to allow repeated edges, or "Uni".')
]

ArgsType: TypeAlias = tuple[int, int, int, str, str]
"""The parameters of a search: `v`, `emin`, `emax`, `mixed` and `multi`."""


# Folder and file names
# =====================

DATA_DIR: Path = Path(__file__).resolve().parent / "data"

CRIMINALS_COMBINED: str = "criminals_combined.dat"
CRIMINALS_COMBINED_HUMAN: str = "criminals_combined_human.dat"
CRIMINALS_DEFAULT_DAT: str = "criminals_default.dat"


def logfolder(cli_args: ArgsType) -> Path:
    """Return the folder that holds all files of a search."""
    v: int
    emin: int
    emax: int
    mixed: str
    multi: str
    v, emin, emax, mixed, multi = cli_args

    assert mixed in ["Mixed", "Pure"]
    assert multi in ["Multi", "Uni"]

    return DATA_DIR / f"{v}_{emin}_{emax}_{mixed}_{multi}"


def files(name: str, cli_args: ArgsType) -> Path:
    """Return the path of a data file of a search, given its name without `.dat`."""
    return logfolder(cli_args) / f"{name}.dat"


# Logs
# ====


def print_end_message() -> None:
    """Log how long the program has run."""
    time_elapsed: float = time.time() - START_TIME
    logger.success(f"Total time taken = {round(time_elapsed, 2)}s")
