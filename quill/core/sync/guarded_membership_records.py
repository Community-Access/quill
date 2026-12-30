"""Metadata-only guarded Cast membership records, with no episode fields."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.sync.cast_collection_records import LibraryRow

CATEGORY = "cast_guarded_memberships"
DIRECTORY = "QUILL Cast Guarded Memberships"
FORMAT = "quill-cast-guarded-memberships/1"
FALLBACK = "Guarded podcast"


def safe_title(value: str) -> str:
    title = " ".join(value.split())[:200]
    return (
        title
        if title and title.isprintable() and "://" not in title and "@" not in title
        else FALLBACK
    )


def pack(row: LibraryRow) -> dict[str, object]:
    return {
        "category": CATEGORY,
        "address": row.address,
        "source_url": row.source_url,
        "name": row.name,
    }


def parse(raw: dict[str, object]) -> LibraryRow | None:
    from quill.core.podcasts import public_collection_library as store
    from quill.core.sync.cast_collection_records import LibraryRow, public_url

    if set(raw) != {"category", "address", "source_url", "name"}:
        return None
    source, address, name = raw["source_url"], raw["address"], raw["name"]
    if (
        not isinstance(source, str)
        or not isinstance(address, str)
        or not isinstance(name, str)
        or name != safe_title(name)
        or not public_url(source)
        or not public_url(address)
    ):
        return None
    try:
        store.pending_show(source, address, name)
    except store.GuardedLibraryError:
        return None
    return LibraryRow(CATEGORY, address, name, source_url=source)
