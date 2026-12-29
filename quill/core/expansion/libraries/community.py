"""The QUILL community library page: a reviewed list to subscribe from (IW-LIB-5).

The list is one signed file on the QUILL site, beside the update feeds::

    {"libraries": [{"name": "Help desk replies", "description": "...",
                    "address": "https://.../help-desk.inkwell-library.json",
                    "version": "1.4.0"}, ...]}

It is fetched only when the person opens Community Libraries and agrees, it is
verified with the same Ed25519 keys and code as the update feeds, and every
library it lists is a web-address subscription (IW-LIB-4) whose file must be
signed the same way -- "reviewed" means a person at QUILL signed it, not that
it came from a particular site.

wx-free and strict-typed.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from quill.core.expansion.libraries.manifest import LibraryRefusedError
from quill.core.expansion.libraries.web import Getter, fetch_bytes, fetch_signed, validate_address

__all__ = ["COMMUNITY_INDEX", "CommunityLibrary", "fetch_community", "parse_community"]

COMMUNITY_INDEX = "https://community-access.github.io/quill/libraries/index.json"


@dataclass(frozen=True, slots=True)
class CommunityLibrary:
    name: str
    description: str
    address: str
    version: str = ""

    @property
    def row(self) -> str:
        version = f" {self.version}" if self.version else ""
        about = f": {self.description}" if self.description else ""
        return f"{self.name}{version}{about}"


def parse_community(data: bytes) -> list[CommunityLibrary]:
    """The libraries the page lists; an entry without an https address is left out."""
    try:
        raw = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as error:
        raise LibraryRefusedError("The community list could not be read.") from error
    rows = raw.get("libraries") if isinstance(raw, dict) else None
    if not isinstance(rows, list):
        raise LibraryRefusedError("The community list has no libraries in it.")
    found: list[CommunityLibrary] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = " ".join(str(row.get("name", "")).split())
        try:
            address = validate_address(str(row.get("address", "")))
        except LibraryRefusedError:
            continue
        if name:
            found.append(
                CommunityLibrary(
                    name=name,
                    description=" ".join(str(row.get("description", "")).split()),
                    address=address,
                    version=str(row.get("version", "") or ""),
                )
            )
    return found


def fetch_community(
    get: Getter = fetch_bytes, index: str = COMMUNITY_INDEX
) -> list[CommunityLibrary]:
    """Fetch and verify the community list. Call only after the person agreed."""
    return parse_community(fetch_signed(index, get))
