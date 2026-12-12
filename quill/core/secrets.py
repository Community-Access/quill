"""The QUILL Secrets Manager -- one hardened façade over the OS secret vault.

This is the single, uniform entry point every subsystem uses to read and write
secrets (OAuth token bundles, API keys, per-title content keys). It wraps the
existing platform store in :mod:`quill.platform.windows.credential_store` -- the
env-var / portable-DPAPI / Credential-Manager / macOS-Keychain chain -- so no
feature module has to talk to DPAPI, the Credential Manager, or the Keychain
directly. Keeping exactly one owner of the OS vault is what makes the security
guarantees uniform and testable (see ``bard.md`` Part C).

Design points:

* **Namespaced identities.** Every secret is addressed by a :class:`SecretRef`
  ``(namespace, name)`` that maps to the established credential-name convention
  ``quill-<namespace>-<name>`` -- so it drops straight onto ``credential_store``
  and the env-var override mapping keeps working.
* **JSON bundles.** :meth:`SecretsManager.get_json` / :meth:`set_json`
  standardize the access/refresh/expires_at/scope token-bundle pattern that the
  per-service stores hand-roll today.
* **One-call account wipe.** :meth:`SecretsManager.wipe_namespace` clears every
  entry a namespace ever wrote (the "Sign out of BARD" call). It does this
  without any OS-specific enumeration API by keeping a tiny per-namespace index
  of *names* (never values) inside the same store. Every index read-modify-write
  is serialised, a name enters the index *before* its secret enters the vault,
  and a name leaves it only once its secret is verifiably gone -- so a sign-out
  that cannot remove everything raises :class:`SecretsWipeIncomplete` naming
  what is left, and signing out again retries exactly that (#3088).
* **Nothing here is a secret in source.** Values live only in the OS vault; this
  module never persists a secret to a file, to settings, or to the repository.

wx-free and strict-typed (always in ``mypy`` scope).
"""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from quill.core.error_codes import CodedError

__all__ = [
    "SecretBackend",
    "SecretRef",
    "SecretsError",
    "SecretsManager",
    "SecretsWipeIncomplete",
    "WipeOutcome",
    "default_secrets_manager",
]

# A namespace/name segment: lowercase alphanumerics with internal separators.
# Conservative on purpose -- these compose into the OS credential target name.
_SEGMENT_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,62}$")

# Reserved name for the per-namespace index entry. User code may not use it.
_INDEX_NAME = "__index__"

# Serialises every vault operation that touches a namespace index. Module-level,
# not per-manager: every manager in the process talks to the same OS vault, so
# two managers racing on one index would lose an entry just as two threads
# would. Re-entrant because ``set(ref, "")`` delegates to ``delete``.
_VAULT_LOCK = threading.RLock()


class SecretsError(CodedError):
    """Raised for invalid secret identities or malformed manager input."""

    code = "QUILL-SECRETS-REF-INVALID"


@dataclass(frozen=True, slots=True)
class WipeOutcome:
    """What one namespace wipe (sign-out) actually achieved. Names only, never values.

    ``remaining`` names the entries still stored; they stay in the namespace
    index, so wiping again retries exactly them. ``index_unreadable`` means the
    index itself could not be read (the vault refused, or the entry is corrupt):
    nothing is known about what the namespace holds, so the wipe cannot be
    confirmed -- and the index is left as it is, so a retry says so again rather
    than mistaking an unreadable index for an empty vault.
    """

    namespace: str
    removed: int = 0
    remaining: tuple[str, ...] = ()
    index_unreadable: bool = False

    @property
    def complete(self) -> bool:
        """True only when every secret is verifiably gone."""
        return not self.remaining and not self.index_unreadable


class SecretsWipeIncomplete(CodedError):
    """Raised when a namespace wipe (sign-out) cannot confirm the vault is clear.

    ``remaining`` names (never values) the entries that are still stored; they
    stay in the namespace index, so calling the wipe again retries exactly them.
    ``removed`` counts what this attempt did delete. ``index_unreadable`` is set
    when the index could not be read, so what is left is unknown (``remaining``
    is then empty: names the index cannot give are never guessed).
    """

    code = "QUILL-SECRETS-WIPE-INCOMPLETE"

    def __init__(
        self,
        namespace: str,
        remaining: Iterable[str],
        removed: int,
        *,
        index_unreadable: bool = False,
    ) -> None:
        self.namespace = namespace
        self.remaining: tuple[str, ...] = tuple(remaining)
        self.removed = removed
        self.index_unreadable = index_unreadable
        if index_unreadable:
            message = (
                f"Signing out of {namespace} could not read the list of stored secrets, "
                "so it cannot confirm they were all removed. Entries named "
                f"quill-{namespace}-... in Windows Credential Manager can be removed by hand."
            )
        else:
            count = len(self.remaining)
            noun = "secret" if count == 1 else "secrets"
            message = (
                f"Signing out of {namespace} could not remove {count} stored {noun} "
                f"({', '.join(self.remaining)}). They are still tracked, so signing out "
                "again will retry them."
            )
        super().__init__(message)

    def sentence(self, product: str) -> str:
        """What a sign-out window says to the person: honest, with no secret
        names or values, and what to do next. One wording for every caller."""
        if self.index_unreadable:
            return (
                f"{product} could not confirm you are signed out: the list of saved "
                "sign-ins on this computer could not be read. Entries whose names "
                f"start with quill-{self.namespace}- in Windows Credential Manager "
                "can be removed by hand."
            )
        return (
            f"{product} is not fully signed out: a saved sign-in could not be removed "
            "from this computer. Choose Sign Out again to try again."
        )

    @classmethod
    def from_outcome(cls, outcome: WipeOutcome) -> SecretsWipeIncomplete:
        return cls(
            outcome.namespace,
            outcome.remaining,
            outcome.removed,
            index_unreadable=outcome.index_unreadable,
        )


@dataclass(frozen=True, slots=True)
class SecretRef:
    """A namespaced secret identity, e.g. ``SecretRef("bard", "patron-tokens")``.

    ``namespace`` and ``name`` are each a short lowercase segment
    (``[a-z0-9]`` then ``[a-z0-9._-]``). They compose into the credential name
    ``quill-<namespace>-<name>`` used by
    :mod:`quill.platform.windows.credential_store`.
    """

    namespace: str
    name: str

    def __post_init__(self) -> None:
        _validate_segment(self.namespace, field="namespace")
        _validate_segment(self.name, field="name", allow_index=False)

    @property
    def cred_name(self) -> str:
        """The underlying OS credential target name."""
        return f"quill-{self.namespace}-{self.name}"


def _validate_segment(value: str, *, field: str, allow_index: bool = True) -> None:
    if not isinstance(value, str) or not _SEGMENT_RE.match(value):
        raise SecretsError(f"{field} must match {_SEGMENT_RE.pattern!r}; got {value!r}")
    if not allow_index and value == _INDEX_NAME:
        raise SecretsError(f"{field} {_INDEX_NAME!r} is reserved")


@runtime_checkable
class SecretBackend(Protocol):
    """The minimal OS-vault interface the manager depends on.

    The default implementation wraps
    :mod:`quill.platform.windows.credential_store`; tests inject an in-memory
    fake so the manager is exercised without touching the real vault.
    """

    def load(self, cred_name: str) -> str: ...
    def save(self, cred_name: str, value: str) -> None: ...
    def delete(self, cred_name: str) -> bool: ...


class _CredentialStoreBackend:
    """Default backend: the unified env-var / DPAPI / Credential-Manager chain."""

    def load(self, cred_name: str) -> str:
        from quill.platform.windows.credential_store import load_secret

        return load_secret(cred_name)

    def save(self, cred_name: str, value: str) -> None:
        from quill.platform.windows.credential_store import save_secret

        save_secret(cred_name, value)

    def delete(self, cred_name: str) -> bool:
        from quill.platform.windows.credential_store import delete_secret

        return delete_secret(cred_name)


class SecretsManager:
    """Uniform read/write/wipe over the OS secret vault, keyed by :class:`SecretRef`.

    Construct with no arguments for the real store, or pass a ``backend`` for
    tests. The manager is stateless beyond the backend it delegates to; the only
    persisted bookkeeping is a per-namespace name index kept in the same vault.
    """

    def __init__(self, backend: SecretBackend | None = None) -> None:
        self._backend: SecretBackend = backend or _CredentialStoreBackend()

    # -- single-secret operations -------------------------------------------

    def get(self, ref: SecretRef) -> str | None:
        """Return the secret, or ``None`` when nothing is stored."""
        value = self._backend.load(ref.cred_name)
        return value or None

    def set(self, ref: SecretRef, value: str) -> None:
        """Store ``value``. An empty string deletes the entry (see :meth:`delete`)."""
        if not value:
            self.delete(ref)
            return
        with _VAULT_LOCK:
            # Index first: if the vault refuses the index entry the secret is
            # never written, so no token can exist that sign-out cannot find.
            self._index_add(ref)
            self._backend.save(ref.cred_name, value)

    def delete(self, ref: SecretRef) -> bool:
        """Remove the entry. Returns ``True`` when one existed.

        The name leaves the index only once the secret is verifiably gone; a
        delete the vault refused stays tracked for the next sign-out.
        """
        with _VAULT_LOCK:
            existed = self._backend.delete(ref.cred_name)
            if not self._still_stored(ref.cred_name):
                self._index_remove(ref)
            return existed

    # -- JSON bundle helpers -------------------------------------------------

    def get_json(self, ref: SecretRef) -> dict[str, object] | None:
        """Return the stored JSON object, or ``None`` when absent or malformed."""
        raw = self.get(ref)
        if not raw:
            return None
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return None
        return data if isinstance(data, dict) else None

    def set_json(self, ref: SecretRef, value: dict[str, object]) -> None:
        """Serialize ``value`` to JSON and store it."""
        self.set(ref, json.dumps(value))

    # -- namespace-wide wipe -------------------------------------------------

    def wipe_namespace(self, namespace: str) -> int:
        """Delete every entry the namespace has stored. Returns the count removed.

        This is the one call sign-out / account-removal invokes. It reads the
        per-namespace name index, deletes each named secret, checks each is
        really gone, and drops the index only when nothing is left.

        Raises :class:`SecretsWipeIncomplete` when any secret is still stored
        afterwards, or when the index cannot be read so nothing can be confirmed
        -- a sign-out must never report success while a token may remain. Names
        still stored stay in the index, so calling this again retries them.
        A caller that must not raise (a refresh the server already rejected)
        uses :meth:`try_wipe_namespace` instead.
        """
        outcome = self.try_wipe_namespace(namespace)
        if not outcome.complete:
            raise SecretsWipeIncomplete.from_outcome(outcome)
        return outcome.removed

    def try_wipe_namespace(self, namespace: str) -> WipeOutcome:
        """:meth:`wipe_namespace` without raising: the :class:`WipeOutcome` says
        whether it finished. Only invalid ``namespace`` input raises."""
        _validate_segment(namespace, field="namespace")
        with _VAULT_LOCK:
            try:
                names = self._load_index(namespace)
            except Exception:  # noqa: BLE001 - an unreadable vault is reported, below
                names = None
            if names is None:
                # Never read as "empty": that would report a sign-out that may
                # have left every token behind. The index stays untouched.
                return WipeOutcome(namespace, index_unreadable=True)
            removed = 0
            remaining: list[str] = []
            for name in names:
                cred_name = f"quill-{namespace}-{name}"
                try:
                    if self._backend.delete(cred_name):
                        removed += 1
                except Exception:  # noqa: BLE001 - counted as remaining, below
                    pass
                if self._still_stored(cred_name):
                    remaining.append(name)
            if remaining:
                try:
                    self._index_write(namespace, remaining)
                except Exception:  # noqa: BLE001 - the old index is a superset; keep it
                    pass
                return WipeOutcome(namespace, removed, tuple(sorted(remaining)))
            try:
                self._backend.delete(self._index_cred_name(namespace))
            except Exception:  # noqa: BLE001 - every secret is gone; a stale list of
                pass  # names is harmless, and the next wipe finds them gone too
            return WipeOutcome(namespace, removed)

    # -- index bookkeeping ---------------------------------------------------

    def _index_cred_name(self, namespace: str) -> str:
        # The per-namespace index lives beside the namespace's secrets under the
        # reserved name, which SecretRef refuses -- so build the target directly.
        return f"quill-{namespace}-{_INDEX_NAME}"

    def _still_stored(self, cred_name: str) -> bool:
        # A vault that cannot even be read is treated as still holding the
        # secret: claiming it gone would be the unsafe answer.
        try:
            return bool(self._backend.load(cred_name))
        except Exception:  # noqa: BLE001 - see above
            return True

    def _load_index(self, namespace: str) -> list[str] | None:
        """The index's names: ``[]`` when there is no index, ``None`` when there
        is one that cannot be parsed. A vault read error propagates."""
        raw = self._backend.load(self._index_cred_name(namespace))
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return None
        if not isinstance(data, list):
            return None
        return [str(item) for item in data if isinstance(item, str)]

    def _index_names(self, namespace: str) -> list[str]:
        # Bookkeeping for set()/delete(): a corrupt index is rebuilt from here on
        # (a refused vault read still propagates). Only a wipe treats corruption
        # as "unknown" -- see try_wipe_namespace.
        return self._load_index(namespace) or []

    def _index_write(self, namespace: str, names: list[str]) -> None:
        if names:
            self._backend.save(self._index_cred_name(namespace), json.dumps(sorted(set(names))))
        else:
            self._backend.delete(self._index_cred_name(namespace))

    def _index_add(self, ref: SecretRef) -> None:
        names = self._index_names(ref.namespace)
        if ref.name not in names:
            names.append(ref.name)
            self._index_write(ref.namespace, names)

    def _index_remove(self, ref: SecretRef) -> None:
        names = self._index_names(ref.namespace)
        if ref.name in names:
            names = [n for n in names if n != ref.name]
            self._index_write(ref.namespace, names)


_DEFAULT: SecretsManager | None = None


def default_secrets_manager() -> SecretsManager:
    """Return the process-wide default manager (backed by the real OS vault)."""
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = SecretsManager()
    return _DEFAULT
