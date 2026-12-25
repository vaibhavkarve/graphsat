"""Date the unreleased entries of CHANGELOG.md, as part of a release.

The release workflow runs ``python scripts/changelog.py VERSION DATE``. It moves the entries
under "Unreleased" to a section for the version, and leaves "Unreleased" empty.
"""

import re
import sys
from pathlib import Path

CHANGELOG: Path = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
UNRELEASED: re.Pattern[str] = re.compile(
    r"^## Unreleased\n(?P<entries>.*?)(?=^## |\Z)", re.DOTALL | re.MULTILINE
)
NO_ENTRIES: str = "No changes to how the package behaves."


def release(changelog: str, version: str, date: str) -> str:
    """Move the entries under "Unreleased" to a new section for a version.

    If the version already has a section, because an earlier attempt to release it failed,
    then the entries go to the top of that section.

    Args:
        changelog: the text of the changelog.
        version: the version to release, such as "0.2.1".
        date: the day of the release, such as "2026-12-31".

    Returns:
        The new text of the changelog.

    Raises:
        ValueError: If the changelog has no "Unreleased" section.
    """
    unreleased: re.Match[str] | None = UNRELEASED.search(changelog)
    if unreleased is None:
        raise ValueError('CHANGELOG.md has no "## Unreleased" section.')
    entries: str = unreleased["entries"].strip()
    before: str = changelog[: unreleased.start()] + "## Unreleased\n\n"
    after: str = changelog[unreleased.end() :]
    existing: re.Match[str] | None = re.search(
        rf"^## {re.escape(version)} \(.*\)\n\n", after, re.MULTILINE
    )
    if existing is None:
        section: str = f"## {version} ({date})\n\n{entries or NO_ENTRIES}\n\n"
        return f"{before}{section}{after}".rstrip() + "\n"
    if not entries:
        return changelog
    return f"{before}{after[: existing.end()]}{entries}\n\n{after[existing.end() :]}"


def main(arguments: list[str]) -> None:
    """Update CHANGELOG.md for the version and date in the command's arguments."""
    version: str
    date: str
    version, date = arguments
    CHANGELOG.write_text(release(CHANGELOG.read_text(), version, date))


if __name__ == "__main__":
    main(sys.argv[1:])
