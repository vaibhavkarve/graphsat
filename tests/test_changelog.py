import re
from pathlib import Path

import pytest

from scripts import changelog

BEFORE: str = """# Changelog

## Unreleased

### Fixed

- A bug.

## 0.1.0 (2026-01-01)

First version.
"""
RELEASED: str = """# Changelog

## Unreleased

## 0.2.0 (2026-02-03)

### Fixed

- A bug.

## 0.1.0 (2026-01-01)

First version.
"""


def test_release_moves_the_unreleased_entries() -> None:
    assert changelog.release(BEFORE, "0.2.0", "2026-02-03") == RELEASED


def test_release_without_entries_says_so() -> None:
    text: str = changelog.release(RELEASED, "0.2.1", "2026-03-04")
    assert f"## 0.2.1 (2026-03-04)\n\n{changelog.NO_ENTRIES}\n\n## 0.2.0" in text


def test_releasing_a_version_again_changes_nothing() -> None:
    assert changelog.release(RELEASED, "0.2.0", "2026-03-04") == RELEASED


def test_releasing_a_version_again_adds_new_entries() -> None:
    more: str = RELEASED.replace("## Unreleased\n", "## Unreleased\n\n- More.\n")
    expected: str = RELEASED.replace("(2026-02-03)\n\n", "(2026-02-03)\n\n- More.\n\n")
    assert changelog.release(more, "0.2.0", "2026-03-04") == expected


def test_release_of_the_first_version() -> None:
    text: str = changelog.release("## Unreleased\n\n- New.\n", "1.0.0", "2026-02-03")
    assert text == "## Unreleased\n\n## 1.0.0 (2026-02-03)\n\n- New.\n"


def test_release_needs_an_unreleased_section() -> None:
    with pytest.raises(ValueError, match="Unreleased"):
        changelog.release("# Changelog\n", "0.2.0", "2026-02-03")


def test_main_updates_the_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file: Path = tmp_path / "CHANGELOG.md"
    file.write_text(BEFORE)
    monkeypatch.setattr(changelog, "CHANGELOG", file)
    changelog.main(["0.2.0", "2026-02-03"])
    assert file.read_text() == RELEASED


def test_the_changelog_can_be_released() -> None:
    text: str = changelog.release(changelog.CHANGELOG.read_text(), "9999.0.0", "2026-02-03")
    assert re.search(r"^## 9999\.0\.0 \(2026-02-03\)$", text, re.MULTILINE)
