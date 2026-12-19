"""Protected state and extension host (#4715): one regression test per item.

Each test names its item (E1-n / E2-n). Nothing here touches the network, a
real credential store or a child process.
"""

from __future__ import annotations

import json

# -- E1-9: webhook Edit keeps the secret it did not change (#3182) -------------------


def _hook_ident() -> dict[str, str]:
    raw = {
        "id": 7,
        "active": True,
        "events": ["push"],
        "config": {"url": "https://old.example/h", "content_type": "json", "secret": "********"},
    }
    return {"repo": "o/r", "id": "7", "raw_json": json.dumps(raw)}


def test_e1_9_toggling_active_sends_no_config_so_the_secret_survives():
    from quill.core.github.sheets_misc import _compose_hook

    requests = _compose_hook(_hook_ident(), {"active": False})
    assert requests == [("PATCH", "/repos/o/r/hooks/7", {"active": False})]


def test_e1_9_changing_the_address_patches_only_that_field_of_the_config():
    from quill.core.github.sheets_misc import _compose_hook

    requests = _compose_hook(_hook_ident(), {"address": "https://new.example/h"})
    assert requests == [("PATCH", "/repos/o/r/hooks/7/config", {"url": "https://new.example/h"})]
    for _method, _route, body in requests:
        assert "secret" not in json.dumps(body)


# -- E2-18: Quillin fetch connects only to the address it vetted (#2708) -------------


def test_e2_18_fetch_connects_to_the_vetted_address_not_a_rebound_one(monkeypatch):
    import urllib.request

    import pytest

    from quill.core.quillins import fetch_guard

    answers = iter([["93.184.216.34"], ["127.0.0.1"], ["127.0.0.1"]])
    monkeypatch.setattr(fetch_guard, "_resolve_addresses", lambda host: next(answers))
    dialled: list[tuple[str, int]] = []

    def connect(address, timeout=None, *args, **kwargs):
        dialled.append(address)
        raise OSError("test: nothing leaves the machine")

    monkeypatch.setattr(fetch_guard.socket, "create_connection", connect)
    opener = urllib.request.build_opener(
        *fetch_guard.pinned_handlers("https://rebind.example/x", None)
    )
    with pytest.raises(OSError):
        opener.open("https://rebind.example/x", timeout=1)
    assert dialled == [("93.184.216.34", 443)]


def test_e2_18_a_name_resolving_to_a_private_address_is_refused_before_any_connect(
    monkeypatch,
):
    import pytest

    from quill.core.quillins import fetch_guard

    monkeypatch.setattr(fetch_guard, "_resolve_addresses", lambda host: ["10.0.0.5"])
    with pytest.raises(fetch_guard.FetchRefused, match="blocked address"):
        fetch_guard.pinned_handlers("https://inside.example/", None)
    monkeypatch.setattr(fetch_guard, "_resolve_addresses", lambda host: [])
    with pytest.raises(fetch_guard.FetchRefused, match="could not be resolved"):
        fetch_guard.pinned_handlers("https://nowhere.example/", None)


# -- E1-5: reading the assistant key has no side effects (#3035) ---------------------


def test_e1_5_reading_the_assistant_key_neither_migrates_nor_deletes(monkeypatch, tmp_path):
    from quill.core import assistant_ai

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(assistant_ai, "_load_api_key_from_credential_manager", lambda: "")
    monkeypatch.setattr(assistant_ai, "protect_secret", lambda secret: f"enc:{secret}")
    monkeypatch.setattr(assistant_ai, "unprotect_secret", lambda blob: blob[4:])
    saved: list[str] = []
    monkeypatch.setattr(assistant_ai, "_save_api_key_with_credential_manager", lambda s: False)
    assistant_ai.save_assistant_api_key("file-key")
    path = assistant_ai.assistant_secret_path()
    assert path.exists()

    # Now the store "works", and unlink would fail: a read must touch neither.
    monkeypatch.setattr(
        assistant_ai, "_save_api_key_with_credential_manager", lambda s: saved.append(s) or True
    )

    def _no_unlink(*_a, **_k):
        raise OSError("locked")

    monkeypatch.setattr(type(path), "unlink", _no_unlink)
    assert assistant_ai.stored_assistant_api_key() == "file-key"
    assert saved == [] and path.exists()


def test_e1_5_an_unreadable_credential_store_does_not_escape_the_getter(monkeypatch, tmp_path):
    from quill.core import assistant_ai

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))

    def _broken() -> str:
        raise OSError("credential store unavailable")

    monkeypatch.setattr(assistant_ai, "_load_api_key_from_credential_manager", _broken)
    assert assistant_ai.stored_assistant_api_key() == ""


# -- E1-6: a publishing password that cannot be unlocked is a safe outcome (#2366) ---


def test_e1_6_dpapi_failure_returns_no_secret_and_keeps_the_file(monkeypatch, tmp_path):
    from quill.core import publishing

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(publishing, "_load_secret_from_credential_manager", lambda *_a: "")
    monkeypatch.setattr(publishing, "_save_secret_with_credential_manager", lambda *_a: False)
    monkeypatch.setattr(publishing, "protect_secret", lambda secret: f"enc:{secret}")
    publishing.save_publishing_secret("site-1", "app-password")

    def _cannot(_blob: str) -> str:
        raise OSError("CryptUnprotectData failed")

    monkeypatch.setattr(publishing, "unprotect_secret", _cannot)
    assert publishing.load_publishing_secret("site-1") == ""
    assert publishing.publishing_secret_unlock_failed("site-1") is True
    assert publishing._publishing_secret_path("site-1").exists()


# -- E2-7: git worktree add never reads a ref as an option; case-blind containment ---


class _GitRecorder:
    def __init__(self) -> None:
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, argv, *args, **kwargs):
        from types import SimpleNamespace

        self.calls.append(tuple(argv))
        return SimpleNamespace(returncode=0, stdout="", stderr="", output="")


def test_e2_7_option_like_refs_are_refused_before_git_runs(tmp_path):
    from quill.core import git_worktree

    runner = _GitRecorder()
    repo = tmp_path / "repo"
    repo.mkdir()
    for kwargs in (
        {"branch": "--upload-pack=calc.exe"},
        {"branch": "feature", "create_branch": True, "from_ref": "-x"},
    ):
        result = git_worktree.add_worktree(runner, str(repo), str(tmp_path / "wt"), **kwargs)
        assert not result.ok and "cannot start with a dash" in result.message
    assert not any("add" in call for call in runner.calls)


def test_e2_7_positional_paths_and_refs_follow_a_double_dash(tmp_path):
    from quill.core import git_worktree

    runner = _GitRecorder()
    repo = tmp_path / "repo"
    repo.mkdir()
    git_worktree.add_worktree(runner, str(repo), str(tmp_path / "wt"), "feature")
    added = [call for call in runner.calls if "add" in call][0]
    assert added[added.index("add") + 1] == "--"


def test_e2_7_a_path_inside_the_repo_in_other_case_is_still_inside(tmp_path):
    import os

    import pytest

    from quill.core import git_worktree

    if os.path.normcase("A") != "a":
        pytest.skip("case-insensitive paths are a Windows rule")
    repo = tmp_path / "Repo"
    repo.mkdir()
    inside = str(tmp_path / "REPO" / "wt")
    assert "cannot live inside" in git_worktree._refuse_new_path(str(repo), inside)


# -- E2-8: snippets read the clipboard only with clipboard.read and ${clipboard} -----


def test_e2_8_snippet_reads_clipboard_only_when_granted_and_used():
    from types import SimpleNamespace

    from quill.core.quillins.snippets import snippet_clipboard

    reads: list[int] = []

    def read() -> str:
        reads.append(1)
        return "copied"

    granted = SimpleNamespace(capabilities=("clipboard.read",))
    refused = SimpleNamespace(capabilities=())
    assert snippet_clipboard("Hello ${selection}", granted, read) == ""
    assert snippet_clipboard("Paste ${clipboard}", refused, read) == ""
    assert reads == []
    assert snippet_clipboard("Paste ${clipboard}", granted, read) == "copied"
    assert reads == [1]
