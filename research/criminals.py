"""Functions for dealing with Criminals in the Hyper-Graph space.

A Criminal is a HGraph G such that:
* G is in U, and
* G is subgraph-minimal.

"""

# Imports from standard library.
import multiprocessing as mp
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Literal, NewType, TypeAlias

import more_itertools as mit

# Imports from third-party packages.
from loguru import logger
from tqdm import tqdm

# Local imports.
import graphsat.graph_rewrite as grw
import graphsat.mhgraph as mhg
import graphsat.morphism as morph
from research import config
from research import dat_management as datm

Criminal = NewType("Criminal", mhg.MHGraph)
Status: TypeAlias = Literal["unsat-subgraph", "sat", "criminal"]


# Constants
# ---------
CRIMINALS_DEFAULT: list[Criminal]
CRIMINALS_DEFAULT = list(
    map(Criminal, datm.read_dat(config.DATA_DIR / config.CRIMINALS_DEFAULT_DAT))
)


def has_unsat_subgraph(suspect: mhg.MHGraph, criminals_known: Sequence[Criminal]) -> bool:
    """Return True if one of the Criminals in criminals_known is a subgraph of suspect."""
    return any(morph.subgraph_search(c, suspect, return_all=False)[0] for c in criminals_known)


def write_criminals(criminals: Iterator[Criminal], cli_args: config.ArgsType) -> None:
    """Keep the ones we already had and then add in the ones we obtained."""
    criminals = mit.unique_everseen(criminals)
    criminals = filter(lambda c: c not in CRIMINALS_DEFAULT, criminals)

    criminals_dat: Path = config.files("criminals", cli_args)
    datm.write_dat(criminals_dat, criminals)


def criminal_status(index_suspect: tuple[int, mhg.MHGraph]) -> tuple[Status, mhg.MHGraph]:
    """Check if suspect is unsatisfiable and subgraph minimal. Return status.

    Possible statuses:

    - 'unsat-subgraph' if it is not subgraph-minimal,
    - 'sat' if it is satisfiable,
    - 'criminal' otherwise.
    """
    index: int
    suspect: mhg.MHGraph
    index, suspect = index_suspect

    if has_unsat_subgraph(suspect, CRIMINALS_DEFAULT):
        logger.info(f"#{index + 1}: unsat-subgraph")
        return "unsat-subgraph", suspect
    if grw.decompose(suspect):
        logger.info(f"#{index + 1}: sat")
        return "sat", suspect
    logger.success(f"#{index + 1}: criminal")
    return "criminal", suspect


def check_suspects(suspects: Iterator[mhg.MHGraph]) -> Iterator[Criminal]:
    """Run through SUSPECTS and report on status."""
    with mp.Pool() as pool:
        statuses: Iterator[tuple[Status, mhg.MHGraph]]
        statuses = pool.imap_unordered(criminal_status, enumerate(suspects), chunksize=50)
        for status, suspect in tqdm(statuses, desc="criminals.py", leave=False):
            if status == "criminal":
                yield Criminal(suspect)


def check_criminals(
    v: config.NumVertices,
    emin: config.MinEdges,
    emax: config.MaxEdges,
    mixed: config.Mixed,
    multi: config.Multi,
) -> None:
    """Check that every criminal of a search is one. Not implemented yet.

    This should read criminals.dat again, because `check_suspects` might have changed it.
    Then, for each criminal:

    1. Check that no earlier criminal is a subgraph of it. Otherwise it should be removed.
    2. Check that it is unsatisfiable.
    """
    raise NotImplementedError


def check_suspects_and_write_results(
    v: config.NumVertices,
    emin: config.MinEdges,
    emax: config.MaxEdges,
    mixed: config.Mixed,
    multi: config.Multi,
) -> None:
    """Check suspects.dat and write results to criminals.dat."""
    cli_args: config.ArgsType = (v, emin, emax, mixed, multi)
    init_logs(cli_args)

    suspects_dat: Path = config.files("suspects", cli_args)
    suspects: Iterator[mhg.MHGraph] = datm.read_dat(suspects_dat)

    criminals_new: Iterator[Criminal] = check_suspects(suspects)
    write_criminals(criminals_new, cli_args)
    config.print_end_message()


def init_logs(cli_args: config.ArgsType) -> None:
    """Initialize appropriate logs."""
    criminals_log: Path = config.files("criminals_log", cli_args)
    logger.remove()
    logger.add(criminals_log, colorize=True, level=0, retention=1)
    logger.disable("graphsat")
