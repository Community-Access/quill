"""The Audiobookshelf servers the listener connected, and their sign-ins.

Two halves, kept apart on purpose:

* **The list** -- name, address, account name, the plain-http warning answer
  and any pinned certificate -- is ordinary data in
  ``<data>/audiobookshelf/servers.json``, written atomically. None of it is
  secret: a certificate is public by design.
* **The token** (and a refresh token, on newer servers) lives in Windows'
  credential store, sealed to this Windows user, exactly like Radio's
  scrobbling tokens (:mod:`quill.core.radio.radio_credentials`). It is never
  in a settings file, so a synced or copied data folder carries no sign-in,
  and a computer with no credential store keeps nothing rather than writing
  it somewhere less safe.

wx-free, strict-typed.
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from quill.core.audiobookshelf.address import ServerAddress
from quill.core.audiobookshelf.client import Credentials

__all__ = [
    "SavedServer",
    "ServerStore",
    "delete_credentials",
    "load_credentials",
    "save_credentials",
    "store_dir",
]

_FILE = "servers.json"
_LOCK = threading.Lock()
_TARGET = "quill:audiobookshelf:{id}:{kind}"


def store_dir(data_dir: Path) -> Path:
    return data_dir / "audiobookshelf"


@dataclass(frozen=True, slots=True)
class SavedServer:
    """One connected server, as saved -- never with its token."""

    id: str
    name: str
    scheme: str
    host: str
    port: int
    prefix: str = ""
    local_by_dns: bool = False
    user_name: str = ""
    #: The listener answered Yes to the one-time plain-http warning.
    plain_http_ok: bool = False
    #: A certificate the listener chose to trust (PEM), or "".
    pinned_pem: str = ""
    #: True once the server refused the saved token; cleared by Sign In Again.
    sign_in_needed: bool = False

    @property
    def address(self) -> ServerAddress:
        return ServerAddress(self.scheme, self.host, self.port, self.prefix, self.local_by_dns)

    @property
    def base_url(self) -> str:
        return self.address.base_url

    @classmethod
    def new(cls, name: str, address: ServerAddress, **fields: Any) -> SavedServer:
        return cls(
            id=uuid.uuid4().hex,
            name=name.strip() or address.host,
            scheme=address.scheme,
            host=address.host,
            port=address.port,
            prefix=address.prefix,
            local_by_dns=address.local_by_dns,
            **fields,
        )

    def at(self, address: ServerAddress) -> SavedServer:
        """The same server at an updated address (an https upgrade)."""
        return replace(
            self,
            scheme=address.scheme,
            host=address.host,
            port=address.port,
            prefix=address.prefix,
            local_by_dns=address.local_by_dns,
        )


def _from_dict(row: object) -> SavedServer | None:
    if not isinstance(row, dict):
        return None
    try:
        server = SavedServer(
            id=str(row["id"]),
            name=str(row.get("name", "")),
            scheme=str(row.get("scheme", "https")),
            host=str(row["host"]),
            port=int(row.get("port", 443)),
            prefix=str(row.get("prefix", "")),
            local_by_dns=bool(row.get("local_by_dns", False)),
            user_name=str(row.get("user_name", "")),
            plain_http_ok=bool(row.get("plain_http_ok", False)),
            pinned_pem=str(row.get("pinned_pem", "")),
            sign_in_needed=bool(row.get("sign_in_needed", False)),
        )
    except (KeyError, TypeError, ValueError):
        return None
    if server.scheme not in ("http", "https") or not server.id or not server.host:
        return None
    return server


class ServerStore:
    """The saved list. Every method reads or writes the file whole."""

    def __init__(self, data_dir: Path) -> None:
        self._path = store_dir(data_dir) / _FILE

    def load(self) -> list[SavedServer]:
        from quill.core.storage import read_json

        data = read_json(self._path, {})
        rows = data.get("servers") if isinstance(data, dict) else None
        found = [s for s in (_from_dict(r) for r in rows or []) if s is not None]
        return found

    def get(self, server_id: str) -> SavedServer | None:
        return next((s for s in self.load() if s.id == server_id), None)

    def _write(self, servers: list[SavedServer]) -> None:
        from quill.core.storage import write_json_atomic

        write_json_atomic(self._path, {"version": 1, "servers": [asdict(s) for s in servers]})

    def put(self, server: SavedServer) -> None:
        """Add *server*, or replace the saved one with the same id."""
        with _LOCK:
            servers = self.load()
            for index, existing in enumerate(servers):
                if existing.id == server.id:
                    servers[index] = server
                    break
            else:
                servers.append(server)
            self._write(servers)

    def remove(self, server_id: str) -> SavedServer | None:
        """Forget a server and its sign-in. Returns what was removed."""
        with _LOCK:
            servers = self.load()
            gone = next((s for s in servers if s.id == server_id), None)
            if gone is None:
                return None
            self._write([s for s in servers if s.id != server_id])
        delete_credentials(server_id)
        return gone

    def mark_sign_in_needed(self, server_id: str, needed: bool = True) -> None:
        server = self.get(server_id)
        if server is not None and server.sign_in_needed != needed:
            self.put(replace(server, sign_in_needed=needed))


# -- the token, in Windows' credential store -------------------------------------


def _load_secret(target: str) -> str:
    try:
        from quill.platform.windows.credential_manager import load_generic_credential
    except ImportError:
        return ""
    try:
        found = load_generic_credential(target)
    except (OSError, ValueError, RuntimeError):  # pragma: no cover - platform dependent
        return ""
    return str(getattr(found, "secret", "") or "").strip() if found is not None else ""


def _save_secret(target: str, secret: str) -> bool:
    try:
        from quill.platform.windows.credential_manager import (
            delete_generic_credential,
            save_generic_credential,
        )
    except ImportError:
        return False
    try:
        if secret.strip():
            save_generic_credential(target, secret.strip())
        else:
            delete_generic_credential(target)
    except (OSError, ValueError, RuntimeError):  # pragma: no cover - platform dependent
        return False
    return True


def load_credentials(server_id: str) -> Credentials | None:
    """The stored sign-in for *server_id*, or ``None``."""
    token = _load_secret(_TARGET.format(id=server_id, kind="token"))
    if not token:
        return None
    refresh = _load_secret(_TARGET.format(id=server_id, kind="refresh"))
    from quill.stability.redaction import remember_secret

    remember_secret(token)
    remember_secret(refresh)
    return Credentials(token, refresh)


def save_credentials(server_id: str, credentials: Credentials) -> bool:
    """Store the sign-in. False when the credential store refused it."""
    ok = _save_secret(_TARGET.format(id=server_id, kind="token"), credentials.token)
    ok = (
        _save_secret(_TARGET.format(id=server_id, kind="refresh"), credentials.refresh_token) and ok
    )
    return ok


def delete_credentials(server_id: str) -> None:
    _save_secret(_TARGET.format(id=server_id, kind="token"), "")
    _save_secret(_TARGET.format(id=server_id, kind="refresh"), "")
