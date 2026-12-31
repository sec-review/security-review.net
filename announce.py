"""Announce a published version in ``src/site.json``: ``python3 announce.py 15.16.0``.

The news are written before the release, with ``"version": "next"``: this gives them their number.
Run by ``.github/workflows/announce.yml`` when the application publishes a release.
"""

import json
import re
import sys

from build import SOURCE

NEXT = "next"
NEWS = 2  # shown on the home page
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")


def announce(site: dict, version: str) -> dict:
    """Return the site data with this version and its news, the last ones only.

    Raises:
        ValueError: If the version is not ``X.Y.Z``, or is older than the one announced.
    """
    if not VERSION.fullmatch(version):
        raise ValueError(f"expected a version X.Y.Z, not {version!r}")
    if _numbers(version) < _numbers(site["version"]):
        raise ValueError(f"{version} is older than {site['version']}, already announced")
    news = [item | {"version": version} if item["version"] == NEXT else item for item in site["news"]]
    return site | {"version": version, "news": news[:NEWS]}


def _numbers(version: str) -> tuple[int, ...]:
    """Return the numbers of a version, to compare it."""
    return tuple(int(number) for number in version.split("."))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 announce.py X.Y.Z")
    file = SOURCE / "site.json"
    try:
        updated = announce(json.loads(file.read_text(encoding="utf-8")), sys.argv[1])
    except ValueError as error:
        sys.exit(f"Not announced: {error}")
    file.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
