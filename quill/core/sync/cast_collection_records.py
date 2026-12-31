"""Portable Cast collection metadata only; no Radio store dependencies."""

from __future__ import annotations

import hashlib
import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from quill.core.sync import guarded_membership_records

_PRIVATE_SUFFIXES = (
    ".local",
    ".localhost",
    ".internal",
    ".home",
    ".lan",
    ".test",
    ".invalid",
    ".onion",
)
_SENSITIVE_PATH = re.compile(r"(?:^|/)(?:token|auth|password|secret|key|private)(?:/|$)", re.I)


def public_url(raw: object) -> str:
    """Conservative syntax-only portability check; never contact the host.

    A public-looking URL isn't proof of authorization. The review names the
    exact addresses before they are written; ambiguous query URLs stay local.
    """
    if not isinstance(raw, str) or not raw or len(raw) > 1024:
        return ""
    if any(ord(c) <= 32 or ord(c) >= 127 or c in "\\" for c in raw):
        return ""
    try:
        parts = urlsplit(raw)
        host = (parts.hostname or "").casefold().rstrip(".")
        if (
            parts.scheme not in ("http", "https")
            or not host
            or parts.username is not None
            or parts.password is not None
            or parts.query
            or parts.fragment
            or "?" in raw
            or "#" in raw
            or _SENSITIVE_PATH.search(parts.path)
            or "%" in parts.path
        ):
            return ""
        _ = parts.port
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if (
                "." not in host
                or host.endswith(_PRIVATE_SUFFIXES)
                or not re.fullmatch(r"[a-z0-9.-]+", host)
                or not re.search(r"[a-z]", host.rsplit(".", 1)[-1])
            ):
                return ""
        else:
            if not address.is_global or address.is_multicast:
                return ""
    except (ValueError, UnicodeError):
        return ""
    return raw


def _text(value: object, limit: int = 240) -> str:
    return (
        value
        if isinstance(value, str) and len(value) <= limit and (not value or value.isprintable())
        else ""
    )


def _key(category: str, identity: str) -> str:
    return f"{category}:" + hashlib.sha256(identity.encode()).hexdigest()


COLLECTION_CATEGORY = "cast_collections"
COLLECTION_DIRECTORY = "QUILL Cast Collections"
COLLECTION_FORMAT = "quill-cast-collections/1"


@dataclass(frozen=True, slots=True)
class LibraryRow:
    category: str
    address: str
    name: str
    alias: str = ""
    folder: str = ""
    order: int = 0
    pinned: bool = False
    source_url: str = ""
    pin_order: int = 0
    publisher: str = ""
    title: str = ""

    @property
    def key(self) -> str:
        identity = self.address
        if self.category == guarded_membership_records.CATEGORY:
            identity = self.source_url + "\0" + identity
        return _key(self.category, identity)

    def to_dict(self) -> dict[str, object]:
        if self.category == guarded_membership_records.CATEGORY:
            return guarded_membership_records.pack(self)
        # Preserve the already-reviewed Cast collection wire format. The two
        # reserved identities are always blank and cannot carry Radio values.
        return {
            "category": self.category,
            "address": self.address,
            "name": self.name,
            "alias": self.alias,
            "folder": self.folder,
            "order": self.order,
            "pinned": self.pinned,
            "source_url": "",
            "pin_order": self.pin_order,
            "portable_id": "",
            "directory_uuid": "",
            "publisher": self.publisher,
            "title": self.title,
        }

    @classmethod
    def from_dict(cls, raw: object) -> LibraryRow | None:
        if not isinstance(raw, dict):
            return None
        if raw.get("category") == guarded_membership_records.CATEGORY:
            return guarded_membership_records.parse(raw)
        if raw.get("category") != COLLECTION_CATEGORY or set(raw) - {
            "category",
            "address",
            "name",
            "alias",
            "folder",
            "order",
            "pinned",
            "source_url",
            "pin_order",
            "portable_id",
            "directory_uuid",
            "publisher",
            "title",
        }:
            return None
        address = public_url(raw.get("address"))
        name = _text(raw.get("name"), 200)
        alias = _text(raw.get("alias"), 200)
        folder = _text(raw.get("folder"), 200)
        publisher = _text(raw.get("publisher", ""), 200)
        title = _text(raw.get("title", ""), 200)
        order, pinned = raw.get("order"), raw.get("pinned")
        pin_order = raw.get("pin_order", order if pinned else 0)
        if (
            not address
            or not name
            or name != raw.get("name")
            or alias != raw.get("alias")
            or folder != raw.get("folder")
            or publisher != raw.get("publisher", "")
            or title != raw.get("title", "")
            or any("@" in text or "://" in text for text in (publisher, title))
            or any(
                raw.get(key, "") != "" for key in ("source_url", "portable_id", "directory_uuid")
            )
            or type(order) is not int
            or not 0 <= order < 256
            or type(pinned) is not bool
            or type(pin_order) is not int
            or not 0 <= pin_order <= 256
        ):
            return None
        return cls(
            COLLECTION_CATEGORY,
            address,
            name,
            alias,
            folder,
            order,
            pinned,
            pin_order=pin_order,
            publisher=publisher,
            title=title,
        )
