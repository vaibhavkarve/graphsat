from collections.abc import Iterator
from typing import cast

import pytest
from hypothesis import given
from hypothesis import strategies as st
from multihypergraph.morphisms import Morphism

from graphsat.graph import Vertex
from graphsat.mhgraph import MHGraph, mhgraph
from graphsat.morphism import (
    graph_image,
    group_by_invariant,
    isomorphism_invariant,
    isomorphism_search,
    subgraph_search,
    unique_upto_equiv,
    unique_upto_isom,
)
from tests.conftest import small_mhgraphs


def translations(result: tuple[bool, object]) -> list[dict[Vertex, Vertex]]:
    """The maps of a search with `return_all=True` that found something."""
    return [dict(morph) for morph in cast(Iterator[Morphism[int]], result[1])]


def test_graph_image() -> None:
    assert graph_image({11: 1, 12: 2}, mhgraph([[11], [11, 12]])) == mhgraph([[1], [1, 2]])
    assert graph_image(
        {11: 1, 12: 2, 13: 3}, mhgraph([[13, 11, 12], [11, 13], [12]])
    ) == mhgraph([[2], [1, 3], [1, 2, 3]])
    assert graph_image({11: 1, 12: 2}, mhgraph([[11, 12], [11, 12]])) == mhgraph(
        [[1, 2], [1, 2]]
    )


@pytest.mark.parametrize(
    "mhg1,mhg2,translation",
    [
        ([[1]], [[11]], [{1: 11}]),
        ([[1]], [[11], [12]], [{1: 11}, {1: 12}]),
        ([[1, 2]], [[11, 12]], [{1: 11, 2: 12}, {1: 12, 2: 11}]),
        ([[1, 2]], [[11, 12], [11]], [{1: 11, 2: 12}, {1: 12, 2: 11}]),
        ([[1, 2]], [[11, 12], [11, 12]], [{1: 11, 2: 12}, {1: 12, 2: 11}]),
        ([[1, 2], [1, 2]], [[11, 12], [11, 12]], [{1: 11, 2: 12}, {1: 12, 2: 11}]),
        (
            [[1, 2]],
            [[11, 12], [13, 14]],
            [{1: 11, 2: 12}, {1: 12, 2: 11}, {1: 13, 2: 14}, {1: 14, 2: 13}],
        ),
    ],
)
def test_subgraph_search(
    mhg1: list[list[int]], mhg2: list[list[int]], translation: list[dict[Vertex, Vertex]]
) -> None:
    assert subgraph_search(mhgraph(mhg1), mhgraph(mhg2), return_all=False)[1] in translation


@pytest.mark.parametrize("return_all", [True, False])
def test_subgraph_search2(return_all: bool) -> None:
    assert subgraph_search(mhgraph([[1]]), mhgraph([[11, 12]]), return_all=return_all) == (
        False,
        None,
    )
    assert subgraph_search(mhgraph([[1, 2]]), mhgraph([[1, 2, 3]]), return_all=return_all) == (
        False,
        None,
    )


def test_isomorphism_search() -> None:
    assert cast("Morphism[int]", isomorphism_search(mhgraph([[1]]), mhgraph([[11]]))[1]) == {
        1: 11
    }
    assert cast(
        "Morphism[int]", isomorphism_search(mhgraph([[1], [2]]), mhgraph([[11], [12]]))[1]
    ) in [{1: 11, 2: 12}, {1: 12, 2: 11}]
    assert cast(
        "Morphism[int]", isomorphism_search(mhgraph([[1, 2]]), mhgraph([[11, 12]]))[1]
    ) in [{1: 11, 2: 12}, {1: 12, 2: 11}]
    assert cast(
        "Morphism[int]",
        isomorphism_search(mhgraph([[1, 2], [1]]), mhgraph([[11], [11, 12]]))[1],
    ) == {1: 11, 2: 12}
    assert cast(
        "Morphism[int]",
        isomorphism_search(mhgraph([[1, 2], [1, 2]]), mhgraph([[11, 12], [11, 12]]))[1],
    ) in [{1: 11, 2: 12}, {1: 12, 2: 11}]
    assert isomorphism_search(mhgraph([[1, 2]]), mhgraph([[11, 12], [13, 14]])) == (
        False,
        None,
    )
    assert isomorphism_search(mhgraph([[1, 2]]), mhgraph([[11, 12], [11, 12]])) == (
        False,
        None,
    )
    assert isomorphism_search(mhgraph([[1, 2]]), mhgraph([[11, 12, 13]])) == (
        False,
        None,
    )


def test_return_all_is_keyword_only() -> None:
    with pytest.raises(TypeError, match="positional argument"):
        isomorphism_search(mhgraph([[1]]), mhgraph([[11]]), False)  # ty: ignore[too-many-positional-arguments]


def test_searches_can_return_all_morphisms() -> None:
    edge: MHGraph = mhgraph([[1, 2]])
    path: MHGraph = mhgraph([[1, 2], [2, 3]])
    assert len(translations(subgraph_search(edge, path, return_all=True))) == 4
    assert len(translations(isomorphism_search(path, path, return_all=True))) == 2


@given(small_mhgraphs, st.permutations(range(1, 5)))
def test_renamed_mhgraphs_are_isomorphic(mhg: MHGraph, names: list[int]) -> None:
    renamed: MHGraph = mhgraph([[names[v - 1] for v in h] for h in mhg.elements()])
    found: bool
    witness: object
    found, witness = isomorphism_search(mhg, renamed)
    assert found
    assert graph_image(cast("Morphism[int]", witness), mhg) == renamed
    assert list(unique_upto_isom([mhg, renamed])) == [mhg]


def test_unique_upto_isom() -> None:
    edge: MHGraph = mhgraph([[1, 2]])
    loop: MHGraph = mhgraph([[1]])
    assert list(unique_upto_isom([edge, loop, mhgraph([[3, 4]]), loop])) == [edge, loop]


def renamed(g: MHGraph, names: list[int]) -> MHGraph:
    """Rename the Vertices 1, 2, ... of a MHGraph."""
    return mhgraph([[names[v - 1] for v in hedge] for hedge in g.elements()])


@given(small_mhgraphs, st.permutations(range(1, 6)))
def test_isomorphic_graphs_have_equal_invariants(g: MHGraph, names: list[int]) -> None:
    assert isomorphism_invariant(renamed(g, names)) == isomorphism_invariant(g)


@given(st.lists(small_mhgraphs, max_size=6), st.permutations(range(1, 6)))
def test_unique_upto_isom_compares_all_pairs_that_matter(
    graphs: list[MHGraph], names: list[int]
) -> None:
    with_copies: list[MHGraph] = [*graphs, *(renamed(g, names) for g in graphs)]

    def isomorphic(first: MHGraph, second: MHGraph) -> bool:
        return isomorphism_search(first, second)[0]

    expected: list[MHGraph] = list(unique_upto_equiv(with_copies, isomorphic))
    assert list(unique_upto_isom(with_copies)) == expected


@given(st.lists(small_mhgraphs, max_size=8))
def test_group_by_invariant(graphs: list[MHGraph]) -> None:
    groups: list[list[MHGraph]] = group_by_invariant(graphs)
    assert sum(map(len, groups)) == len(graphs)
    assert len(groups) == len(set(map(isomorphism_invariant, graphs)))
    assert all(len(set(map(isomorphism_invariant, group))) == 1 for group in groups)
