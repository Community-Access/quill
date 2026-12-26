"""Catalogues you add yourself -- the payoff for building on OPDS.

OPDS is an open, decentralised standard: a catalogue is a URL, and any library
that publishes one can be searched by any client that speaks it. That is the
whole reason the ebook half was built on OPDS rather than on a provider-by-
provider adapter, and this is where the payoff lands.

A personal Calibre library on the machine down the hall, a school's repository, a
nonprofit accessible-book collection, a community catalogue -- each is a URL and
a name, and none of them needs a QUILL release to become searchable.

Three rules:

* **HTTPS by default; plain HTTP only as a recorded opt-in** (#4699 D111). A
  catalogue on a home network is often plain HTTP, and refusing those outright
  would rule out exactly the personal-library case this feature exists for. So
  ``http://`` is accepted only when the caller passes ``allow_http=True`` (the
  UI asks the person to confirm), only for a host that is the user's own
  machine or on a private network, and never with a user name or password in
  the address. The record **remembers the opt-in** (``allow_http``) and that it
  is not encrypted, which the UI says on the row. A public host over plain
  HTTP is refused, and a stored one that does not meet this is not searched.
* **Nothing is fetched by adding one.** Adding a catalogue writes a name and an
  address. It is searched when a search runs, like every other source.
* **A catalogue can be turned off without being forgotten.** ``enabled`` exists
  so a slow or unreachable one stops slowing every search down without somebody
  having to re-type its address later.

Stored as atomic JSON beside the rest of QUILL's data
(``core.storage.write_json_atomic``), like every other user-owned list.

wx-free, strict-typed.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from quill.core.storage import write_json_atomic

_FILENAME = "library_catalogs.json"

#: The catalogues QUILL ships knowing about. Not stored, so an upgrade that adds
#: one gets it, and somebody who deleted one does not have it silently return:
#: a built-in is disabled by id in the stored file rather than removed from here.
BUILTIN_CATALOGS: dict[str, str] = {
    "standard-ebooks": "https://standardebooks.org/feeds/opds/all",
    "feedbooks": "https://catalog.feedbooks.com/catalog/public_domain.atom",
}


@dataclass(slots=True)
class Catalog:
    """One OPDS catalogue: what it is called and where it lives."""

    id: str
    name: str
    url: str
    enabled: bool = True
    #: The person agreed to an unencrypted (``http://``) address for this one.
    allow_http: bool = False

    @property
    def is_encrypted(self) -> bool:
        return self.url.strip().lower().startswith("https://")

    @property
    def display(self) -> str:
        """The row: the name, and the one caveat worth hearing."""
        if not self.enabled:
            return f"{self.name} (switched off)"
        if not self.is_encrypted:
            if not self.is_permitted:
                return (
                    f"{self.name} -- not searched: plain http is only allowed on your own network"
                )
            return f"{self.name} -- not an encrypted connection"
        return self.name

    @property
    def is_permitted(self) -> bool:
        """Whether a search may visit this address under the HTTPS policy."""
        return self.is_encrypted or (self.allow_http and address_problem(self.url, True) == "")

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "enabled": self.enabled,
        }
        if self.allow_http:
            data["allow_http"] = True
        return data

    @classmethod
    def from_dict(cls, data: object) -> Catalog | None:
        if not isinstance(data, dict):
            return None
        catalog_id = str(data.get("id", "")).strip()
        url = str(data.get("url", "")).strip()
        if not catalog_id or not url:
            return None
        return cls(
            id=catalog_id,
            name=str(data.get("name", "")).strip() or catalog_id,
            url=url,
            enabled=_flag(data.get("enabled", True)),
            # A record saved before the opt-in existed was added knowing the row
            # said "not an encrypted connection"; keep it working. address_problem
            # still refuses a public host or embedded credentials at search time.
            allow_http=_flag(data.get("allow_http", url.lower().startswith("http://"))),
        )


def _flag(value: object) -> bool:
    """A stored yes/no. ``bool("false")`` is True, so a hand-edited or imported
    file that said no to plain http was read as the opt-in (#4699 D111)."""
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "on", "1")
    return value is True or (isinstance(value, int) and value == 1)


def is_supported_url(url: str) -> bool:
    """Whether *url* is an address this can even try.

    Deliberately permissive about the scheme and strict about everything else:
    a ``file://`` or a bare path would make a catalogue address into a way to
    read the disk, and that is not what adding a library should be able to do.
    """
    text = str(url or "").strip().lower()
    return text.startswith(("https://", "http://")) and len(text) > len("https://")


def _is_private_host(host: str) -> bool:
    """Whether *host* is this machine or on a private network, by its spelling.

    No DNS lookup happens (nothing is fetched by adding a catalogue): a literal
    address must be loopback, private or link-local, and a name must be
    ``localhost``, a ``.local``/``.lan``/``.home.arpa`` name, or a single label
    such as ``calibre-box`` (a LAN machine name).
    """
    name = host.strip("[]").lower().rstrip(".")
    if not name:
        return False
    try:
        address = ipaddress.ip_address(name)
    except ValueError:
        return (
            name == "localhost"
            or name.endswith((".localhost", ".local", ".lan", ".home.arpa", ".internal"))
            or "." not in name
        )
    return address.is_loopback or address.is_private or address.is_link_local


def address_problem(url: str, allow_http: bool) -> str:
    """Why *url* may not be used under the HTTPS policy, or ``""`` when it may."""
    text = str(url or "").strip()
    if not is_supported_url(text):
        return "That is not an address QUILL can use. An OPDS catalog address starts with https://."
    parts = urlsplit(text)
    if parts.scheme.lower() == "https":
        return ""
    if not allow_http:
        return "Plain http:// catalogs are off unless you allow one. Use https:// if you can."
    if parts.username is not None or parts.password is not None:
        return "A user name or password is never sent over plain http. Remove it from the address."
    if not _is_private_host(parts.hostname or ""):
        return (
            "Plain http:// is only allowed for a catalog on your own computer or home network. "
            "This address is on the internet, so it needs https://."
        )
    return ""


def catalogs_path(data_dir: Path | str) -> Path:
    return Path(data_dir) / _FILENAME


def load(data_dir: Path | str) -> list[Catalog]:
    """Every catalogue: the built-ins, then whatever has been added.

    A stored record for a built-in id overrides it, which is how a built-in gets
    switched off without being deleted from the code.
    """
    import json

    stored: list[Catalog] = []
    path = catalogs_path(data_dir)
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = []
        if isinstance(raw, list):
            stored = [c for c in (Catalog.from_dict(item) for item in raw) if c is not None]

    by_id = {catalog.id: catalog for catalog in stored}
    result: list[Catalog] = []
    for catalog_id, url in BUILTIN_CATALOGS.items():
        override = by_id.pop(catalog_id, None)
        result.append(
            override
            if override is not None
            else Catalog(id=catalog_id, name=_builtin_name(catalog_id), url=url)
        )
    result.extend(by_id.values())
    return result


def save(data_dir: Path | str, catalogs: list[Catalog]) -> None:
    """Persist *catalogs*. Atomic, like every other list QUILL owns."""
    write_json_atomic(catalogs_path(data_dir), [c.to_dict() for c in catalogs])


def add(
    catalogs: list[Catalog], *, name: str, url: str, allow_http: bool = False
) -> Catalog | None:
    """Add one, or ``None`` when the address is unusable, refused or already here.

    An ``http://`` address needs ``allow_http=True`` and a host on the person's
    own network; see :func:`address_problem` for the wording of a refusal.
    """
    address = str(url or "").strip()
    if address_problem(address, allow_http):
        return None
    if any(existing.url.rstrip("/") == address.rstrip("/") for existing in catalogs):
        return None
    catalog = Catalog(
        id=_slug(name or address),
        name=str(name or "").strip() or address,
        url=address,
        allow_http=allow_http and address.lower().startswith("http://"),
    )
    catalogs.append(catalog)
    return catalog


def remove(catalogs: list[Catalog], catalog_id: str) -> bool:
    """Remove one that was added. A built-in is switched off instead.

    Removing a built-in from the list would only bring it back on the next
    launch, since the built-ins are code rather than data -- so the honest
    action for one of those is to disable it, and this says which it did.
    """
    for index, catalog in enumerate(catalogs):
        if catalog.id != catalog_id:
            continue
        if catalog.id in BUILTIN_CATALOGS:
            catalog.enabled = False
            return False
        catalogs.pop(index)
        return True
    return False


def enabled_urls(catalogs: list[Catalog]) -> dict[str, str]:
    """``{id: url}`` for every catalogue a search should actually visit."""
    return {
        catalog.id: catalog.url
        for catalog in catalogs
        if catalog.enabled and catalog.url and catalog.is_permitted
    }


def switched_off(catalogs: list[Catalog]) -> set[str]:
    """The ids of built-in catalogues switched off, which a search must leave out.

    ``enabled_urls`` alone cannot say so: the search merges these with its own
    list of built-ins, so a switched-off one was still searched while the
    Catalogs window said it would not be.
    """
    return {c.id for c in catalogs if c.id in BUILTIN_CATALOGS and not c.enabled}


def _builtin_name(catalog_id: str) -> str:
    return {
        "standard-ebooks": "Standard Ebooks",
        "feedbooks": "Feedbooks (public domain)",
    }.get(catalog_id, catalog_id)


def _slug(text: str) -> str:
    import re

    slug = re.sub(r"[^a-z0-9]+", "-", str(text).strip().lower()).strip("-")
    return slug or "catalog"
