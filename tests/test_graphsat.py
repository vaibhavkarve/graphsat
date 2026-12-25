import importlib.metadata

from graphsat import __version__


def test_version() -> None:
    assert __version__ == importlib.metadata.version("graphsat")
