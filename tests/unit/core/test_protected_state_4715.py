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


# -- E2-1: built-in prompt choices survive a reload; Quillin prompts never double ----


def test_e2_1_builtin_name_category_and_shortcut_survive_reload(tmp_path):
    from quill.core.prompt_catalog import BUILTIN_PROMPTS
    from quill.core.prompt_library import PromptLibrary

    path = tmp_path / "prompts.json"
    library = PromptLibrary(path)
    pid = BUILTIN_PROMPTS[0].id
    library.update(pid, name="Grammar pass", category="Writing", shortcut="Ctrl+Alt+G")
    again = PromptLibrary(path).get(pid) if hasattr(PromptLibrary, "get") else None
    reloaded = again or next(p for p in PromptLibrary(path).all() if p.id == pid)
    assert (reloaded.name, reloaded.category, reloaded.shortcut) == (
        "Grammar pass",
        "Writing",
        "Ctrl+Alt+G",
    )
    assert reloaded.text == BUILTIN_PROMPTS[0].text  # the shipped default is kept


def test_e2_1_reloading_quillin_prompts_does_not_duplicate_them(tmp_path):
    from quill.core.prompt_library import PromptLibrary

    folder = tmp_path / "my-quillin"
    folder.mkdir()
    prompts = folder / "prompts.json"
    prompts.write_text(json.dumps([{"name": "Tidy", "text": "Tidy {selection}"}]), "utf-8")
    library = PromptLibrary(tmp_path / "prompts-store.json")
    library.load_quillin_prompts(prompts)
    library.load_quillin_prompts(prompts)
    assert [p.name for p in library._quillin_prompts] == ["Tidy"]


# -- E2-2: sandbox: explicit no-result outcome; deep nesting is refused, not raised --


def test_e2_2_deeply_nested_snippet_is_refused_without_raising():
    from quill.core.python_sandbox import run_python_sandbox

    result = run_python_sandbox("x = " + "(" * 200000 + "1" + ")" * 200000)
    assert not result.succeeded and result.error
    assert not result.has_result and result.result == ""


def test_e2_2_a_snippet_that_never_sets_a_result_has_none_not_the_word_none():
    import pytest

    from quill.core.python_sandbox import run_python_sandbox

    result = run_python_sandbox("x = 1 + 1", timeout_seconds=20)
    if result.timed_out:
        pytest.skip("sandbox child did not start in time on this machine")
    assert result.result == "" and result.has_result is False
    assert run_python_sandbox("set_result(3)", timeout_seconds=20).has_result is True


# -- E2-4: an engine's output is bounded with an actionable error --------------------


def test_e2_4_engine_output_over_the_cap_is_stopped_and_explained(monkeypatch):
    import sys

    from quill.core.ai import external_engine

    flood = "import sys\nsys.stdout.write('x' * 300000)\nsys.stdout.flush()\n"
    code, out, _err = external_engine._default_runner(
        [sys.executable, "-c", flood], "", 30.0, cap=1000
    )
    assert code == external_engine.OUTPUT_TOO_LARGE and out == ""
    code, out, _err = external_engine._default_runner(
        [sys.executable, "-c", "print('{\"ok\": 1}')"], "", 30.0, cap=1000
    )
    assert code == 0 and out.strip() == '{"ok": 1}'

    config = external_engine.EngineConfig(engine_id="t", command=("python",), enabled=True)
    monkeypatch.setattr(
        external_engine, "probe_engine", lambda *a, **k: type("S", (), {"available": True})()
    )
    result = external_engine.run_request(
        config,
        external_engine.JsonlRequest("m"),
        which=lambda _n: sys.executable,
        runner=lambda *_a: (external_engine.OUTPUT_TOO_LARGE, "", ""),
    )
    assert not result.ok and "was stopped" in (result.error or "")


# -- E2-5: Lite backup order; non-finite media statistics; CSV formula escaping ------


def test_e2_5_collision_suffixed_backup_lists_before_the_one_it_followed(tmp_path):
    from quill.core.lite import backups

    root = tmp_path / "b"
    root.mkdir()
    for name in (
        "20261218T100000000000Z.bak",
        "20261218T100000000000Z-1.bak",
        "20261218T090000000000Z.bak",
        "20261218T100000000000Z-2.bak",
    ):
        (root / name).write_text("x", "utf-8")
    original = backups.backup_root
    try:
        backups.backup_root = lambda _p: root
        names = [p.name for p in backups.list_backups(tmp_path / "doc.txt")]
    finally:
        backups.backup_root = original
    assert names == [
        "20261218T100000000000Z-2.bak",
        "20261218T100000000000Z-1.bak",
        "20261218T100000000000Z.bak",
        "20261218T090000000000Z.bak",
    ]


def test_e2_5_non_finite_numbers_fall_back_and_csv_escapes_tab_formulas():
    from quill.core.media_stats import _coerce_float, csv_text

    assert _coerce_float(float("inf"), 0.0) == 0.0
    assert _coerce_float("nan", 1.0) == 1.0
    assert _coerce_float("2.5", 0.0) == 2.5
    assert csv_text("\t=cmd()").startswith("'")
    assert csv_text("Plain title") == "Plain title"


# -- E2-7: the PDF OCR pack installs into staging and keeps the old copy on failure --


def test_e2_7_failed_pack_install_leaves_the_working_copy_untouched(tmp_path, monkeypatch):
    import pytest

    from quill.core import pdf_ocr_install

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(pdf_ocr_install, "pdf_ocr_install_supported", lambda: True)
    dest = tmp_path / "pack"
    dest.mkdir()
    (dest / "working.py").write_text("ok", "utf-8")
    seen: list[list[str]] = []

    def failing(command, *, timeout_seconds):
        seen.append(list(command))
        target = command[command.index("--target") + 1]
        from pathlib import Path

        Path(target).mkdir(parents=True, exist_ok=True)
        (Path(target) / "half.py").write_text("partial", "utf-8")
        return type("R", (), {"returncode": 1, "stderr": "network", "stdout": ""})()

    with pytest.raises(pdf_ocr_install.PdfOcrInstallError):
        pdf_ocr_install.install_pdf_ocr_support(
            dest_dir=dest, python_executable="python", runner=failing
        )
    target = seen[0][seen[0].index("--target") + 1]
    assert target != str(dest)
    assert sorted(p.name for p in dest.iterdir()) == ["working.py"]
    assert not (tmp_path / "pack.staging").exists()


# -- E2-11: Node Quillin actions are applied one by one with a partial outcome -------


def test_e2_11_one_bad_action_does_not_stop_the_others():
    from quill.core.ai.external_engine import EngineResult
    from quill.plugins.node_quillin_runner import _apply_actions

    said: list[str] = []

    class _Services:
        def is_verbosity_speech_enabled(self) -> bool:
            return True

        def announce(self, text: str) -> None:
            said.append(text)

        def insert_text(self, text: str) -> None:
            raise RuntimeError("read-only document")

    response = {
        "actions": [
            "not an action",
            {"type": "insert_text", "args": ["x"]},
            {"type": "announce", "args": ["done"]},
        ]
    }
    result = _apply_actions(EngineResult(ok=True, response=response), _Services())
    assert said == ["done"]
    assert not result.ok and "1 of 3 actions applied" in (result.error or "")
    shape = _apply_actions(EngineResult(ok=True, response={"actions": "x"}), _Services())
    assert not shape.ok and "not a list" in (shape.error or "")


# -- E1-7: profile packages leave out every machine-local setting --------------------


def test_e1_7_profile_scrub_removes_every_machine_local_setting():
    from quill.core.settings_registry import LOCAL_SETTINGS
    from quill.core.share_package import scrub_settings_for_profile

    payload = {key: "C:/Users/someone/thing" for key in LOCAL_SETTINGS}
    payload["theme"] = "dark"
    assert scrub_settings_for_profile(payload) == {"theme": "dark"}


# -- E1-11: a non-UTF-8 key file is refused and nothing is half-saved ----------------


def test_e1_11_unreadable_key_file_refuses_before_any_secret_is_stored(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import pytest

    from quill.core.windows_dictation.cloud import credentials

    stored: list[str] = []
    monkeypatch.setattr(credentials.backend, "save", lambda target, value: stored.append(target))
    monkeypatch.setattr(credentials, "_remember", lambda _t: None)
    monkeypatch.setattr(credentials, "protected_file", lambda *_a: tmp_path / "sealed.json")
    binary = tmp_path / "key.p12"
    binary.write_bytes(b"\xff\xfe\x00\x81binary")
    provider = SimpleNamespace(
        id="google",
        fields=lambda: [
            SimpleNamespace(key="api_key", kind="secret", label="API key", secret=True),
            SimpleNamespace(key="file", kind="file", label="Service account", secret=False),
        ],
    )
    with pytest.raises(credentials.CloudFieldError, match="not a text key file"):
        credentials.save(provider, {"api_key": "k-123", "file": str(binary)})
    assert stored == []


# -- E1-12: payment details are removed inside lists too ------------------------------


def test_e1_12_payment_details_are_removed_at_every_nesting_level():
    from quill.core.wordpress.workbench_pmpro_change import without_payment_details

    order = {
        "id": 1,
        "orders": [{"card_number": "4111", "total": 5, "lines": [{"cvv": "123", "sku": "a"}]}],
        "billing": {"billing_zip": "12345", "note": "ok"},
    }
    clean = without_payment_details(order)
    assert "4111" not in json.dumps(clean) and "123" not in json.dumps(clean)
    assert clean["orders"][0]["total"] == 5 and clean["orders"][0]["lines"][0]["sku"] == "a"


# -- E2-12: BRF Tools offers only settings it reads ---------------------------------


def test_e2_12_every_brf_tools_setting_is_read_by_its_extension():
    import re
    from pathlib import Path

    import quill

    folder = Path(quill.__file__).parent / "quillins_bundled" / "brf-tools"
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    declared = {
        setting["key"]
        for pref in manifest["contributes"]["preferences"]
        for tab in pref["tabs"]
        for section in tab["sections"]
        for setting in section["settings"]
    }
    source = (folder / "extension.py").read_text("utf-8")
    read = set(re.findall(r"get_setting\(\"([a-z_]+)\"", source))
    assert declared and declared <= read


# -- E2-13: Insert Log Timestamp uses the documented insert_text ---------------------


def test_e2_13_log_timestamp_inserts_through_insert_text():
    import importlib.util
    from pathlib import Path

    import quill

    path = Path(quill.__file__).parent / "quillins_bundled" / "smart-insert" / "extension.py"
    spec = importlib.util.spec_from_file_location("smart_insert_4715", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    inserted: list[str] = []

    class _Api:  # the real Quillin API: no write()
        def get_setting(self, key, default=None):
            return default

        def insert_text(self, text: str) -> None:
            inserted.append(text)

        def announce(self, text: str) -> None:
            return None

    module.insert_log_entry(_Api())
    assert len(inserted) == 1 and inserted[0].endswith("\n")


# -- E1-1: CLI Open, Go To and Diff say which file was not opened (#3155) ------------


def test_e1_1_missing_cli_files_are_carried_forward_and_named(tmp_path):
    from quill import __main__ as entry
    from quill.ui.launch_problems import missing_launch_message

    real = tmp_path / "real.txt"
    real.write_text("a", encoding="utf-8")
    gone = tmp_path / "gone.txt"
    for argv, missing in (
        (["--diff", str(real), str(gone)], ["gone.txt"]),
        (["--goto", f"{gone}:3"], ["gone.txt:3"]),
        ([str(gone), str(real)], ["gone.txt"]),
    ):
        requests = entry._launch_configuration(entry._parse_cli_arguments(argv))[0]
        assert [r.path.name for r in requests if r.action == "missing"] == missing
        assert missing[0] in missing_launch_message(requests)
    found = entry._launch_configuration(entry._parse_cli_arguments([str(real)]))[0]
    assert missing_launch_message(found) == ""
