"""Trust on first use never trusts when the pinned keys cannot be read (#4717 A02).

With trust on first use on, a host with no key on record is accepted. The keys
on record used to be loaded under ``except Exception: pass``: when QUILL's own
pin file (or the user's ``known_hosts``) could not be read, every pinned host
looked new, and whatever key it offered was accepted -- without even being
saved. The connection now stops with a sentence that says what to repair.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.ssh import client as client_mod
from quill.core.ssh.client import SshHostKeysUnreadableError


class _HostKeys:
    def __init__(self, *, fails: bool = False) -> None:
        self.fails = fails
        self.loaded: list[str] = []

    def load(self, filename: str) -> None:
        if self.fails:
            raise OSError("sharing violation")
        self.loaded.append(filename)


class _Client:
    def __init__(self, *, user_fails: bool = False, managed_fails: bool = False) -> None:
        self.host_keys = _HostKeys(fails=user_fails)
        self.managed_fails = managed_fails
        self.save_target: str | None = None

    def get_host_keys(self) -> _HostKeys:
        return self.host_keys

    def load_host_keys(self, filename: str) -> None:
        if self.managed_fails:
            raise OSError("permission denied")
        self.save_target = filename


@pytest.fixture
def stores(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    home = tmp_path / "home"
    (home / ".ssh").mkdir(parents=True)
    user = home / ".ssh" / "known_hosts"
    user.write_text("example.com ssh-ed25519 AAAA\n", encoding="utf-8")
    managed = tmp_path / "quill" / "ssh" / "known_hosts"
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: home))
    monkeypatch.setattr(client_mod, "_managed_known_hosts_path", lambda: managed)
    return {"user": user, "managed": managed}


def test_readable_stores_load_and_set_the_save_target(stores: dict[str, Path]) -> None:
    client = _Client()
    client_mod.apply_pinned_host_keys(client, writable=True)
    assert client.host_keys.loaded == [str(stores["user"])]
    assert client.save_target == str(stores["managed"])


def test_an_unreadable_pin_file_stops_trust_on_first_use(stores: dict[str, Path]) -> None:
    client = _Client(managed_fails=True)
    with pytest.raises(SshHostKeysUnreadableError) as caught:
        client_mod.apply_pinned_host_keys(client, writable=True)
    said = str(caught.value)
    assert str(stores["managed"]) in said
    assert "no host was trusted" in said and "Trust on first use" in said


def test_an_unreadable_user_known_hosts_stops_trust_on_first_use(
    stores: dict[str, Path],
) -> None:
    client = _Client(user_fails=True)
    with pytest.raises(SshHostKeysUnreadableError) as caught:
        client_mod.apply_pinned_host_keys(client, writable=True)
    assert str(stores["user"]) in str(caught.value)
    assert client.save_target is None


def test_with_unknown_hosts_rejected_an_unread_file_only_refuses_more(
    stores: dict[str, Path],
) -> None:
    """The default policy rejects every unknown host, so nothing can widen."""
    client = _Client(user_fails=True, managed_fails=True)
    client_mod.apply_pinned_host_keys(client, writable=False)
    assert client.save_target is None


def test_connect_never_reaches_the_host_when_the_pins_are_unreadable(
    stores: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    connected: list[Any] = []

    class _SshClient(_Client):
        def __init__(self) -> None:
            super().__init__(managed_fails=True)

        def load_system_host_keys(self) -> None:
            return None

        def set_missing_host_key_policy(self, _policy: Any) -> None:
            return None

        def connect(self, *args: Any, **kwargs: Any) -> None:
            connected.append((args, kwargs))

        def close(self) -> None:
            return None

    class _Paramiko:
        SSHClient = _SshClient
        MissingHostKeyPolicy = object
        BadHostKeyException = RuntimeError

        @staticmethod
        def RejectPolicy() -> object:  # noqa: N802 - paramiko's name
            return object()

    monkeypatch.setattr(client_mod, "_import_paramiko", lambda: _Paramiko)
    with pytest.raises(SshHostKeysUnreadableError):
        client_mod.connect("example.com", username="me", password="x", trust_first_use=True)
    assert connected == []
