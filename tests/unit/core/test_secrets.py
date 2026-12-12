"""Unit tests for the QUILL Secrets Manager (``quill.core.secrets``).

Exercised through an in-memory fake backend so nothing touches the real OS
credential vault. The fake mirrors the ``credential_store`` contract: an empty
value on ``save`` is a delete, ``load`` returns ``""`` when absent, ``delete``
reports whether an entry existed.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable

import pytest

from quill.core.secrets import (
    SecretRef,
    SecretsError,
    SecretsManager,
    SecretsWipeIncomplete,
    WipeOutcome,
)


class FakeBackend:
    """In-memory stand-in for the OS vault."""

    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    def load(self, cred_name: str) -> str:
        return self.store.get(cred_name, "")

    def save(self, cred_name: str, value: str) -> None:
        if value:
            self.store[cred_name] = value
        else:
            self.store.pop(cred_name, None)

    def delete(self, cred_name: str) -> bool:
        return self.store.pop(cred_name, None) is not None


@pytest.fixture
def manager() -> SecretsManager:
    return SecretsManager(backend=FakeBackend())


# -- SecretRef ---------------------------------------------------------------


def test_cred_name_format() -> None:
    assert SecretRef("bard", "patron-tokens").cred_name == "quill-bard-patron-tokens"


@pytest.mark.parametrize(
    ("namespace", "name"),
    [
        ("", "x"),
        ("bard", ""),
        ("Bard", "x"),  # uppercase rejected
        ("bard", "-leading"),  # must start alphanumeric
        ("bard", "has space"),
        ("bard", "__index__"),  # reserved
    ],
)
def test_invalid_refs_rejected(namespace: str, name: str) -> None:
    with pytest.raises(SecretsError):
        SecretRef(namespace, name)


# -- get / set / delete ------------------------------------------------------


def test_set_get_roundtrip(manager: SecretsManager) -> None:
    ref = SecretRef("bard", "token")
    assert manager.get(ref) is None
    manager.set(ref, "abc123")
    assert manager.get(ref) == "abc123"


def test_set_empty_deletes(manager: SecretsManager) -> None:
    ref = SecretRef("bard", "token")
    manager.set(ref, "abc123")
    manager.set(ref, "")
    assert manager.get(ref) is None


def test_delete_reports_existence(manager: SecretsManager) -> None:
    ref = SecretRef("bard", "token")
    assert manager.delete(ref) is False
    manager.set(ref, "v")
    assert manager.delete(ref) is True
    assert manager.get(ref) is None


# -- JSON bundles ------------------------------------------------------------


def test_json_roundtrip(manager: SecretsManager) -> None:
    ref = SecretRef("bard", "patron-tokens")
    bundle = {"access_token": "a", "refresh_token": "r", "expires_at": 123.0}
    manager.set_json(ref, bundle)
    assert manager.get_json(ref) == bundle


def test_get_json_absent_is_none(manager: SecretsManager) -> None:
    assert manager.get_json(SecretRef("bard", "missing")) is None


def test_get_json_malformed_is_none(manager: SecretsManager) -> None:
    ref = SecretRef("bard", "corrupt")
    manager.set(ref, "not-json{{{")
    assert manager.get_json(ref) is None


def test_get_json_non_object_is_none(manager: SecretsManager) -> None:
    ref = SecretRef("bard", "listy")
    manager.set(ref, json.dumps([1, 2, 3]))
    assert manager.get_json(ref) is None


# -- wipe_namespace ----------------------------------------------------------


def test_wipe_namespace_clears_all_and_counts(manager: SecretsManager) -> None:
    manager.set(SecretRef("bard", "token"), "t")
    manager.set(SecretRef("bard", "client-id"), "c")
    manager.set_json(SecretRef("bard", "patron-tokens"), {"access_token": "x"})

    removed = manager.wipe_namespace("bard")

    assert removed == 3
    assert manager.get(SecretRef("bard", "token")) is None
    assert manager.get(SecretRef("bard", "client-id")) is None
    assert manager.get_json(SecretRef("bard", "patron-tokens")) is None


def test_wipe_namespace_leaves_other_namespaces(manager: SecretsManager) -> None:
    manager.set(SecretRef("bard", "token"), "t")
    manager.set(SecretRef("radio", "token"), "keep-me")

    manager.wipe_namespace("bard")

    assert manager.get(SecretRef("radio", "token")) == "keep-me"


def test_wipe_namespace_empty_is_zero(manager: SecretsManager) -> None:
    assert manager.wipe_namespace("bard") == 0


def test_index_prunes_on_delete(manager: SecretsManager) -> None:
    # After deleting the only secret, a later wipe should find nothing to remove.
    ref = SecretRef("bard", "token")
    manager.set(ref, "t")
    manager.delete(ref)
    assert manager.wipe_namespace("bard") == 0


def test_no_secret_value_in_index(manager: SecretsManager) -> None:
    # The index tracks names only -- never the secret value itself.
    backend = manager._backend  # type: ignore[attr-defined]
    manager.set(SecretRef("bard", "token"), "super-secret-value")
    index_raw = backend.store["quill-bard-__index__"]  # type: ignore[attr-defined]
    assert "super-secret-value" not in index_raw
    assert "token" in index_raw


# -- concurrency, failed index writes and partial sign-out (#3088) -----------
#
# Every test below runs against an in-memory fake vault; nothing touches the
# real credential store. Thread interleavings are forced with barriers and
# events (each wait has a short timeout), so the race either happens exactly
# as written or -- once the manager serialises vault access -- cannot happen.

_RACE_TIMEOUT = 1.0
_INDEX = "quill-bard-__index__"


def _bard_secrets(backend: FakeBackend) -> dict[str, str]:
    return {k: v for k, v in backend.store.items() if k.startswith("quill-bard-") and k != _INDEX}


def _run_threads(*targets: Callable[[], None]) -> list[BaseException]:
    errors: list[BaseException] = []

    def wrap(fn: Callable[[], None]) -> Callable[[], None]:
        def run() -> None:
            try:
                fn()
            except BaseException as exc:  # noqa: BLE001 - surfaced by the test
                errors.append(exc)

        return run

    threads = [threading.Thread(target=wrap(fn), daemon=True) for fn in targets]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
        assert not t.is_alive(), "a racing thread hung"
    return errors


class _IndexReadBarrier(FakeBackend):
    """Holds each index read at a barrier, after the value has been read.

    Two unserialised writers both read the same old index and then both write
    it back -- the lost update. A serialised manager lets only one reader in at
    a time, so the barrier times out and the reads happen one after the other.
    """

    def __init__(self) -> None:
        super().__init__()
        self.barrier = threading.Barrier(2, timeout=_RACE_TIMEOUT)
        self.armed = False

    def load(self, cred_name: str) -> str:
        value = super().load(cred_name)
        if self.armed and cred_name == _INDEX:
            try:
                self.barrier.wait()
            except threading.BrokenBarrierError:
                pass
        return value


def test_concurrent_saves_are_all_removed_by_sign_out() -> None:
    backend = _IndexReadBarrier()
    manager = SecretsManager(backend=backend)
    backend.armed = True

    errors = _run_threads(
        lambda: manager.set(SecretRef("bard", "patron-tokens"), "bundle"),
        lambda: manager.set(SecretRef("bard", "client-id"), "cid"),
    )
    backend.armed = False

    assert errors == []
    assert set(json.loads(backend.store[_INDEX])) == {"patron-tokens", "client-id"}
    assert manager.wipe_namespace("bard") == 2
    assert _bard_secrets(backend) == {}
    assert _INDEX not in backend.store


class _PausesAfterSecretDelete(FakeBackend):
    """Pauses sign-out just after it deletes a token, so a refresh can land."""

    def __init__(self) -> None:
        super().__init__()
        self.secret_deleted = threading.Event()
        self.refresh_done = threading.Event()

    def delete(self, cred_name: str) -> bool:
        existed = super().delete(cred_name)
        if cred_name == "quill-bard-patron-tokens" and not self.secret_deleted.is_set():
            self.secret_deleted.set()
            self.refresh_done.wait(timeout=_RACE_TIMEOUT)
        return existed


def test_token_saved_during_sign_out_is_never_left_untracked() -> None:
    backend = _PausesAfterSecretDelete()
    manager = SecretsManager(backend=backend)
    ref = SecretRef("bard", "patron-tokens")
    manager.set(ref, "old-bundle")

    def refresh() -> None:
        assert backend.secret_deleted.wait(timeout=5)
        manager.set(ref, "refreshed-bundle")
        backend.refresh_done.set()

    errors = _run_threads(lambda: manager.wipe_namespace("bard"), refresh)

    assert errors == []
    # Whichever order won, a token that survives the race must still be in the
    # index -- so the next sign-out removes it instead of reporting success.
    survivors = set(_bard_secrets(backend))
    indexed = {f"quill-bard-{n}" for n in json.loads(backend.store.get(_INDEX, "[]"))}
    assert survivors <= indexed
    manager.wipe_namespace("bard")
    assert _bard_secrets(backend) == {}


class _IndexWriteFails(FakeBackend):
    """The vault refuses to write the index entry (size/format error)."""

    def __init__(self) -> None:
        super().__init__()
        self.fail_index_write = True

    def save(self, cred_name: str, value: str) -> None:
        if self.fail_index_write and cred_name == _INDEX:
            raise OSError("credential too large")
        super().save(cred_name, value)


def test_failed_index_write_never_leaves_an_untracked_secret() -> None:
    backend = _IndexWriteFails()
    manager = SecretsManager(backend=backend)

    with pytest.raises(OSError):
        manager.set(SecretRef("bard", "patron-tokens"), "bundle")

    # The save was refused as a whole: no token sits in the vault that sign-out
    # could not find.
    assert _bard_secrets(backend) == {}
    assert manager.wipe_namespace("bard") == 0


class _StuckDeletes(FakeBackend):
    """Some deletes fail the way the real store reports them: ``False``, entry kept."""

    def __init__(self) -> None:
        super().__init__()
        self.stuck: set[str] = set()
        self.raising: set[str] = set()

    def delete(self, cred_name: str) -> bool:
        if cred_name in self.raising:
            raise OSError("access denied")
        if cred_name in self.stuck:
            return False
        return super().delete(cred_name)


def test_partial_sign_out_reports_what_remains_and_retry_completes() -> None:
    backend = _StuckDeletes()
    manager = SecretsManager(backend=backend)
    for name in ("token", "client-id", "patron-tokens", "refresh"):
        manager.set(SecretRef("bard", name), f"value-{name}")
    backend.stuck = {"quill-bard-client-id"}
    backend.raising = {"quill-bard-refresh"}

    with pytest.raises(SecretsWipeIncomplete) as info:
        manager.wipe_namespace("bard")

    err = info.value
    assert err.code == "QUILL-SECRETS-WIPE-INCOMPLETE"
    assert err.namespace == "bard"
    assert err.remaining == ("client-id", "refresh")
    assert err.removed == 2
    assert "value-" not in str(err)  # names only, never a secret value
    assert set(_bard_secrets(backend)) == {"quill-bard-client-id", "quill-bard-refresh"}
    # The index still tracks exactly what is left, so nothing is lost track of.
    assert json.loads(backend.store[_INDEX]) == ["client-id", "refresh"]

    backend.stuck.clear()
    backend.raising.clear()
    assert manager.wipe_namespace("bard") == 2
    assert _bard_secrets(backend) == {}
    assert _INDEX not in backend.store


def test_partial_sign_out_keeps_the_old_index_when_it_cannot_be_rewritten() -> None:
    backend = _StuckDeletes()
    manager = SecretsManager(backend=backend)
    manager.set(SecretRef("bard", "token"), "t")
    manager.set(SecretRef("bard", "patron-tokens"), "b")
    backend.stuck = {"quill-bard-patron-tokens"}

    real_save = backend.save

    def refuse_index(cred_name: str, value: str) -> None:
        if cred_name == _INDEX:
            raise OSError("credential store locked")
        real_save(cred_name, value)

    backend.save = refuse_index  # type: ignore[method-assign]

    with pytest.raises(SecretsWipeIncomplete) as info:
        manager.wipe_namespace("bard")

    assert info.value.remaining == ("patron-tokens",)
    # The rewrite failed, so the old (larger) index stays -- never deleted while
    # a secret it names is still in the vault.
    assert "patron-tokens" in json.loads(backend.store[_INDEX])

    backend.save = real_save  # type: ignore[method-assign]
    backend.stuck.clear()
    manager.wipe_namespace("bard")
    assert _bard_secrets(backend) == {}


def test_delete_that_fails_keeps_the_index_entry() -> None:
    backend = _StuckDeletes()
    manager = SecretsManager(backend=backend)
    ref = SecretRef("bard", "patron-tokens")
    manager.set(ref, "bundle")
    backend.stuck = {ref.cred_name}

    manager.delete(ref)

    assert json.loads(backend.store[_INDEX]) == ["patron-tokens"]
    backend.stuck.clear()
    assert manager.wipe_namespace("bard") == 1
    assert _bard_secrets(backend) == {}


# -- an index that cannot be read is never an empty vault (#3088 review) -----


@pytest.mark.parametrize("corrupt", ["{not json", '{"token": 1}', '"token"', "42"])
def test_corrupt_index_never_reports_a_successful_sign_out(corrupt: str) -> None:
    backend = FakeBackend()
    manager = SecretsManager(backend=backend)
    manager.set(SecretRef("bard", "token"), "value-token")
    backend.store[_INDEX] = corrupt

    with pytest.raises(SecretsWipeIncomplete) as info:
        manager.wipe_namespace("bard")

    err = info.value
    assert err.code == "QUILL-SECRETS-WIPE-INCOMPLETE"
    assert err.index_unreadable is True
    assert err.remaining == ()  # names the index cannot give are never guessed
    assert err.removed == 0
    assert "value-" not in str(err)
    # Nothing was guessed at or deleted, and the unreadable index stays, so a
    # retry says "unknown" again instead of mistaking it for an empty vault.
    assert _bard_secrets(backend) == {"quill-bard-token": "value-token"}
    assert backend.store[_INDEX] == corrupt
    with pytest.raises(SecretsWipeIncomplete):
        manager.wipe_namespace("bard")


class _IndexReadFails(FakeBackend):
    """The vault refuses to read the index entry (locked, access denied)."""

    def __init__(self) -> None:
        super().__init__()
        self.fail_index_read = False

    def load(self, cred_name: str) -> str:
        if self.fail_index_read and cred_name == _INDEX:
            raise OSError("credential store locked")
        return super().load(cred_name)


def test_unreadable_index_reports_unknown_rather_than_success() -> None:
    backend = _IndexReadFails()
    manager = SecretsManager(backend=backend)
    manager.set(SecretRef("bard", "token"), "value-token")
    backend.fail_index_read = True

    outcome = manager.try_wipe_namespace("bard")

    assert outcome == WipeOutcome("bard", index_unreadable=True)
    assert outcome.complete is False
    with pytest.raises(SecretsWipeIncomplete) as info:
        manager.wipe_namespace("bard")
    assert info.value.index_unreadable is True
    assert "value-" not in str(info.value)
    assert _INDEX in backend.store and "quill-bard-token" in backend.store

    # Once the vault answers again, the retry finishes the job.
    backend.fail_index_read = False
    assert manager.wipe_namespace("bard") == 1
    assert _bard_secrets(backend) == {}


def test_try_wipe_reports_a_partial_sign_out_without_raising() -> None:
    backend = _StuckDeletes()
    manager = SecretsManager(backend=backend)
    manager.set(SecretRef("bard", "token"), "value-token")
    manager.set(SecretRef("bard", "refresh"), "value-refresh")
    backend.stuck = {"quill-bard-refresh"}

    outcome = manager.try_wipe_namespace("bard")

    assert outcome == WipeOutcome("bard", removed=1, remaining=("refresh",))
    assert outcome.complete is False
    assert json.loads(backend.store[_INDEX]) == ["refresh"]  # retry information kept


def test_failed_index_rewrite_and_partial_delete_never_report_success() -> None:
    backend = _StuckDeletes()
    manager = SecretsManager(backend=backend)
    manager.set(SecretRef("bard", "token"), "value-token")
    manager.set(SecretRef("bard", "refresh"), "value-refresh")
    backend.stuck = {"quill-bard-refresh"}
    real_save = backend.save

    def refuse(cred_name: str, value: str) -> None:
        raise OSError("credential store locked")

    backend.save = refuse  # type: ignore[method-assign]

    outcome = manager.try_wipe_namespace("bard")

    assert not outcome.complete and outcome.remaining == ("refresh",)
    # The old index is a superset of what is left: retry information survives.
    assert set(json.loads(backend.store[_INDEX])) == {"refresh", "token"}
    backend.save = real_save  # type: ignore[method-assign]
    backend.stuck.clear()
    assert manager.try_wipe_namespace("bard").complete
    assert _bard_secrets(backend) == {} and _INDEX not in backend.store


def test_failing_to_drop_the_index_after_every_secret_is_gone_is_still_signed_out() -> None:
    backend = _StuckDeletes()
    manager = SecretsManager(backend=backend)
    manager.set(SecretRef("bard", "token"), "value-token")
    backend.raising = {_INDEX}

    assert manager.wipe_namespace("bard") == 1  # no token is left: that is true
    assert _bard_secrets(backend) == {}
    backend.raising.clear()
    assert manager.wipe_namespace("bard") == 0  # the stale list of names clears


def test_sign_out_sentence_names_no_secret_and_says_what_to_do() -> None:
    partial = SecretsWipeIncomplete("bard", ["patron-tokens"], 1)
    unknown = SecretsWipeIncomplete("bard", [], 0, index_unreadable=True)

    partial_sentence = partial.sentence("BARD")
    unknown_sentence = unknown.sentence("BARD")

    assert "not fully signed out" in partial_sentence
    assert "Sign Out again" in partial_sentence
    assert "patron-tokens" not in partial_sentence
    assert "could not confirm" in unknown_sentence
    assert "quill-bard-" in unknown_sentence
