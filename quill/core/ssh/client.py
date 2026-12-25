"""SFTP file service for edit-over-SSH (issue #139).

:class:`SftpFileService` wraps an SFTP handle (paramiko's ``SFTPClient`` or any
object exposing the same ``listdir_attr``/``open``/``stat``/``rename`` methods)
so the browse + read + write-with-backup logic can be unit-tested with a fake,
no network or ``paramiko`` required.

:func:`connect` builds a real connection via ``paramiko`` and raises a plain,
actionable message when the optional dependency is not installed.
"""

from __future__ import annotations

import contextlib
import stat as stat_module
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.ssh.sites import AUTH_AGENT, AUTH_KEY, DEFAULT_PORT
from quill.core.ssh.transfer import backup_name


def _install_hint() -> str:
    """The install command that actually works, built at error time.

    "pip install paramiko" was the old hint, and it sent a real user in a
    circle (#1443): QUILL ships its own Python, so a pip install into the
    system Python succeeds and changes nothing QUILL can see. The command has
    to name *this* interpreter -- ``sys.executable -m pip`` -- which is also
    how the AI SDK packs install themselves (core/ai/sdk_install.py).
    """
    import importlib.util
    import sys

    if importlib.util.find_spec("pip") is not None:
        return (
            "Editing files over SSH needs the 'paramiko' package, and it is not "
            "installed in QUILL's own copy of Python -- installing it into "
            "another Python on this machine will not be seen. Install it with:\n"
            f'  "{sys.executable}" -m pip install paramiko\n'
            "then restart QUILL."
        )
    return (
        "Editing files over SSH needs the 'paramiko' package, and this build of "
        "QUILL cannot install Python packages itself (pip is not bundled). "
        f"Install paramiko into QUILL's own Python at {sys.executable} and "
        "restart QUILL."
    )


class SshDependencyError(CodedError):
    """Raised when an SSH action is requested but ``paramiko`` is unavailable."""

    code = "QUILL-SSH-CLIENT-NO-PARAMIKO"


class SshHostKeysUnreadableError(CodedError):
    """Trust on first use is on, and the host keys already pinned cannot be read."""

    code = "QUILL-SSH-CLIENT-HOSTKEYS-UNREADABLE"


@dataclass(slots=True)
class RemoteEntry:
    """One entry in a remote directory listing."""

    name: str
    is_dir: bool
    size: int
    mtime: float


class SftpFileService:
    """Browse and transfer files over an established SFTP handle."""

    def __init__(self, sftp: object) -> None:
        self._sftp = sftp

    def list_dir(self, path: str) -> list[RemoteEntry]:
        """List ``path``, directories first then files, each alphabetical."""
        entries: list[RemoteEntry] = []
        for attr in self._sftp.listdir_attr(path):  # type: ignore[attr-defined]
            mode = int(getattr(attr, "st_mode", 0) or 0)
            entries.append(
                RemoteEntry(
                    name=attr.filename,
                    is_dir=stat_module.S_ISDIR(mode),
                    size=int(getattr(attr, "st_size", 0) or 0),
                    mtime=float(getattr(attr, "st_mtime", 0) or 0),
                )
            )
        return sorted(entries, key=lambda entry: (not entry.is_dir, entry.name.lower()))

    def read_file(self, path: str) -> bytes:
        with self._sftp.open(path, "rb") as handle:  # type: ignore[attr-defined]
            return bytes(handle.read())

    def write_file(self, path: str, data: bytes, *, make_backup: bool = True) -> str | None:
        """Write ``data`` to ``path``, backing up any existing file as ``path~``.

        Returns the backup path when one was made, else ``None``. The backup is
        created by renaming the original (the conventional editor behaviour), so
        ``test.txt`` becomes ``test.txt~``.

        The new content is written to a temporary name first and moved into
        place only once it is complete, and a failed move puts the original
        back: a dropped connection or a full disk can no longer leave the file
        missing or half-written with the good copy renamed away (#4694 row 46).
        """
        temp = f"{path}.quill-part"
        try:
            with self._sftp.open(temp, "wb") as handle:  # type: ignore[attr-defined]
                handle.write(data)
        except BaseException:
            self._remove_quietly(temp)
            raise
        backup: str | None = None
        try:
            if make_backup and self._exists(path):
                backup = backup_name(path)
                self._replace(path, backup)
            self._replace(temp, path)
        except BaseException:
            if backup is not None and not self._exists(path):
                with contextlib.suppress(OSError):
                    self._sftp.rename(backup, path)  # type: ignore[attr-defined]
            self._remove_quietly(temp)
            raise
        return backup

    def _remove_quietly(self, path: str) -> None:
        with contextlib.suppress(OSError):
            self._sftp.remove(path)  # type: ignore[attr-defined]

    def _exists(self, path: str) -> bool:
        try:
            self._sftp.stat(path)  # type: ignore[attr-defined]
        except OSError:
            return False
        return True

    def _replace(self, src: str, dst: str) -> None:
        replace_remote(self._sftp, src, dst)


def replace_remote(sftp: object, src: str, dst: str) -> None:
    """Move remote *src* over *dst*, never leaving *dst* missing on failure.

    POSIX rename overwrites atomically where the server has the extension
    (paramiko always offers the method, so an unsupported server answers with
    an ``OSError``). Plain SFTP rename refuses an existing target, so the
    fallback sets the old file aside and puts it back if the move fails; the
    old remove-then-rename lost the file whenever that rename failed (#4694
    rows 24, 46).
    """
    posix_rename = getattr(sftp, "posix_rename", None)
    if callable(posix_rename):
        try:
            posix_rename(src, dst)
            return
        except OSError:
            pass  # no posix-rename@openssh.com: fall back below
    aside = f"{dst}.quill-old"
    try:
        sftp.rename(dst, aside)  # type: ignore[attr-defined]
    except OSError:
        aside = ""  # nothing there to replace (or it cannot move): plain rename
    try:
        sftp.rename(src, dst)  # type: ignore[attr-defined]
    except BaseException:
        if aside:
            with contextlib.suppress(OSError):
                sftp.rename(aside, dst)  # type: ignore[attr-defined]
        raise
    if aside:
        with contextlib.suppress(OSError):
            sftp.remove(aside)  # type: ignore[attr-defined]


class SftpConnection:
    """An open SSH connection and its SFTP channel; a file-service factory."""

    def __init__(self, client: object, sftp: object) -> None:
        self._client = client
        self.service = SftpFileService(sftp)

    def close(self) -> None:
        for target in (getattr(self, "_client", None),):
            try:
                if target is not None:
                    target.close()
            except Exception:  # noqa: BLE001 - closing must never raise
                pass

    def __enter__(self) -> SftpConnection:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()


def _import_paramiko() -> Any:
    try:
        import paramiko  # type: ignore[import-untyped]
    except ModuleNotFoundError as exc:
        raise SshDependencyError(_install_hint()) from exc
    except Exception as exc:  # noqa: BLE001
        # Present but broken is a different fact from absent, and telling
        # somebody to install a package they have installed is how #1443 went
        # in a circle. Say what actually failed.
        raise SshDependencyError(
            f"The 'paramiko' package is installed but could not be loaded: {exc}"
        ) from exc
    return paramiko


def _managed_known_hosts_path() -> Path:
    """The QUILL-owned, writable ``known_hosts`` used to pin SSH host keys."""
    from quill.core.paths import app_data_dir

    return app_data_dir() / "ssh" / "known_hosts"


def _load_pinned_host_keys(client: Any, *, writable: bool) -> None:
    """Populate ``client`` with every host key QUILL knows about.

    Always merges the user's ``~/.ssh/known_hosts`` (read-only). When
    ``writable`` is true, the QUILL-managed ``known_hosts`` is loaded via
    ``load_host_keys`` so that :func:`trust_on_first_use_policy` persists a
    newly-accepted key back to it -- turning "trust first use" into real
    trust-on-first-use pinning: the *first* key seen for a host is saved,
    and a *different* key on a later connect raises ``BadHostKeyException``
    instead of being silently accepted.
    """
    # User's OpenSSH known_hosts, merged read-only (never our save target).
    user_known_hosts = Path.home() / ".ssh" / "known_hosts"
    if user_known_hosts.is_file():
        try:
            client.get_host_keys().load(str(user_known_hosts))
        except Exception as exc:  # noqa: BLE001
            # With unknown hosts rejected, an unread file only refuses more.
            # With trust on first use it would accept a new key for a host
            # this file had pinned, so the connection stops here (#4717 A02).
            if writable:
                raise SshHostKeysUnreadableError(_unreadable(user_known_hosts)) from exc
    if not writable:
        return
    managed = _managed_known_hosts_path()
    try:
        managed.parent.mkdir(parents=True, exist_ok=True)
        if not managed.exists():
            managed.touch()
        # Sets the save target so trust_on_first_use_policy writes accepted keys back.
        client.load_host_keys(str(managed))
    except Exception as exc:  # noqa: BLE001
        # The keys QUILL pinned are unknown, so "first use" cannot be told from
        # "changed", and a key accepted now could not be saved either.
        raise SshHostKeysUnreadableError(_unreadable(managed)) from exc


def _unreadable(path: Path) -> str:
    return (
        f"The saved host keys in {path} could not be read, so no host was trusted "
        "and nothing was connected. Repair or remove that file, or turn off "
        "Trust on first use, then connect again."
    )


def trust_on_first_use_policy(paramiko: Any) -> Any:
    """The missing-host-key policy for a user who opted into trust-on-first-use.

    Used only when ``trust_first_use`` (``settings.ssh_trust_first_use`` or a
    Remote Site's own flag) is on; the default everywhere stays
    ``paramiko.RejectPolicy``. It does what ``paramiko.AutoAddPolicy`` did,
    written out so the one thing it accepts is plain: a host with *no* key on
    record, whose key it pins (and saves to the managed known_hosts when one
    is the save target). paramiko consults this policy only when it has no key
    for the host, so a *changed* key is rejected with ``BadHostKeyException``
    before this runs; the policy checks that again rather than rely on it.
    """
    base = getattr(paramiko, "MissingHostKeyPolicy", object)
    bad_host_key = getattr(paramiko, "BadHostKeyException", None)

    class _TrustOnFirstUsePolicy(base):  # type: ignore[misc, valid-type]
        def missing_host_key(self, client: Any, hostname: str, key: Any) -> None:
            host_keys = client.get_host_keys()
            known = host_keys.lookup(hostname)
            if known:
                if all(candidate != key for candidate in known.values()):
                    expected = next(iter(known.values()))
                    if bad_host_key is not None:
                        raise bad_host_key(hostname, key, expected)
                    raise RuntimeError(f"The host key for {hostname} has changed.")
                return
            host_keys.add(hostname, key.get_name(), key)
            filename = getattr(client, "_host_keys_filename", None)
            if filename is not None:
                client.save_host_keys(filename)

    return _TrustOnFirstUsePolicy()


def apply_pinned_host_keys(client: Any, *, writable: bool) -> None:
    """Populate *client* with QUILL's pinned host keys (public wrapper).

    Shared with the Remote Sites SFTP transport so every SSH-speaking path
    gets the same trust-on-first-use pinning semantics; see
    :func:`_load_pinned_host_keys`.
    """
    _load_pinned_host_keys(client, writable=writable)


def connect(
    host: str,
    *,
    port: int = DEFAULT_PORT,
    username: str = "",
    password: str | None = None,
    auth: str = "password",
    key_path: str = "",
    key_passphrase: str | None = None,
    timeout: float = 15.0,
    trust_first_use: bool | None = None,
) -> SftpConnection:
    """Open an SSH/SFTP connection. Requires the optional ``paramiko`` package.

    Host-key policy (SEC-9): by default an unknown host key causes the
    connection to be rejected. Set ``trust_first_use=True`` to opt into
    trust-on-first-use pinning -- the first key seen for a host is saved to
    a QUILL-managed ``known_hosts`` and a *changed* key on a later connect
    is rejected (``BadHostKeyException``), never silently accepted. Callers
    that already have the user's :class:`~quill.core.settings.Settings`
    should pass ``trust_first_use=settings.ssh_trust_first_use`` explicitly.
    """
    paramiko = _import_paramiko()
    if trust_first_use is None:
        try:
            from quill.core.settings import load_settings as _load_settings

            trust_first_use = _load_settings().ssh_trust_first_use
        except Exception:  # noqa: BLE001 - never let a settings read block connect
            trust_first_use = False
    client = paramiko.SSHClient()
    try:
        client.load_system_host_keys()
        # Merge user + QUILL-managed known_hosts so a previously-pinned key is
        # verified (and a mismatch rejected) regardless of the policy below.
        _load_pinned_host_keys(client, writable=bool(trust_first_use))
        if trust_first_use:
            # Trust-on-first-use: an *unknown* host is accepted and its key is
            # persisted to the managed known_hosts (via trust_on_first_use_policy + the
            # save target set in _load_pinned_host_keys). A subsequent connect
            # presenting a *different* key raises BadHostKeyException before
            # this policy is ever consulted -- so this is genuine pinning, not
            # blanket acceptance.
            client.set_missing_host_key_policy(trust_on_first_use_policy(paramiko))
        else:
            # Default: reject unknown host keys. ``paramiko.RejectPolicy``
            # is the strongest available; it raises ``SSHException`` on any
            # key that is not already known, which is what we want for a
            # first connect.
            client.set_missing_host_key_policy(paramiko.RejectPolicy())

        pkey = None
        if auth == AUTH_KEY and key_path:
            from quill.core.ssh.keys import load_private_key

            pkey = load_private_key(key_path, key_passphrase)

        client.connect(
            hostname=host,
            port=port,
            username=username or None,
            password=password if auth == "password" else None,
            pkey=pkey,
            timeout=timeout,
            allow_agent=(auth == AUTH_AGENT),
            look_for_keys=(auth in (AUTH_AGENT, AUTH_KEY)),
        )
        return SftpConnection(client, client.open_sftp())
    except BaseException:
        client.close()  # a failed connect must not leave its socket and thread behind
        raise
