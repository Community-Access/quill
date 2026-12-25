"""Tests for the SSH client policy path (SEC-9, H-3-core).

These tests cover the *policy* chosen for unknown host keys without ever
opening a real network connection. The :class:`paramiko.SSHClient` is
stubbed at the module boundary so the connect function can be exercised
deterministically in CI on every platform.
"""

from __future__ import annotations

from typing import Any

import pytest


class _StubSSHClient:
    """Minimal paramiko.SSHClient stand-in recording the policy choice."""

    def __init__(self) -> None:
        self.loaded_system_keys = False
        self.chosen_policy_cls: type | None = None
        self.connect_called = False
        self.connected: dict[str, Any] = {}

    def load_system_host_keys(self) -> None:
        self.loaded_system_keys = True

    def set_missing_host_key_policy(self, policy: object) -> None:
        self.chosen_policy_cls = type(policy)

    # The pinned keys load: since #4717 A02 a failure here stops trust on first
    # use instead of being swallowed, so the stand-in has to answer.
    def get_host_keys(self) -> Any:
        from types import SimpleNamespace

        return SimpleNamespace(load=lambda _filename: None)

    def load_host_keys(self, _filename: str) -> None:
        return None

    def close(self) -> None:
        return None

    def connect(self, **kwargs: Any) -> None:
        self.connect_called = True
        self.connected = dict(kwargs)

    def open_sftp(self) -> object:
        return object()


class _StubParamiko:
    """Drop-in for the ``paramiko`` module the connect function imports."""

    def __init__(self) -> None:
        self.client = _StubSSHClient()
        # Each "policy" is just a class; the connect function never inspects
        # the instance, only ``set_missing_host_key_policy(policy)`` is
        # called. We tag the chosen class on the recorded client instead.
        self._AutoAddPolicy = type("AutoAddPolicy", (), {})
        self._RejectPolicy = type("RejectPolicy", (), {})
        self._WarningPolicy = type("WarningPolicy", (), {})

    @property
    def AutoAddPolicy(self):  # noqa: N802 - paramiko API
        return self._AutoAddPolicy

    @property
    def RejectPolicy(self):  # noqa: N802 - paramiko API
        return self._RejectPolicy

    @property
    def WarningPolicy(self):  # noqa: N802 - paramiko API
        return self._WarningPolicy

    @property
    def SSHClient(self):  # noqa: N802 - paramiko API
        client = self.client

        def factory() -> _StubSSHClient:
            return client

        return factory


@pytest.fixture
def stub_paramiko(monkeypatch: pytest.MonkeyPatch) -> _StubParamiko:
    from quill.core.ssh import client as client_mod

    stub = _StubParamiko()
    monkeypatch.setattr(client_mod, "_import_paramiko", lambda: stub)
    return stub


def test_default_rejects_unknown_host_keys(
    stub_paramiko: _StubParamiko, monkeypatch: pytest.MonkeyPatch
) -> None:
    """H-3-core: with the default (settings) value, RejectPolicy is used."""
    from quill.core.ssh import client as client_mod

    # Default trust_first_use value is False; ensure settings default agrees.
    monkeypatch.setattr(
        "quill.core.settings.load_settings",
        lambda: type("S", (), {"ssh_trust_first_use": False})(),
    )
    client_mod.connect("example.com", username="alice", auth="password", password="x")
    assert stub_paramiko.client.chosen_policy_cls is stub_paramiko.RejectPolicy


def test_trust_first_use_overrides_to_auto_add(
    stub_paramiko: _StubParamiko,
) -> None:
    """H-3-core: explicit trust_first_use=True is the only way to accept an unknown key."""
    from quill.core.ssh import client as client_mod

    client_mod.connect(
        "example.com", username="alice", auth="password", password="x", trust_first_use=True
    )
    assert stub_paramiko.client.chosen_policy_cls is not None
    assert stub_paramiko.client.chosen_policy_cls.__name__ == "_TrustOnFirstUsePolicy"


def test_setting_ssh_trust_first_use_drives_policy(
    stub_paramiko: _StubParamiko, monkeypatch: pytest.MonkeyPatch
) -> None:
    """H-3-core: a Settings value of True is honored when not overridden."""
    from quill.core.ssh import client as client_mod

    monkeypatch.setattr(
        "quill.core.settings.load_settings",
        lambda: type("S", (), {"ssh_trust_first_use": True})(),
    )
    client_mod.connect("example.com", username="alice", auth="password", password="x")
    assert stub_paramiko.client.chosen_policy_cls is not None
    assert stub_paramiko.client.chosen_policy_cls.__name__ == "_TrustOnFirstUsePolicy"


def test_load_system_host_keys_always_runs(stub_paramiko: _StubParamiko) -> None:
    """H-3-core: known_hosts are always loaded; the policy only governs unknowns."""
    from quill.core.ssh import client as client_mod

    client_mod.connect("example.com", username="alice", auth="password", password="x")
    assert stub_paramiko.client.loaded_system_keys is True


# --- the install hint that works (#1443) --------------------------------------


def test_a_missing_paramiko_names_quills_own_interpreter(monkeypatch):
    """'pip install paramiko' sent a real user in a circle: it lands in the
    system Python, and QUILL runs its own. The hint must name this
    interpreter and say to restart."""
    import builtins
    import sys

    from quill.core.ssh import client

    real_import = builtins.__import__

    def _no_paramiko(name, *args, **kwargs):
        if name == "paramiko":
            raise ModuleNotFoundError("No module named 'paramiko'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _no_paramiko)
    with pytest.raises(client.SshDependencyError) as caught:
        client._import_paramiko()
    text = str(caught.value)
    assert sys.executable in text
    assert "-m pip install paramiko" in text
    assert "restart QUILL" in text


def test_a_broken_paramiko_reports_the_real_failure(monkeypatch):
    """Present-but-broken is a different fact from absent; telling somebody to
    install a package they installed is how #1443 went in a circle."""
    import builtins

    from quill.core.ssh import client

    real_import = builtins.__import__

    def _broken_paramiko(name, *args, **kwargs):
        if name == "paramiko":
            raise ImportError("DLL load failed while importing _cffi_backend")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _broken_paramiko)
    with pytest.raises(client.SshDependencyError) as caught:
        client._import_paramiko()
    text = str(caught.value)
    assert "installed but could not be loaded" in text
    assert "_cffi_backend" in text
    assert "pip install paramiko" not in text


# -- the trust-on-first-use policy itself ------------------------------------


class _Key:
    def __init__(self, blob: str, name: str = "ssh-ed25519") -> None:
        self.blob = blob
        self.name = name

    def get_name(self) -> str:
        return self.name

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Key) and (self.name, self.blob) == (other.name, other.blob)

    def __hash__(self) -> int:
        return hash((self.name, self.blob))


class _HostKeys:
    def __init__(self) -> None:
        self.entries: dict[str, dict[str, _Key]] = {}

    def lookup(self, hostname: str) -> dict[str, _Key] | None:
        return self.entries.get(hostname)

    def add(self, hostname: str, keytype: str, key: _Key) -> None:
        self.entries.setdefault(hostname, {})[keytype] = key


class _PolicyClient:
    def __init__(self, filename: str | None) -> None:
        self.host_keys = _HostKeys()
        self._host_keys_filename = filename
        self.saved: list[str] = []

    def get_host_keys(self) -> _HostKeys:
        return self.host_keys

    def save_host_keys(self, filename: str) -> None:
        self.saved.append(filename)


class _BadHostKey(Exception):
    def __init__(self, hostname: str, got: object, expected: object) -> None:
        super().__init__(hostname)
        self.got = got
        self.expected = expected


def _paramiko_with_policies() -> Any:
    from types import SimpleNamespace

    return SimpleNamespace(MissingHostKeyPolicy=object, BadHostKeyException=_BadHostKey)


def test_tofu_on_accepts_an_unknown_key_and_persists_it() -> None:
    from quill.core.ssh import client as client_mod

    policy = client_mod.trust_on_first_use_policy(_paramiko_with_policies())
    fake = _PolicyClient("C:/quill/known_hosts")
    key = _Key("first")
    policy.missing_host_key(fake, "example.com", key)
    assert fake.host_keys.lookup("example.com") == {"ssh-ed25519": key}
    assert fake.saved == ["C:/quill/known_hosts"]


def test_tofu_without_a_save_target_pins_in_memory_only() -> None:
    from quill.core.ssh import client as client_mod

    policy = client_mod.trust_on_first_use_policy(_paramiko_with_policies())
    fake = _PolicyClient(None)
    policy.missing_host_key(fake, "example.com", _Key("first"))
    assert fake.host_keys.lookup("example.com") is not None
    assert fake.saved == []


def test_tofu_rejects_a_key_that_differs_from_the_pinned_one() -> None:
    from quill.core.ssh import client as client_mod

    policy = client_mod.trust_on_first_use_policy(_paramiko_with_policies())
    fake = _PolicyClient("C:/quill/known_hosts")
    pinned = _Key("first")
    fake.host_keys.add("example.com", "ssh-ed25519", pinned)
    with pytest.raises(_BadHostKey) as caught:
        policy.missing_host_key(fake, "example.com", _Key("changed"))
    assert caught.value.expected is pinned
    assert fake.host_keys.lookup("example.com") == {"ssh-ed25519": pinned}
    assert fake.saved == []


def test_tofu_off_rejects_an_unknown_key(stub_paramiko: _StubParamiko) -> None:
    from quill.core.ssh import client as client_mod

    client_mod.connect(
        "example.com", username="alice", auth="password", password="x", trust_first_use=False
    )
    assert stub_paramiko.client.chosen_policy_cls is stub_paramiko.RejectPolicy
