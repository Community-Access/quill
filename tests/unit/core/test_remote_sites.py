"""Unit tests for :mod:`quill.core.remote_sites` (issues #154, #155, #156, #157)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core import remote_sites
from quill.core.remote_sites import (
    PROTOCOL_FTP,
    PROTOCOL_S3,
    PROTOCOL_SFTP,
    PROTOCOL_WEBDAV,
    RemoteSite,
    default_port,
    delete_password,
    delete_site,
    load_password,
    load_sites,
    save_password,
    save_sites,
    upsert_site,
)


@pytest.fixture(autouse=True)
def _isolated_sites(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Force the remote-site JSON store into a temp directory per test."""

    def _tmp_path() -> Path:  # type: ignore[no-redef]
        return tmp_path

    monkeypatch.setattr(remote_sites, "_sites_path", lambda: tmp_path / "remote-sites.json")
    monkeypatch.setattr(remote_sites, "app_data_dir", lambda: tmp_path)

    def _no_real_store() -> None:
        # #5180: two tests here wrote to the real Windows Credential Manager of
        # whoever ran the suite. A test that saves a password asks for ``stores``.
        pytest.fail("this test reaches the real password store: use the 'stores' fixture")

    monkeypatch.setattr(remote_sites, "_credential_manager", _no_real_store)


def test_default_port_returns_conventional_ports() -> None:
    assert default_port(PROTOCOL_FTP) == 21
    assert default_port(PROTOCOL_SFTP) == 22
    assert default_port(PROTOCOL_WEBDAV) == 443
    assert default_port(PROTOCOL_S3) == 443
    assert default_port("unknown") == 0


def test_remote_site_normalisation_canonicalises_protocol_and_id() -> None:
    site = RemoteSite(
        id="",
        name="  Personal Box  ",
        protocol=" FTP ",
        host="box.example.com",
        port=0,
        username="alice",
        root_dir="/notes",
        trust_first_use=True,
        extra={"s3_region": "us-west-2", "extra_int": 12},
    )
    normalised = site.normalised()
    assert normalised.id  # derived from name when blank
    assert normalised.protocol == PROTOCOL_FTP
    assert normalised.port == 21  # default for FTP
    assert normalised.name == "Personal Box"
    assert normalised.extra == {"s3_region": "us-west-2", "extra_int": "12"}


def test_save_and_load_round_trips_sorted() -> None:
    upsert_site(
        RemoteSite(
            id="alpha",
            name="Alpha",
            protocol=PROTOCOL_S3,
            host="s3.amazonaws.com",
            extra={"s3_bucket": "b"},
        )
    )
    upsert_site(
        RemoteSite(
            id="beta",
            name="Beta",
            protocol=PROTOCOL_FTP,
            host="ftp.example.com",
        )
    )
    loaded = load_sites()
    assert [site.id for site in loaded] == ["alpha", "beta"]  # sorted by name
    # The on-disk file should contain normalised entries.
    raw = json.loads(Path(remote_sites._sites_path()).read_text(encoding="utf-8"))  # type: ignore[attr-defined]
    # Versioned envelope: {"schema_version", "sites": [...]}.
    assert raw["schema_version"] == 1
    assert {entry["id"] for entry in raw["sites"]} == {"alpha", "beta"}


def test_versioned_remote_sites_load_for_change(tmp_path: Path) -> None:
    path = tmp_path / "remote-sites.json"
    path.write_text(
        json.dumps({
            "schema_version": 1,
            "sites": [
                {
                    "id": "alpha",
                    "name": "Alpha",
                    "protocol": "ftp",
                    "host": "ftp.example.com",
                }
            ],
        }),
        encoding="utf-8",
    )
    loaded = load_sites(for_change=True)
    assert [site.id for site in loaded] == ["alpha"]


def test_upsert_replaces_existing_id() -> None:
    upsert_site(RemoteSite(id="x", name="X", protocol=PROTOCOL_SFTP, host="host"))
    upsert_site(RemoteSite(id="x", name="X2", protocol=PROTOCOL_SFTP, host="host"))
    loaded = load_sites()
    assert len(loaded) == 1
    assert loaded[0].name == "X2"


def test_delete_site_drops_matching_id(stores) -> None:
    upsert_site(RemoteSite(id="keep", name="Keep", protocol=PROTOCOL_FTP, host="h"))
    upsert_site(RemoteSite(id="drop", name="Drop", protocol=PROTOCOL_FTP, host="h"))
    remaining = delete_site("drop")
    assert [site.id for site in remaining] == ["keep"]


def test_password_store_falls_back_to_dpapi(stores, tmp_path: Path) -> None:
    """When the Windows credential manager is unavailable the DPAPI store is used.

    #5180: this used to write to the real Credential Manager of whoever ran the
    suite. Both stores are the ``stores`` fakes now, and with no manager the
    password must be in the encrypted file, never in the clear.
    """

    stores.manager = None
    save_password("site-a", "secret")
    kept = json.loads((tmp_path / "remote-site-secrets.json").read_text(encoding="utf-8"))
    assert set(kept) == {"site-a"}
    assert "secret" not in kept["site-a"]
    assert load_password("site-a") == "secret"
    assert delete_password("site-a") is True
    assert load_password("site-a") == ""


def test_delete_password_is_idempotent(stores) -> None:
    """#5180: against the fake Credential Manager, not the real one."""
    assert delete_password("never-existed") is False
    save_password("site-b", "another")
    assert stores.manager.items == {"QUILL:remote-site:site-b": "another"}
    assert delete_password("site-b") is True
    # Second call should not raise.
    assert delete_password("site-b") is False
    assert stores.manager.items == {}


def test_save_sites_handles_empty_list(tmp_path: Path) -> None:
    save_sites([])
    assert load_sites() == []


def test_load_reads_legacy_bare_list(monkeypatch, tmp_path) -> None:
    import json
    from pathlib import Path

    monkeypatch.setattr(remote_sites, "_sites_path", lambda: tmp_path / "remote-sites.json")
    # A pre-versioning file was a bare list; it must still load.
    legacy = [{"id": "a", "name": "Alpha", "host": "h", "username": "u"}]
    Path(remote_sites._sites_path()).write_text(json.dumps(legacy), encoding="utf-8")  # type: ignore[attr-defined]
    loaded = remote_sites.load_sites()
    assert [s.id for s in loaded] == ["a"]


def test_new_site_named_like_existing_gets_own_id_and_no_inherited_password(stores) -> None:
    """#3796: a new 'Work' must not replace 'Work' nor read its saved password."""

    first = RemoteSite(id="Work3796", name="Work", protocol=PROTOCOL_FTP, host="a.example")
    remote_sites.save_site_with_password(first, "host-a-secret")
    try:
        second = RemoteSite(id="Work3796", name="Work", protocol=PROTOCOL_FTP, host="b.example")
        saved = remote_sites.save_site_with_password(second, "")
        assert saved.id != "Work3796"
        assert {s.host for s in load_sites()} == {"a.example", "b.example"}
        assert load_password(saved.id) == ""
        assert load_password("Work3796") == "host-a-secret"
    finally:
        delete_password("Work3796")


def test_editing_host_without_new_password_drops_the_old_password(stores) -> None:
    old = RemoteSite(id="edit-pw-3796", name="E", protocol=PROTOCOL_FTP, host="a.example")
    remote_sites.save_site_with_password(old, "pw")
    try:
        moved = RemoteSite(id="edit-pw-3796", name="E", protocol=PROTOCOL_FTP, host="b.example")
        remote_sites.save_site_with_password(moved, "", previous=old)
        assert load_password("edit-pw-3796") == ""
    finally:
        delete_password("edit-pw-3796")


def test_editing_without_host_change_keeps_password(stores) -> None:
    old = RemoteSite(id="keep-pw-3796", name="E", protocol=PROTOCOL_FTP, host="a.example")
    remote_sites.save_site_with_password(old, "pw")
    try:
        renamed = RemoteSite(id="keep-pw-3796", name="E2", protocol=PROTOCOL_FTP, host="a.example")
        remote_sites.save_site_with_password(renamed, "", previous=old)
        assert load_password("keep-pw-3796") == "pw"
    finally:
        delete_password("keep-pw-3796")


def test_a_bad_port_loads_on_the_usual_port_and_hides_no_site(tmp_path: Path) -> None:
    """#2764 kept the list; #4714 row 29 keeps the row too, so a save cannot drop it."""
    (tmp_path / "remote-sites.json").write_text(
        json.dumps({
            "sites": [
                {"id": "bad", "name": "Bad", "protocol": "sftp", "port": "abc"},
                {"id": "huge", "name": "Huge", "port": 1e999},
                {"id": "far", "name": "Far", "port": 70000},
                {"id": "flag", "name": "Flag", "protocol": "sftp", "port": True},
                {"id": "text", "name": "Text", "port": " 2222 "},
                {"id": 7, "name": 12, "host": None, "extra": {"s3_region": None}},
                {"id": "ok", "name": "Ok", "host": "a.example"},
            ]
        }),
        encoding="utf-8",
    )
    ports = {site.id: site.port for site in load_sites()}
    assert ports == {
        "bad": 22,
        "huge": 21,
        "far": 21,
        "flag": 22,
        "text": 2222,
        "7": 21,
        "ok": 21,
    }
    # A save made from this list keeps every one of them.
    upsert_site(RemoteSite(id="new", name="New", protocol=PROTOCOL_FTP, host="b.example"))
    assert {site.id for site in load_sites()} == {*ports, "new"}


@pytest.mark.parametrize(
    ("saved", "trusted"),
    [
        (True, True),
        ("true", True),
        (1, True),
        (False, False),
        ("false", False),
        ("False", False),
        ("no", False),
        ("0", False),
        (0, False),
        (None, False),
        ("", False),
        ([1], False),
        ({"a": 1}, False),
        (2, False),
    ],
)
def test_trust_first_use_is_only_on_when_the_file_plainly_says_so(
    tmp_path: Path, saved: object, trusted: bool
) -> None:
    """#4714 row 29: bool("false") is True, so "false" used to trust a new host key."""
    (tmp_path / "remote-sites.json").write_text(
        json.dumps({
            "sites": [
                {"id": "s", "name": "S", "protocol": "sftp", "host": "h", "trust_first_use": saved}
            ]
        }),
        encoding="utf-8",
    )
    (site,) = load_sites()
    assert site.trust_first_use is trusted
    # And it stays that way through a save.
    upsert_site(site)
    stored = json.loads((tmp_path / "remote-sites.json").read_text(encoding="utf-8"))
    assert stored["sites"][0]["trust_first_use"] is trusted


class _FakeManager:
    """Windows Credential Manager, in memory, that can be told to refuse."""

    def __init__(self) -> None:
        self.items: dict[str, str] = {}
        self.refuse_save = False

    def credential_manager_available(self) -> bool:
        return True

    def save_generic_credential(self, target: str, secret: str, *, user_name: str) -> None:
        if self.refuse_save:
            raise OSError(5, "CredWriteW failed")
        self.items[target] = secret

    def load_generic_credential(self, target: str):
        from types import SimpleNamespace

        return SimpleNamespace(secret=self.items[target]) if target in self.items else None

    def delete_generic_credential(self, target: str) -> bool:
        return self.items.pop(target, None) is not None


@pytest.fixture
def stores(monkeypatch: pytest.MonkeyPatch):
    """Both password stores faked: no real Credential Manager, no real DPAPI."""
    from types import SimpleNamespace

    manager = _FakeManager()
    state = SimpleNamespace(manager=manager, dpapi_works=True, started=[])

    def protect(secret: str) -> str:
        if not state.dpapi_works:
            raise OSError("CryptProtectData failed")
        return "enc:" + secret[::-1]

    def unprotect(encoded: str) -> str:
        if not state.dpapi_works or not encoded.startswith("enc:"):
            raise OSError("CryptUnprotectData failed")
        return encoded[4:][::-1]

    monkeypatch.setattr(remote_sites, "_credential_manager", lambda: state.manager)
    monkeypatch.setattr(remote_sites, "_protector", lambda: (protect, unprotect))
    return state


def test_a_password_the_first_store_refuses_is_found_again_in_the_second(
    stores, tmp_path: Path
) -> None:
    """#4711 B01: it was saved to the encrypted file and then looked for only in
    Credential Manager, so the site came back with no password."""
    stores.manager.refuse_save = True
    save_password("site-x", "s3cret")
    assert stores.manager.items == {}
    assert "s3cret" not in (tmp_path / "remote-site-secrets.json").read_text(encoding="utf-8")
    assert load_password("site-x") == "s3cret"
    # Saved again once the first store works: one copy, and delete removes it.
    stores.manager.refuse_save = False
    save_password("site-x", "newer")
    assert load_password("site-x") == "newer"
    assert json.loads((tmp_path / "remote-site-secrets.json").read_text(encoding="utf-8")) == {}
    assert delete_password("site-x") is True
    assert load_password("site-x") == ""


def test_no_protected_store_means_no_password_saved_anywhere(
    stores, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#4711 B01: a Windows failure fell through to the macOS store, which starts
    a program with the password on its command line."""
    import subprocess

    started: list[object] = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: started.append(a))
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: started.append(a))
    stores.manager.refuse_save = True
    stores.dpapi_works = False
    site = RemoteSite(id="np", name="NP", protocol=PROTOCOL_SFTP, host="h.example")
    with pytest.raises(remote_sites.RemoteSecretError) as caught:
        remote_sites.save_site_with_password(site, "hunter2")
    assert caught.value.code == "QUILL-REMOTE-SECRET-STORE"
    assert started == []
    assert load_password("np") == ""
    assert [s.id for s in load_sites()] == ["np"]  # the site itself was saved
    for path in tmp_path.iterdir():
        assert "hunter2" not in path.read_text(encoding="utf-8", errors="replace")


def test_the_macos_store_is_never_reached_on_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    monkeypatch.setattr(sys, "platform", "win32")
    protect, unprotect = remote_sites._protector()
    assert protect.__module__ == "quill.platform.windows.dpapi"
    assert unprotect.__module__ == "quill.platform.windows.dpapi"
    monkeypatch.setattr(sys, "platform", "darwin")
    protect, _unprotect = remote_sites._protector()
    assert protect.__module__ == "quill.platform.macos.keychain"


def test_a_damaged_secrets_file_is_not_written_over(stores, tmp_path: Path) -> None:
    """Other sites' passwords live in that file; a save must not replace it."""
    stores.manager = None
    path = tmp_path / "remote-site-secrets.json"
    path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(remote_sites.RemoteSecretError):
        save_password("site-y", "pw")
    assert path.read_text(encoding="utf-8") == "{ not json"


def test_emptying_the_password_box_forgets_the_password(stores) -> None:
    old = RemoteSite(id="clr", name="C", protocol=PROTOCOL_FTP, host="a.example")
    remote_sites.save_site_with_password(old, "pw")
    same = RemoteSite(id="clr", name="C", protocol=PROTOCOL_FTP, host="a.example")
    remote_sites.save_site_with_password(same, "", previous=old)
    assert load_password("clr") == "pw"  # an unread box is not a cleared one
    remote_sites.save_site_with_password(same, "", previous=old, forget_password=True)
    assert load_password("clr") == ""


def test_a_new_site_does_not_inherit_a_password_a_deleted_site_left(stores) -> None:
    stores.manager.items["QUILL:remote-site:Ghost"] = "left-behind"
    site = RemoteSite(id="Ghost", name="Ghost", protocol=PROTOCOL_FTP, host="new.example")
    saved = remote_sites.save_site_with_password(site, "")
    assert load_password(saved.id) == ""


def test_a_password_that_cannot_be_removed_is_reported_not_sent_to_the_new_host(
    stores,
) -> None:
    old = RemoteSite(id="stuck", name="S", protocol=PROTOCOL_FTP, host="a.example")
    remote_sites.save_site_with_password(old, "pw")
    stores.manager.delete_generic_credential = lambda target: False
    moved = RemoteSite(id="stuck", name="S", protocol=PROTOCOL_FTP, host="b.example")
    with pytest.raises(remote_sites.RemoteSecretError):
        remote_sites.save_site_with_password(moved, "", previous=old)


@pytest.mark.parametrize(
    "change",
    [
        lambda: upsert_site(
            RemoteSite(id="new", name="New", protocol=PROTOCOL_FTP, host="b.example")
        ),
        lambda: delete_site("one"),
    ],
)
def test_an_unreadable_sites_file_is_never_rewritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change
) -> None:
    """#2764: a locked file read as no sites, and the next save kept only one."""
    from quill.core.storage import StoreUnreadableError

    save_sites([RemoteSite(id="one", name="One", protocol=PROTOCOL_FTP, host="a.example")])
    path = tmp_path / "remote-sites.json"
    before = path.read_bytes()
    real = Path.read_text

    def locked(self: Path, *args: object, **kwargs: object) -> str:
        if self == path:
            raise PermissionError(32, "The process cannot access the file")
        return real(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", locked)
    with pytest.raises(StoreUnreadableError):
        change()
    monkeypatch.setattr(Path, "read_text", real)
    assert path.read_bytes() == before
    path.write_text('{"sites": 5}', encoding="utf-8")
    with pytest.raises(StoreUnreadableError):
        change()
    assert path.read_text(encoding="utf-8") == '{"sites": 5}'
