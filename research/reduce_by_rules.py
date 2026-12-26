"""Module for reducing graphs according to known reduction rules.

The rules are in graphsat.operations.KNOWN_RULES.
"""

import multiprocessing as mp
from collections.abc import Iterator
from pathlib import Path

import more_itertools as mit
from loguru import logger

import graphsat.graph_rewrite as grw
import graphsat.mhgraph as mhg
import graphsat.morphism as morph
import graphsat.operations as op
from research import config
from research import dat_management as datm


def reduce_using_all_rules(mhgraph: mhg.MHGraph) -> list[mhg.MHGraph]:
    """Reduce mhgraph until no known rule applies. Return the unsatisfiable results.

    A rule can split a graph into several smaller graphs, some of which are
    satisfiable. Those are not criminals, so they are left out.
    """
    leaves: Iterator[mhg.MHGraph] = (leaf.graph for leaf in op.make_tree(mhgraph).leaves)
    return [leaf for leaf in leaves if not grw.decompose(leaf)]


def reduce_all_mhgraph(mhg_list: list[mhg.MHGraph]) -> list[mhg.MHGraph]:
    """Apply rules to all mhgraphs in list."""
    return list(mit.flatten(map(reduce_using_all_rules, mhg_list)))


def criminals_to_reductions(criminals_dat: list[mhg.MHGraph]) -> None:
    """Compute reductions (by all rules) for criminals in criminals DAT.

    Useful for debugging.  Will print criminals and reductions next to one another.
    """
    for crim in criminals_dat:
        reductions: str = "\t".join(map(str, reduce_using_all_rules(crim)))
        logger.info(f"{crim} reduced to {reductions}")


def compute_all_reductions(criminals_dat: Iterator[mhg.MHGraph]) -> Iterator[mhg.MHGraph]:
    """Compute all reductions and then remove duplicates."""
    reductions: list[list[mhg.MHGraph]]
    with mp.Pool() as pool:
        reductions = pool.map(reduce_using_all_rules, criminals_dat)

    reductions_flat: Iterator[mhg.MHGraph]
    reductions_flat = mit.flatten(reductions)
    reductions_flat = morph.unique_upto_isom(reductions_flat)
    return reductions_flat


def write_reduced_criminals(
    v: config.NumVertices,
    emin: config.MinEdges,
    emax: config.MaxEdges,
    mixed: config.Mixed,
    multi: config.Multi,
) -> None:
    """Apply reduction rules to criminals.dat and write to criminals_reduced.dat."""
    cli_args: config.ArgsType = (v, emin, emax, mixed, multi)
    logger.disable("graphsat")

    reduce_by_rules_log: Path = config.files("reduce_by_rules_log", cli_args)
    logger.add(reduce_by_rules_log, colorize=True, level=0, retention=1)

    criminals_dat: Path = config.files("criminals", cli_args)
    criminals_reduced_dat: Path = config.files("criminals_reduced", cli_args)

    criminals: Iterator[mhg.MHGraph] = datm.read_dat(criminals_dat)
    reductions: Iterator[mhg.MHGraph] = compute_all_reductions(criminals)

    datm.write_dat(criminals_reduced_dat, reductions)
    config.print_end_message()
