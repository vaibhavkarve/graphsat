"""Rewriting calculus for Criminal MHGraphs to make them human-readable."""

from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import NamedTuple, TextIO, cast

from colorama import Fore, Style
from loguru import logger

import graphsat.mhgraph as mhg
import graphsat.morphism as morph
from graphsat.graph import Vertex
from graphsat.mhgraph import MHGraph
from research import config
from research import dat_management as datm


class Term(NamedTuple):
    """A MHGraph, and the names of the shapes that were taken out of it."""

    mhg: MHGraph | None
    rep: tuple[str, ...]


def rw_subterm(pattern_subterm: Term, term: Term) -> Term:
    """Pattern match on a subterm of a term and rewrite it."""
    assert pattern_subterm.mhg is not None

    if term.mhg is None:
        return term

    has_mhg: bool
    found: None | morph.Morphism | Iterator[morph.Morphism]
    has_mhg, found = morph.subgraph_search(pattern_subterm.mhg, term.mhg, return_all=False)
    if not has_mhg:
        return term

    # With return_all=False, a subgraph comes with a single Morphism.
    subgraph_map: morph.Morphism = cast(morph.Morphism, found)

    mapped_subterm: mhg.MHGraph
    mapped_subterm = morph.graph_image(subgraph_map, pattern_subterm.mhg)

    reduced_mhg: Counter[mhg.HEdge] = term.mhg - mapped_subterm

    mhgraph: mhg.MHGraph | None = mhg.mhgraph(reduced_mhg) if reduced_mhg else None
    new_vertices: str = ", ".join(
        map(str, map(subgraph_map.translation.get, mhg.vertices(pattern_subterm.mhg)))
    )
    rep: tuple[str, ...] = term.rep + (
        f"{pattern_subterm.rep[0]}({new_vertices})" + Style.RESET_ALL,
    )
    return Term(mhgraph, rep)


def rw_pattern(mhgraph: mhg.MHGraph) -> Term:
    """Rewrite all the patterns in a mhgraph till no more rewrites are possible."""
    term: Term = Term(mhgraph, ())

    pentahedron: Term = Term(
        mhg=mhg.mhgraph(
            [
                [1, 2, 3],
                [1, 2, 4],
                [1, 2, 5],
                [1, 3, 4],
                [1, 3, 5],
                [1, 4, 5],
                [2, 3, 4],
                [2, 3, 5],
                [2, 4, 5],
                [3, 4, 5],
            ]
        ),
        rep=(Style.BRIGHT + Fore.BLUE + "Pent",),
    )
    tetrahedron: Term = Term(
        mhg=mhg.mhgraph([[1, 2, 3], [1, 2, 4], [1, 3, 4], [2, 3, 4]]),
        rep=(Style.BRIGHT + Fore.GREEN + "Tet",),
    )
    three_tri: Term = Term(
        mhg=mhg.mhgraph([[1, 2, 3], [1, 2, 4], [1, 3, 4]]),
        rep=(Style.BRIGHT + Fore.YELLOW + "3-Tri",),
    )
    triangle: Term = Term(
        mhg=mhg.mhgraph([[1, 2], [1, 3], [2, 3]]), rep=(Style.BRIGHT + Fore.RED + "Tri",)
    )

    subterms: list[Term] = [pentahedron, tetrahedron, three_tri, triangle]

    for subterm in subterms:
        while (rw_term := rw_subterm(subterm, term)) != term:
            term = rw_term
    return term


def mhgraph_string(mhgraph: mhg.MHGraph | None) -> str:
    """Print a MHGraph, without multiplicities if they are all one."""
    if mhgraph is None:
        return ""
    if any(mul > 1 for mul in mhgraph.values()):
        return str(mhgraph)
    hedges: list[list[Vertex]] = sorted(map(sorted, mhgraph), key=lambda h: (len(h), h))
    return ",".join(f"({','.join(map(str, hedge))})" for hedge in hedges)


def write_in_readable_form(criminals_iter: Iterable[mhg.MHGraph], writefile: TextIO) -> None:
    """Write criminals from criminals_iter in readable form to writefile."""
    for criminal in criminals_iter:
        term_of_criminal: Term = rw_pattern(criminal)
        mhg_str: str = mhgraph_string(term_of_criminal.mhg)
        total_rep: Iterator[str] = filter(None, (*term_of_criminal.rep, mhg_str))
        writefile.write(" + ".join(total_rep) + "\n")


def write_criminals_reduced_to_human_readable(
    v: config.NumVertices,
    emin: config.MinEdges,
    emax: config.MaxEdges,
    mixed: config.Mixed,
    multi: config.Multi,
) -> None:
    """Write criminals_reduced.dat in human-readable form to criminals_reduced_human.dat."""
    cli_args: config.ArgsType = (v, emin, emax, mixed, multi)
    logger.add(config.files("readable_criminals_log", cli_args))

    criminals_reduced_dat: Path
    criminals_reduced_dat = config.files("criminals_reduced", cli_args)

    criminals_reduced_human_dat: Path
    criminals_reduced_human_dat = config.files("criminals_reduced_human", cli_args)

    criminals_reduced: list[mhg.MHGraph]
    criminals_reduced = datm.read_nonempty_dat(criminals_reduced_dat)

    with open(criminals_reduced_human_dat, "w") as writefile:
        write_in_readable_form(criminals_reduced, writefile)
    config.print_end_message()
