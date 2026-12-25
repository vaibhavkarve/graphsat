from collections.abc import Callable
from typing import Any

def dispatch(*types: type, **kwargs: object) -> Callable[[Callable[..., object]], Any]: ...
