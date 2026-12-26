from collections.abc import Iterator, Mapping
from typing import cast

import pytest
from hypothesis import given
from hypothesis import strategies as st

from graphsat.graph import Vertex, vertex
from graphsat.mhgraph import HGraph, MHGraph, hgraph, mhgraph
from graphsat.morphism import (
    InjectiveVertexMap,
    Morphism,
    VertexMap,
    generate_vertexmaps,
    graph_image,
    injective_vertexmap,
    isomorphism_search,
    morphism,
    subgraph_search,
    unique_upto_isom,
    vertexmap,
)
from tests.conftest import small_mhgraphs


def injective(
    vmap: Mapping[Vertex, Vertex], hgraph1: HGraph, hgraph2: HGraph
) -> InjectiveVertexMap | None:
    return injective_vertexmap(cast(VertexMap, vertexmap(vmap, hgraph1, hgraph2)))


def homomorphism(
    vmap: Mapping[Vertex, Vertex], hgraph1: HGraph, hgraph2: HGraph
) -> Morphism | None:
    return morphism(cast(InjectiveVertexMap, injective(vmap, hgraph1, hgraph2)))


def translations(result: tuple[bool, object]) -> list[dict[Vertex, Vertex]]:
    """The translations of a search with `return_all=True` that found something."""
    return [morph.translation for morph in cast(Iterator[Morphism], result[1])]


def test_vertexmap() -> None:
    assert vertexmap(
        {vertex(1): vertex(11), vertex(2): vertex(12)},
        hgraph([[1, 2]]),
        hgraph([[11, 12, 13], [3, 2]]),
    )
    assert vertexmap(
        {vertex(1): vertex(11), vertex(2): vertex(12)},
        hgraph([[1, 2], [1, 2]]),
        hgraph([[11, 12], [4, 2]]),
    )
    assert vertexmap({vertex(1): vertex(2), vertex(2): vertex(1)}, hgraph([[1, 2]]))
    assert vertexmap({vertex(1): vertex(2)}, hgraph([[1]]), hgraph([[2]]))
    assert vertexmap({vertex(1): vertex(2), vertex(2): vertex(1)}, hgraph([[1, 2, 3]])) is None
    assert vertexmap({vertex(1): vertex(11), vertex(2): vertex(12)}, hgraph([[1, 2]])) is None
    assert vertexmap({}, hgraph([[1, 2], [3, 4]])) is None


def test_injective_vertexmap() -> None:
    assert injective_vertexmap(
        cast(
            VertexMap,
            vertexmap(
                {vertex(1): vertex(11), vertex(2): vertex(12)},
                hgraph([[1, 2], [1, 2]]),
                hgraph([[11, 12], [3, 2]]),
            ),
        )
    )
    assert injective_vertexmap(
        cast(
            VertexMap,
            vertexmap({vertex(1): vertex(2), vertex(2): vertex(1)}, hgraph([[1, 2]])),
        )
    )
    assert injective_vertexmap(
        cast(VertexMap, vertexmap({vertex(1): vertex(1)}, hgraph([[1]])))
    )


def test_collapsing_vertexmap_is_not_injective() -> None:
    assert (
        injective(
            {vertex(1): vertex(1), vertex(2): vertex(1)}, hgraph([[1, 2]]), hgraph([[1]])
        )
        is None
    )


def test_graph_image() -> None:
    assert graph_image(
        cast(
            InjectiveVertexMap,
            injective(
                {vertex(11): vertex(1), vertex(12): vertex(2)},
                hgraph([[11], [11, 12]]),
                hgraph([[1, 2]]),
            ),
        ),
        mhgraph([[11], [11, 12]]),
    ) == mhgraph([[1], [1, 2]])

    assert graph_image(
        cast(
            InjectiveVertexMap,
            injective(
                {vertex(11): vertex(1), vertex(12): vertex(2), vertex(13): vertex(3)},
                hgraph([[13, 11, 12], [11, 13], [12]]),
                hgraph([[1, 2, 3]]),
            ),
        ),
        mhgraph([[13, 11, 12], [11, 13], [12]]),
    ) == mhgraph([[2], [1, 3], [1, 2, 3]])

    assert graph_image(
        cast(
            InjectiveVertexMap,
            injective(
                {vertex(11): vertex(1), vertex(12): vertex(2)},
                hgraph([[11, 12], [11, 12]]),
                hgraph([[1, 2]]),
            ),
        ),
        mhgraph([[11, 12], [11, 12]]),
    ) == mhgraph([[1, 2], [1, 2]])


def test_morphism() -> None:
    assert homomorphism(
        {vertex(11): vertex(1), vertex(12): vertex(2)},
        hgraph([[11, 12]]),
        hgraph([[1, 2]]),
    )
    assert homomorphism(
        {vertex(11): vertex(1), vertex(12): vertex(2)},
        hgraph([[11, 12], [11, 12]]),
        hgraph([[1, 2]]),
    )
    assert homomorphism(
        {vertex(11): vertex(1), vertex(12): vertex(2), vertex(13): vertex(3)},
        hgraph([[11, 12], [12, 13]]),
        hgraph([[1, 2], [2, 3]]),
    )
    assert not homomorphism(
        {vertex(11): vertex(1), vertex(12): vertex(3), vertex(13): vertex(2)},
        hgraph([[11, 12], [12, 13]]),
        hgraph([[1, 2], [2, 3]]),
    )


def test_generate_vertexmaps() -> None:
    assert injective(
        {vertex(1): vertex(11), vertex(2): vertex(12)},
        hgraph([[1, 2], [1, 2]]),
        hgraph([[11, 12], [11, 12]]),
    ) in list(
        generate_vertexmaps(
            hgraph([[1, 2], [1, 2]]), hgraph([[11, 12], [11, 12]]), injective=True
        )
    )
    assert injective(
        {vertex(1): vertex(12), vertex(2): vertex(11)},
        hgraph([[1, 2], [1, 2]]),
        hgraph([[11, 12], [11, 12]]),
    ) in list(
        generate_vertexmaps(
            hgraph([[1, 2], [1, 2]]), hgraph([[11, 12], [11, 12]]), injective=True
        )
    )
    assert vertexmap(
        {vertex(1): vertex(11), vertex(2): vertex(11)},
        hgraph([[1, 2], [1, 2]]),
        hgraph([[11, 12], [11, 12]]),
    ) not in list(
        generate_vertexmaps(
            hgraph([[1, 2], [1, 2]]), hgraph([[11, 12], [11, 12]]), injective=True
        )
    )
    assert vertexmap(
        {vertex(1): vertex(11), vertex(2): vertex(11)},
        hgraph([[1, 2], [1, 2]]),
        hgraph([[11, 12], [11, 12]]),
    ) in list(
        generate_vertexmaps(
            hgraph([[1, 2], [1, 2]]), hgraph([[11, 12], [11, 12]]), injective=False
        )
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
    assert (
        cast(
            Morphism, subgraph_search(mhgraph(mhg1), mhgraph(mhg2), return_all=False)[1]
        ).translation
        in translation
    )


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
    assert cast(
        Morphism, isomorphism_search(mhgraph([[1]]), mhgraph([[11]]))[1]
    ).translation == {1: 11}
    assert cast(
        Morphism, isomorphism_search(mhgraph([[1], [2]]), mhgraph([[11], [12]]))[1]
    ).translation in [{1: 11, 2: 12}, {1: 12, 2: 11}]
    assert cast(
        Morphism, isomorphism_search(mhgraph([[1, 2]]), mhgraph([[11, 12]]))[1]
    ).translation in [{1: 11, 2: 12}, {1: 12, 2: 11}]
    assert cast(
        Morphism,
        isomorphism_search(mhgraph([[1, 2], [1]]), mhgraph([[11], [11, 12]]))[1],
    ).translation == {1: 11, 2: 12}
    assert cast(
        Morphism,
        isomorphism_search(mhgraph([[1, 2], [1, 2]]), mhgraph([[11, 12], [11, 12]]))[1],
    ).translation in [{1: 11, 2: 12}, {1: 12, 2: 11}]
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


def test_generate_vertexmaps_to_itself() -> None:
    assert len(list(generate_vertexmaps(hgraph([[1, 2, 3]])))) == 6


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
    assert graph_image(cast(Morphism, witness), mhg) == renamed
    assert list(unique_upto_isom([mhg, renamed])) == [mhg]


def test_unique_upto_isom() -> None:
    edge: MHGraph = mhgraph([[1, 2]])
    loop: MHGraph = mhgraph([[1]])
    assert list(unique_upto_isom([edge, loop, mhgraph([[3, 4]]), loop])) == [edge, loop]
