"""Functions for listing suspects: the graphs that a search for unsatisfiable graphs checks.

A suspect is a connected MHGraph with edges of size 2 or 3, in which every vertex is in at
least two edges. A vertex in only one edge can be removed without changing whether the graph is
satisfiable, so other graphs need no check.

The suspects come from [nauty](https://pallini.di.uniroma1.it/), which lists every such graph
once up to isomorphism. Install it with `sudo apt-get install nauty` or `brew install nauty`.
"""

import shutil
import subprocess
from collections.abc import Iterator
from typing import Literal, NamedTuple, TypeAlias

from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.translation import is_oversaturated

EdgeSizes: TypeAlias = Literal["Mixed", "Pure"]
"""`Mixed` for edges of size 2 and 3, or `Pure` for edges of size 3 only."""

Repeats: TypeAlias = Literal["Multi", "Uni"]
"""`Multi` if an edge may occur more than once, or `Uni` if not."""

LARGEST_EDGE: int = 3
SMALLEST_DEGREE: int = 2


class Search(NamedTuple):
    """The graphs that a search looks at."""

    vertices: int
    min_edges: int
    max_edges: int
    """The upper end of the range of the number of edges. It is not included."""
    sizes: EdgeSizes
    repeats: Repeats

    @property
    def name(self) -> str:
        """The name of the search, and of the folder that holds its results.

        Example:
            >>> Search(5, 3, 8, "Mixed", "Uni").name
            '5_3_8_Mixed_Uni'
        """
        return "_".join(map(str, self))


def genbg_command() -> str:
    """Return the path of nauty's `genbg` program, which Debian calls `nauty-genbg`.

    Raises:
        FileNotFoundError: If nauty is not installed.
    """
    path: str | None = shutil.which("genbg") or shutil.which("nauty-genbg")
    if path is None:
        raise FileNotFoundError(
            "Listing suspects needs nauty's genbg program. Install it with "
            "`sudo apt-get install nauty` or `brew install nauty`."
        )
    return path


def mhgraph_from_graph6(line: str, vertices: int) -> MHGraph:
    """Read a MHGraph from a bipartite graph in nauty's graph6 format.

    The first `vertices` nodes of the bipartite graph are the vertices of the MHGraph, and
    every other node is an edge, which is joined to the vertices that it contains.

    See [the format](https://users.cecs.anu.edu.au/~bdm/data/formats.txt). Its first character
    is the number of nodes, and the others hold six bits each: the upper half of the adjacency
    matrix, column by column. This function reads graphs with at most 62 nodes.
    """
    nodes: int
    chunks: list[int]
    nodes, *chunks = (ord(character) - 63 for character in line)
    bits: Iterator[int] = (
        chunk >> shift & 1 for chunk in chunks for shift in range(5, -1, -1)
    )
    columns: list[list[int]] = [
        [row + 1 for row in range(column) if next(bits)] for column in range(nodes)
    ]
    return mhgraph(sorted(columns[vertices:], key=lambda edge: (len(edge), edge)))


def suspects_with_edges(search: Search, edges: int) -> Iterator[MHGraph]:
    """List the suspects of a search that have the given number of edges."""
    smallest_edge: int = 2 if search.sizes == "Mixed" else LARGEST_EDGE
    fits: bool = (
        SMALLEST_DEGREE * search.vertices <= LARGEST_EDGE * edges
        and smallest_edge <= search.vertices
    )
    if not fits:  # genbg stops with an error if the degrees can't be right.
        return
    command: list[str] = [
        genbg_command(),
        "-cq",  # Connected graphs, without a summary.
        *(["-z"] if search.repeats == "Uni" else []),
        f"-d{SMALLEST_DEGREE}:{smallest_edge}",
        f"-D{edges}:{LARGEST_EDGE}",
        str(search.vertices),
        str(edges),
    ]
    output: str = subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True).stdout
    for line in output.splitlines():
        suspect: MHGraph = mhgraph_from_graph6(line, search.vertices)
        if not is_oversaturated(suspect):  # With repeats, an edge can occur too often.
            yield suspect


def generate_suspects(search: Search) -> Iterator[MHGraph]:
    """List all suspects of a search, one of each kind up to isomorphism.

    Graphs with no Cnf on them are left out: those in which an edge occurs more often than
    there are distinct clauses on it.

    Raises:
        FileNotFoundError: If nauty is not installed.
    """
    for edges in range(search.min_edges, search.max_edges):
        yield from suspects_with_edges(search, edges)
