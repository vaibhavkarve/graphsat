from collections.abc import Iterator
from typing import Any

class NodeMixin:
    parent: Any
    children: Any
    leaves: tuple[Any, ...]

class RenderTree:
    def __init__(self, node: NodeMixin) -> None: ...
    def __iter__(self) -> Iterator[Any]: ...
