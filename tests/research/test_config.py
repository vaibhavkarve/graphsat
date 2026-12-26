from pathlib import Path

import pytest
from loguru import logger

from research import config


def test_files(data_dir: Path) -> None:
    path: Path = config.files("suspects", (5, 3, 8, "Mixed", "Uni"))
    assert path == data_dir / "5_3_8_Mixed_Uni" / "suspects.dat"


@pytest.mark.parametrize(("mixed", "multi"), [("mixed", "Uni"), ("Mixed", "Single")])
def test_logfolder_refuses_unknown_words(mixed: str, multi: str) -> None:
    with pytest.raises(AssertionError):
        config.logfolder((5, 3, 8, mixed, multi))


def test_print_end_message() -> None:
    messages: list[str] = []
    sink: int = logger.add(messages.append, format="{message}")
    config.print_end_message()
    logger.remove(sink)
    assert messages[0].startswith("Total time taken = ")
