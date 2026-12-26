"""The `graphsat` command, which searches for unsatisfiable graphs.

List the commands with `graphsat --help`, or `python -m graphsat --help`.
"""

import argparse
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import NamedTuple, get_args

import more_itertools as mit
from loguru import logger

from graphsat import __version__
from graphsat.criminals import KNOWN_CRIMINALS, find_criminals, reduce_criminals
from graphsat.dat_files import read_dat, read_nonempty_dat, write_dat
from graphsat.mhgraph import MHGraph
from graphsat.morphism import unique_upto_isom
from graphsat.shapes import readable
from graphsat.suspects import EdgeSizes, Repeats, Search, generate_suspects
from graphsat.triangulations import triangulation_satcheck


class Arguments(NamedTuple):
    """The arguments of every command."""

    data: Path
    """The folder that holds the results of all searches."""
    search: Search | None
    """The search to work on, for the commands that work on one."""

    @property
    def folder(self) -> Path:
        """The folder that holds the results of the search."""
        assert self.search is not None
        return self.data / self.search.name


def report(path: Path) -> None:
    """Print how many graphs a file has."""
    print(f"{path}: {len(path.read_text().splitlines())} graphs")


def write_readable(path: Path, mhgraphs: Iterable[MHGraph]) -> None:
    """Write a file for people to read, which names the shapes in each graph."""
    path.write_text("".join(f"{readable(g, colour=True)}\n" for g in mhgraphs))
    report(path)


def suspects(arguments: Arguments) -> None:
    """List the graphs to check in suspects.dat. This needs nauty."""
    assert arguments.search is not None
    found: list[MHGraph] = list(generate_suspects(arguments.search))
    arguments.folder.mkdir(parents=True, exist_ok=True)
    write_dat(arguments.folder / "suspects.dat", found)
    report(arguments.folder / "suspects.dat")


def criminals(arguments: Arguments) -> None:
    """Write the unsatisfiable suspects to criminals.dat."""
    to_check: list[MHGraph] = read_nonempty_dat(arguments.folder / "suspects.dat")
    log: int = logger.add(
        arguments.folder / "criminals_log.dat",
        level="TRACE",
        format="{message}",
        filter="graphsat.criminals",
        mode="w",
    )
    write_dat(arguments.folder / "criminals.dat", find_criminals(to_check))
    logger.remove(log)
    report(arguments.folder / "criminals.dat")


def reduce(arguments: Arguments) -> None:
    """Make the criminals smaller, and write them to criminals_reduced.dat."""
    found: list[MHGraph] = read_nonempty_dat(arguments.folder / "criminals.dat")
    write_dat(arguments.folder / "criminals_reduced.dat", reduce_criminals(found))
    report(arguments.folder / "criminals_reduced.dat")


def name_shapes(arguments: Arguments) -> None:
    """Write the reduced criminals to criminals_reduced_human.dat, with names for shapes."""
    reduced: list[MHGraph] = read_nonempty_dat(arguments.folder / "criminals_reduced.dat")
    write_readable(arguments.folder / "criminals_reduced_human.dat", reduced)


def run_all(arguments: Arguments) -> None:
    """Run the four steps of a search, one after the other."""
    for step in (suspects, criminals, reduce, name_shapes):
        step(arguments)


def combine(arguments: Arguments) -> None:
    """Merge the reduced criminals of all searches into criminals_combined.dat.

    Every search must have results. Otherwise nothing is written.
    """
    folders: list[Path] = sorted(path for path in arguments.data.iterdir() if path.is_dir())
    reduced: list[list[MHGraph]]
    reduced = [read_nonempty_dat(folder / "criminals_reduced.dat") for folder in folders]
    combined: list[MHGraph]
    combined = list(unique_upto_isom([*KNOWN_CRIMINALS, *mit.flatten(reduced)]))
    path: Path = arguments.data / "criminals_combined.dat"
    path.write_text("".join(f"{g}\n" for g in combined))
    report(path)
    write_readable(arguments.data / "criminals_combined_human.dat", combined)


def triangulations(arguments: Arguments) -> None:
    """Check whether each graph in triangulations.dat is satisfiable."""
    for g in read_dat(arguments.data / "triangulations.dat"):
        print("satisfiable  " if triangulation_satcheck(g) else "unsatisfiable", g, flush=True)


SEARCH_COMMANDS: dict[str, Callable[[Arguments], None]] = {
    "suspects": suspects,
    "criminals": criminals,
    "reduce-criminals": reduce,
    "readable-criminals": name_shapes,
    "all": run_all,
}
"""The commands that work on one search."""

DATA_COMMANDS: dict[str, Callable[[Arguments], None]] = {
    "combine-criminals": combine,
    "triangulations": triangulations,
}
"""The commands that work on the whole data folder."""


def argument_parser() -> argparse.ArgumentParser:
    """Return the parser of the command line."""
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="graphsat", description="Search for unsatisfiable graphs."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data"),
        help="the folder for the results (default: data)",
    )
    commands: argparse._SubParsersAction[argparse.ArgumentParser]
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name, command in (SEARCH_COMMANDS | DATA_COMMANDS).items():
        summary: str = (command.__doc__ or "").splitlines()[0]
        subparser: argparse.ArgumentParser
        subparser = commands.add_parser(name, help=summary, description=summary)
        if name in SEARCH_COMMANDS:
            subparser.add_argument("vertices", type=int, help="number of vertices")
            subparser.add_argument("min_edges", type=int, help="smallest number of edges")
            subparser.add_argument(
                "max_edges", type=int, help="end of the range of edges, not included"
            )
            subparser.add_argument(
                "sizes",
                choices=get_args(EdgeSizes),
                help="Mixed for edges of size 2 and 3, or Pure for size 3 only",
            )
            subparser.add_argument(
                "repeats", choices=get_args(Repeats), help="Multi to allow repeated edges"
            )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    """Run a command. The arguments come from the command line, unless `argv` is given."""
    parsed: argparse.Namespace = argument_parser().parse_args(argv)
    logger.remove()  # The package logs every step of a rewrite.
    if parsed.command in SEARCH_COMMANDS:
        search: Search = Search(*(getattr(parsed, field) for field in Search._fields))
        SEARCH_COMMANDS[parsed.command](Arguments(parsed.data, search))
    else:
        DATA_COMMANDS[parsed.command](Arguments(parsed.data, None))


if __name__ == "__main__":
    main()
