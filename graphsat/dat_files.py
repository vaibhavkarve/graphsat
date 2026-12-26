"""Functions for reading and writing `.dat` files, which hold one MHGraph per line.

A line lists the edges of its MHGraph, for example `[(1, 2), (1, 3), (2, 3, 4)]`. The results
of the searches for unsatisfiable graphs, in the `data/` folder of the repository, are such
files.
"""

import ast
from collections.abc import Iterable, Iterator
from pathlib import Path

from graphsat.mhgraph import MHGraph, mhgraph


def mhgraph_from_line(line: str) -> MHGraph:
    """Read a MHGraph from one line of a dat file.

    The brackets around the list of edges may be left out.

    Raises:
        ValueError: If `line` is empty.
    """
    if not line.strip():
        raise ValueError("Encountered an empty line in a dat file.")
    # The comma makes a tuple of a single edge, too.
    edges: list[tuple[int, ...]] | tuple[tuple[int, ...], ...]
    edges = ast.literal_eval(line if line.startswith(("[[", "[(", "((")) else f"({line},)")
    return mhgraph(edges)


def read_dat(path: Path) -> list[MHGraph]:
    """Read all MHGraphs of a dat file."""
    return list(map(mhgraph_from_line, path.read_text().splitlines()))


def read_nonempty_dat(path: Path) -> list[MHGraph]:
    """Read a dat file that must hold at least one MHGraph.

    Use this before you overwrite results that are computed from the file.

    Raises:
        ValueError: If the file is empty.
    """
    mhgraphs: list[MHGraph] = read_dat(path)
    if not mhgraphs:
        raise ValueError(f"{path} is empty. Compute it first.")
    return mhgraphs


def write_dat(path: Path, mhgraphs: Iterable[MHGraph]) -> None:
    """Write MHGraphs to a dat file.

    The file is opened only once every MHGraph is computed, so an error in `mhgraphs` leaves
    the old file as it was.
    """
    lines: Iterator[str] = (str(list(map(tuple, g.elements()))) for g in mhgraphs)
    path.write_text("".join(f"{line}\n" for line in lines))
