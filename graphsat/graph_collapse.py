"""Functions for collapsing a set of Cnfs into compact graphs representation."""

import itertools as it
from collections import defaultdict
from collections.abc import Collection, Iterator, Mapping, Set
from typing import Literal, TypeAlias

from normal_form import cnf
from tabulate import tabulate

import graphsat.mhgraph as mhg
import graphsat.operations as op
from graphsat import translation
from graphsat.translation import cnfs_from_mhgraph

TF_Graph: TypeAlias = Literal["TRUE_Graph", "FALSE_Graph"]
CnfGroup: TypeAlias = set[cnf.Cnf] | Literal["Complete"]
"""The Cnfs on a graph: a set of them, or "Complete" if it has every Cnf on that graph."""

Grouping: TypeAlias = dict[mhg.MHGraph | TF_Graph, CnfGroup]
"""Cnfs, grouped by the graph that supports them."""

_TRUE_FALSE: dict[cnf.Cnf, TF_Graph]
_TRUE_FALSE = {cnf.TRUE_CNF: "TRUE_Graph", cnf.FALSE_CNF: "FALSE_Graph"}


def missing_cnf(cnf_set: Set[cnf.Cnf], graph: mhg.MHGraph) -> cnf.Cnf | None:
    """Return the first Cnf on the given MHGraph that is missing from a set of Cnfs.

    Args:
        cnf_set: a set of Cnfs. Those that the graph does not support are ignored.
        graph: a MHGraph.

    Returns:
        The first Cnf, in the order of `translation.cnfs_from_mhgraph` without shuffling,
        that is supported on `graph` and is not in `cnf_set`. If there is none, then
        `cnf_set` is complete, and this function returns `None`.

    Edge case:
        An over-saturated graph supports no Cnfs, so the result is `None`.

    """
    cnfs: Iterator[cnf.Cnf] = cnfs_from_mhgraph(graph, randomize=False)
    return next((x for x in cnfs if x not in cnf_set), None)


def group_trivial_cnf(cnf_set: set[cnf.Cnf]) -> dict[TF_Graph, set[cnf.Cnf]]:
    """Put trivial Cnfs in a printable dict."""
    return {
        str_value: {cnf_key}
        for cnf_key, str_value in _TRUE_FALSE.items()
        if cnf_key in cnf_set
    }


def group_set_cnf_by_mhgraph(cnf_set: set[cnf.Cnf]) -> dict[mhg.MHGraph, set[cnf.Cnf]]:
    """Group non-trivial Cnfs by mhgraphs.

    The key of each group is given by `translation.mhgraph_from_cnf`.

    Raises:
        ValueError: If `cnf_set` contains a trivially true or trivially false Cnf.

    """
    group: defaultdict[mhg.MHGraph, set[cnf.Cnf]] = defaultdict(set)

    key: mhg.MHGraph
    value: Iterator[cnf.Cnf]
    for key, value in it.groupby(cnf_set, translation.mhgraph_from_cnf):
        group[key] |= set(value)
    return group


def create_grouping(cnf_set: set[cnf.Cnf]) -> Grouping:
    """Group Cnfs in the set according to their MHGraph supports.

    We return a dictionary of MHGraph -> set[Cnf] type.
    - Every Cnf gets assinged to a key (MHGraph) which supports it.
    - The True and False Cnfs gets assigned to the literal strings "TRUE_Graph"
      and "FALSE_Graph" respectively.
    - If a MHGraph supports all possible underlying Cnfs, instead of listing them individually,
      we replace the set with the literal string "Complete".
    """
    group_trivial: dict[TF_Graph, set[cnf.Cnf]]
    group_trivial = group_trivial_cnf(cnf_set)

    group_nontrivial: dict[mhg.MHGraph, set[cnf.Cnf]]
    group_nontrivial = group_set_cnf_by_mhgraph(cnf_set - set(_TRUE_FALSE.keys()))

    group_combined: Grouping = {}
    for key, value in group_nontrivial.items():
        if missing_cnf(value, key) is None:
            group_combined[key] = "Complete"
        else:
            group_combined[key] = value

    # ty can't match a dict type whose keys and values are both unions.
    group_combined |= group_trivial  # ty: ignore[unsupported-operator]
    return group_combined


def grouping_table(grouping: Mapping[mhg.MHGraph | TF_Graph, CnfGroup]) -> str:
    """Format a grouping as a table with one column for each MHGraph.

    Indicate complete sets by the string 'Complete'.

    """
    # `tabulate` would spread the letters of a bare string over the rows.
    columns: dict[mhg.MHGraph | TF_Graph, Collection[cnf.Cnf | str]] = {
        key: [value] if isinstance(value, str) else value for key, value in grouping.items()
    }
    return tabulate(columns, headers=list(columns), showindex=True)


def print_grouping_table(cnf_set: set[cnf.Cnf]) -> None:
    """Print table after grouping. See `grouping_table()`."""
    print("\n", grouping_table(create_grouping(cnf_set)))


if __name__ == "__main__":
    g1: mhg.MHGraph = mhg.mhgraph([[2, 3, 4]])
    g2: mhg.MHGraph = mhg.mhgraph([[2, 3, 5]])
    g3: mhg.MHGraph = mhg.mhgraph([[2, 3, 4]])
    g4: mhg.MHGraph = mhg.mhgraph([[2, 3, 5]])
    g5: mhg.MHGraph = mhg.mhgraph([[2, 3, 4]])
    g6: mhg.MHGraph = mhg.mhgraph([[2, 3, 5]])

    cnfs: set[cnf.Cnf]
    cnfs = op.graph_or(g1, g2) | op.graph_or(g3, g4) | op.graph_or(g5, g6)
    print_grouping_table(cnfs)
