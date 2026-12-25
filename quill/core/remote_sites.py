"""Saved remote-site profiles for the File > Open from Remote menu (issue #154).

This is the cross-protocol site manager. The existing
:mod:`quill.core.ssh.sites` covers the *edit-over-SSH* path (File > SSH) with
its own profile store (``ssh_sites.json``); the two are deliberately
separate:

========================  ==============================  ===================================
Property                  File > SSH (#139)               File > Open from Remote (#154-#157)
========================  ==============================  ===================================
Use case                  Linux admin / config editing    Convenience file retrieval (FTP,
                                                        SFTP, WebDAV, S3) for writers
Authentication            Password (memory), agent,       Password (DPAPI-persisted). Key/agent
                          .ppk, SecureCRT, ssh.com key    users go through File > SSH instead
Host-key policy           Per-site, ``paramiko.Reject``   FTP: n/a. SFTP: ``RejectPolicy`` by
                          default, ``trust_first_use``    default with ``trust_first_use`` per
                          per setting                     setting
Credential storage        Memory only; nothing on disk    DPAPI (Windows) / macOS Keychain
                                                        fallback. Never plaintext.
Storage file              ``ssh_sites.json``              ``remote_sites.json``
UI entry                  File > SSH submenu              File > Open from Remote...
========================  ==============================  ===================================

A :class:`RemoteSite` carries protocol-agnostic fields (``id``, ``name``,
``host``, ``port``, ``username``, ``root_dir``, ``trust_first_use``) plus an
``extra: dict[str, str]`` field that holds protocol-specific metadata (S3
bucket, WebDAV base path, S3 endpoint URL, ...). Keeping the extras as a flat
string-string dict means a new transport (issue #156 WebDAV, #157 S3) only
adds a key to ``extra``; the shared dataclass and the shared store do not
change.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.paths import app_data_dir
from quill.core.storage import (
    StoreUnreadableError,
    read_json,
    read_json_strict,
    write_json_atomic,
)

# Protocol identifiers. ``extra`` keys are conventionally prefixed with the
# protocol name (e.g. ``s3_bucket``, ``webdav_base``) so the dialog UI can
# render only the fields a given protocol actually needs.
PROTOCOL_FTP = "ftp"
PROTOCOL_SFTP = "sftp"
PROTOCOL_WEBDAV = "webdav"
PROTOCOL_S3 = "s3"
_VALID_PROTOCOLS = frozenset({PROTOCOL_FTP, PROTOCOL_SFTP, PROTOCOL_WEBDAV, PROTOCOL_S3})

DEFAULT_PORTS: dict[str, int] = {
    PROTOCOL_FTP: 21,
    PROTOCOL_SFTP: 22,
    PROTOCOL_WEBDAV: 443,
    PROTOCOL_S3: 443,
}

_SITES_FILENAME = "remote_sites.json"
_SECRET_TARGET_PREFIX = "QUILL:remote-site:"
_SECRETS_FILENAME = "remote-site-secrets.json"
_MAX_PORT = 65535
_TRUE_WORDS = frozenset({"true", "yes", "on", "1"})


class RemoteSecretError(CodedError):
    """A site's password could not be put in, or removed from, protected storage.

    Raised instead of trying somewhere less safe: the password is then simply
    not saved, and the caller says so (#4711 B01).
    """

    code = "QUILL-REMOTE-SECRET-STORE"


def _read_port(value: Any) -> int:
    """A saved port as a number, or 0 (the protocol's own port) when it is not one.

    A hand-edited ``"abc"``, ``1e999``, ``true`` or 70000 used to hide the
    whole site; the next save then wrote the list back without it (#4714 row
    29). The site now loads on its protocol's usual port.
    """

    if isinstance(value, bool) or value is None:
        return 0
    try:
        port = int(str(value).strip()) if isinstance(value, str) else int(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return port if 0 < port <= _MAX_PORT else 0


def _read_flag(value: Any) -> bool:
    """A saved yes/no. ``bool("false")`` is True, which is how a file that said
    not to trust a new host key was read as saying to trust it (#4714 row 29).
    Anything that is not plainly yes is no: the safe reading for this switch.
    """

    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value == 1
    if isinstance(value, str):
        return value.strip().lower() in _TRUE_WORDS
    return False


def _read_text(value: Any) -> str:
    return "" if value is None or isinstance(value, (dict, list)) else str(value).strip()


def default_port(protocol: str) -> int:
    """Return the conventional default port for a protocol (21/22/443/443)."""

    return DEFAULT_PORTS.get(protocol, 0)


@dataclass(slots=True)
class RemoteSite:
    """A saved remote-site profile.

    The ``password`` field is *not* persisted to disk. It is only used at the
    prompt boundary (``_prompt_for_password``) and is handed to a transport
    via a sidecar :class:`RemoteSiteSecrets` lookup. Persisted passwords live
    in DPAPI / macOS Keychain (see :func:`save_password`).
    """

    id: str
    name: str
    protocol: str
    host: str = ""
    port: int = 0
    username: str = ""
    root_dir: str = ""
    trust_first_use: bool = False
    extra: dict[str, str] = field(default_factory=dict)

    def normalised(self) -> RemoteSite:
        """Return a copy with the protocol/port/host/id normalised."""

        protocol = self.protocol.strip().lower() if self.protocol else PROTOCOL_FTP
        if protocol not in _VALID_PROTOCOLS:
            protocol = PROTOCOL_FTP
        port = _read_port(self.port) or default_port(protocol)
        site_id = (self.id or self.name).strip() or protocol
        # ``extra`` is a string-string dict; coerce non-string values to keep
        # JSON round-trips lossless. Booleans, ints, and bytes are common in
        # the editor settings layer; here we normalise to strings so the JSON
        # snapshot is portable across the macOS/Windows edit-in-place flow.
        cleaned_extra: dict[str, str] = {}
        for raw_key, raw_value in (self.extra or {}).items():
            key = str(raw_key).strip()
            if not key:
                continue
            cleaned_extra[key] = "" if raw_value is None else str(raw_value)
        return RemoteSite(
            id=site_id,
            name=self.name.strip() or site_id,
            protocol=protocol,
            host=self.host.strip(),
            port=port,
            username=self.username.strip(),
            root_dir=self.root_dir.strip(),
            trust_first_use=_read_flag(self.trust_first_use),
            extra=cleaned_extra,
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly representation (used by :func:`save_sites`)."""

        site = self.normalised()
        return {
            "id": site.id,
            "name": site.name,
            "protocol": site.protocol,
            "host": site.host,
            "port": site.port,
            "username": site.username,
            "root_dir": site.root_dir,
            "trust_first_use": site.trust_first_use,
            "extra": dict(site.extra),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RemoteSite:
        raw_extra = data.get("extra", {})
        if not isinstance(raw_extra, dict):
            raw_extra = {}
        return cls(
            id=_read_text(data.get("id")),
            name=_read_text(data.get("name")),
            protocol=_read_text(data.get("protocol")) or PROTOCOL_FTP,
            host=_read_text(data.get("host")),
            port=_read_port(data.get("port")),
            username=_read_text(data.get("username")),
            root_dir=_read_text(data.get("root_dir")),
            trust_first_use=_read_flag(data.get("trust_first_use")),
            extra={
                str(key): "" if value is None else str(value) for key, value in raw_extra.items()
            },
        )


def _sites_path() -> Path:
    return Path(app_data_dir()) / _SITES_FILENAME


def load_sites(*, for_change: bool = False) -> list[RemoteSite]:
    """Return saved sites sorted by friendly name (case-insensitive).

    One hand-edited row (a port of ``"abc"``, a name that is a number) still
    loads, on its protocol's usual port, and never costs the rest of the list. With
    *for_change*, a file that exists but could not be read or holds no list
    raises :class:`StoreUnreadableError` instead of reading as empty, so a save
    never writes over it (#2764, family #3843).
    """

    path = _sites_path()
    raw = (
        read_json_strict(path, [], expected_type=(dict, list))
        if for_change
        else read_json(path, [])
    )
    # Accept the versioned envelope {"schema_version", "sites": [...]} and the
    # legacy bare list, so old files keep loading.
    items = raw.get("sites", []) if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        if for_change:
            raise StoreUnreadableError(
                f"{path.name} is damaged; it was left as it is.", damaged=True
            )
        return []
    sites: list[RemoteSite] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            site = RemoteSite.from_dict(item).normalised()
        except (TypeError, ValueError, OverflowError):
            continue
        if site.id:
            sites.append(site)
    return sorted(sites, key=lambda site: site.name.lower())


def save_sites(sites: list[RemoteSite]) -> None:
    """Persist ``sites`` to the JSON store under the app-data directory."""

    payload = {"schema_version": 1, "sites": [site.to_dict() for site in sites]}
    base = app_data_dir()
    write_json_atomic(_sites_path(), payload, base=base)


def upsert_site(site: RemoteSite) -> list[RemoteSite]:
    """Add ``site`` or replace an existing one with the same id. Returns the new list."""

    normalised = site.normalised()
    if not normalised.id:
        raise ValueError("RemoteSite.id is required")
    others = [existing for existing in load_sites(for_change=True) if existing.id != normalised.id]
    others.append(normalised)
    save_sites(others)
    return load_sites()


def unique_site_id(wanted: str, existing_ids: set[str]) -> str:
    """Return ``wanted`` if free, else ``wanted-2``, ``wanted-3``, ... (never an existing id)."""

    base = wanted.strip() or "site"
    if base not in existing_ids:
        return base
    counter = 2
    while f"{base}-{counter}" in existing_ids:
        counter += 1
    return f"{base}-{counter}"


def save_site_with_password(
    site: RemoteSite,
    password: str,
    *,
    previous: RemoteSite | None = None,
    forget_password: bool = False,
) -> RemoteSite:
    """Save a site from the editor without crossing credentials between sites.

    A *new* site (``previous`` is None) never takes over an existing site's id,
    so it cannot replace that site or inherit the password stored under it.
    When an existing site is edited and the host, port, protocol or user
    changed without a new password, the old password is dropped: it was saved
    for a different server and must not be sent to this one. *forget_password*
    is the person emptying the password box of a site that had one. Returns the
    site as saved (its id may differ from the one passed in).

    The site is saved first. If its password then cannot be put in protected
    storage, :class:`RemoteSecretError` is raised with the site already saved
    and no password stored anywhere (#4711 B01).
    """

    if previous is None:
        taken = {existing.id for existing in load_sites(for_change=True)}
        site.id = unique_site_id(site.id or site.name, taken)
    upsert_site(site)  # first: a refused save must not have cost the password
    moved = previous is not None and (
        previous.host.strip().lower() != site.host.strip().lower()
        or previous.port != site.port
        or previous.protocol != site.protocol
        or previous.username.strip() != site.username.strip()
    )
    if not password and (previous is None or moved or forget_password):
        # A new site takes nothing a deleted site of the same id left behind.
        delete_password(site.id)
        if load_password(site.id):
            # Still there: it would be sent to a server it was not saved for.
            raise RemoteSecretError(
                "The site was saved, but its old password could not be removed "
                "from protected storage."
            )
    if password:
        save_password(site.id, password)
    return site


def port_from_text(text: str, protocol: str) -> int | None:
    """The port the box holds: the usual one when empty, None when it is not a port."""

    text = text.strip()
    if not text:
        return default_port(protocol)
    if not text.isascii() or not text.isdigit():
        return None
    port = int(text)
    return port if 0 < port <= _MAX_PORT else None


def edited_extra(site: RemoteSite | None, protocol: str, value: str) -> dict[str, str]:
    """The site's protocol options after an edit.

    The editor shows one of them (the S3 bucket or the WebDAV base path). The
    others a site carries -- an S3 endpoint, a region -- used to be dropped by
    any edit, so a site that worked stopped after its name was changed (#4711
    B01). They are kept while the protocol stays the same; a site moved to
    another protocol starts clean.
    """

    extra: dict[str, str] = {}
    if site is not None and site.protocol == protocol:
        extra.update(site.extra or {})
    shown = {PROTOCOL_S3: "s3_bucket", PROTOCOL_WEBDAV: "webdav_base"}.get(protocol)
    if shown is not None:
        if value:
            extra[shown] = value
        else:
            extra.pop(shown, None)
    return extra


def delete_site(site_id: str) -> list[RemoteSite]:
    """Remove the site with ``site_id`` and return the surviving list."""

    target = site_id.strip()
    remaining = [site for site in load_sites(for_change=True) if site.id != target]
    save_sites(remaining)
    # Best-effort: drop the stored password too. Failures here are not fatal
    # because the user can always re-enter a password.
    try:
        delete_password(target)
    except Exception:  # noqa: BLE001 - never let cleanup fail a delete
        pass
    return remaining


# --- Password store ---------------------------------------------------------
#
# The convenience remote site is a *convenience* path: users expect their
# passwords to persist across sessions. We store them DPAPI-encrypted on
# Windows, with a macOS Keychain fallback. The fallback uses the same
# protect_secret / unprotect_secret facade so the call sites stay identical.


def _target_name(site_id: str) -> str:
    return f"{_SECRET_TARGET_PREFIX}{site_id.strip()}"


def _secrets_path() -> Path:
    return _sites_path().parent / _SECRETS_FILENAME


def _protector() -> tuple[Any, Any]:
    """This platform's ``(protect_secret, unprotect_secret)``.

    Chosen by platform, never by what failed last: a Windows failure used to
    fall through to the macOS store, which starts a ``security`` program with
    the password on its command line (#4711 B01).
    """

    if sys.platform == "darwin":
        from quill.platform.macos.keychain import protect_secret, unprotect_secret
    else:
        from quill.platform.windows.dpapi import protect_secret, unprotect_secret
    return protect_secret, unprotect_secret


def _credential_manager() -> Any | None:
    """The Windows Credential Manager module, or None where there is none."""

    try:
        from quill.platform.windows import credential_manager
    except Exception:  # noqa: BLE001 - not on this platform
        return None
    try:
        return credential_manager if credential_manager.credential_manager_available() else None
    except Exception:  # noqa: BLE001
        return None


def save_password(site_id: str, password: str) -> None:
    """Persist ``password`` for ``site_id`` in protected storage, or raise.

    Windows Credential Manager first (as the assistant API key does), then a
    DPAPI-encrypted entry in the secrets file; the Keychain on macOS. When none
    of them takes it, :class:`RemoteSecretError` is raised and the password is
    not written anywhere.
    """

    site_id = site_id.strip()
    if not site_id or not password:
        return
    manager = _credential_manager()
    if manager is not None:
        try:
            manager.save_generic_credential(
                _target_name(site_id), password, user_name="quill-remote-site"
            )
        except Exception:  # noqa: BLE001 - the encrypted file is the second store
            pass
        else:
            _forget_file_secret(site_id)  # one copy, in the store that is read first
            return
    try:
        protect, _unprotect = _protector()
        encoded = protect(password)
        path = _secrets_path()
        existing = read_json_strict(path, {}, expected_type=dict)
        existing[site_id] = encoded
        write_json_atomic(path, existing, base=app_data_dir())
    except Exception as error:  # noqa: BLE001 - every failure is the same news
        raise RemoteSecretError(
            "The password could not be put in protected storage, so it was not saved."
        ) from error


def _forget_file_secret(site_id: str) -> bool:
    """Drop ``site_id`` from the encrypted secrets file. True if it was there."""

    path = _secrets_path()
    try:
        data = read_json_strict(path, {}, expected_type=dict)
        if site_id not in data:
            return False
        del data[site_id]
        write_json_atomic(path, data, base=app_data_dir())
    except Exception:  # noqa: BLE001 - a file that cannot be read is left alone
        return False
    return True


def load_password(site_id: str) -> str:
    """Return the stored password for ``site_id`` (or ``""`` if none).

    Both stores are read, Credential Manager first: a password that
    :func:`save_password` had to put in the encrypted file is still found.
    """

    target = site_id.strip()
    if not target:
        return ""
    manager = _credential_manager()
    if manager is not None:
        try:
            credential = manager.load_generic_credential(_target_name(target))
        except Exception:  # noqa: BLE001
            credential = None
        if credential is not None and credential.secret:
            return str(credential.secret)
    data = read_json(_secrets_path(), default={})
    if not isinstance(data, dict):
        return ""
    encoded = str(data.get(target, "") or "")
    if not encoded:
        return ""
    try:
        _protect, unprotect = _protector()
        return str(unprotect(encoded))
    except Exception:  # noqa: BLE001 - another account's or machine's entry
        return ""


def delete_password(site_id: str) -> bool:
    """Forget the stored password for ``site_id``. Returns True if one was removed."""

    target = site_id.strip()
    if not target:
        return False
    removed = False
    manager = _credential_manager()
    if manager is not None:
        try:
            removed = bool(manager.delete_generic_credential(_target_name(target)))
        except Exception:  # noqa: BLE001
            pass
    return _forget_file_secret(target) or removed
