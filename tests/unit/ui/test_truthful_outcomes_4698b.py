"""Truthful outcomes, second set (#4698 rows 17, 18, 20, 21, 23, 24, 25, 26).

Each test drives the real handler with the smallest stand-in for its widgets,
and checks what the person is told and what is left behind on failure.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("wx")


class _List:
    def __init__(self) -> None:
        self.items: list[str] = []
        self.selection = -1

    def Clear(self) -> None:  # noqa: N802
        self.items = []

    def Set(self, items: list[str]) -> None:  # noqa: N802
        self.items, self.selection = list(items), -1

    def SetSelection(self, index: int) -> None:  # noqa: N802
        self.selection = index

    def GetSelection(self) -> int:  # noqa: N802
        return self.selection

    def SetFocus(self) -> None:  # noqa: N802
        pass


# -- row 17: a failed library search forgets the last search's books ----------


def test_a_failed_library_search_leaves_no_old_books_behind(monkeypatch) -> None:
    from quill.core.library.model import LibraryError
    from quill.ui import library_dialog as mod

    monkeypatch.setattr(mod.wx, "BeginBusyCursor", lambda: None)
    monkeypatch.setattr(mod.wx, "EndBusyCursor", lambda: None)
    monkeypatch.setattr(mod.wx, "SafeYield", lambda *_a: None)
    dialog = mod.LibraryDialog.__new__(mod.LibraryDialog)
    said: list[str] = []
    dialog._set_status = said.append  # type: ignore[method-assign]
    dialog.query = SimpleNamespace(GetValue=lambda: "moby dick")
    dialog.results = _List()
    dialog._results = ["an old book"]  # type: ignore[list-item]
    dialog._works = ["an old work"]  # type: ignore[list-item]
    dialog._shown = ["an old work"]  # type: ignore[list-item]
    dialog._selected_sources = lambda: ("gutenberg",)  # type: ignore[method-assign]
    dialog._safe_mode = False
    dialog._data_dir = Path(".")
    monkeypatch.setattr(mod.catalogs_module, "load", lambda _d: [])
    monkeypatch.setattr(mod.catalogs_module, "enabled_urls", lambda _c: [])

    def fail(*_a: Any, **_k: Any) -> list[Any]:
        raise LibraryError("the catalogue did not answer")

    dialog._job = None
    dialog.search_btn = SimpleNamespace(SetLabel=lambda *_a: None)
    monkeypatch.setattr(mod, "_dispatch", lambda fn: fn())
    from tests.wx_session import patch_call_after

    patch_call_after(monkeypatch)
    dialog._search_fn = fail
    dialog._on_search(None)
    assert dialog._results == [] and dialog._works == [] and dialog._shown == []
    assert said[-1].startswith("Search failed:") and "did not answer. No results" in said[-1]


# -- row 18: List Studio Import says when there is nothing to import -----------


def test_read_import_file_names_an_unreadable_and_an_empty_file(tmp_path: Path) -> None:
    from quill.core.lists.import_source import read_import_file

    empty = tmp_path / "empty.txt"
    empty.write_text("  \n", encoding="utf-8")
    assert read_import_file(empty) == ("", "empty.txt has no text to import.")
    text, problem = read_import_file(tmp_path / "gone.txt")
    assert text == "" and problem.startswith("gone.txt could not be read")
    full = tmp_path / "list.txt"
    full.write_text("- one\n", encoding="utf-8")
    assert read_import_file(full) == ("- one\n", "")


def test_list_studio_import_of_nothing_is_said_and_keeps_the_list(monkeypatch) -> None:
    from quill.ui import dialog_contract
    from quill.ui import list_studio_dialog as mod

    shown: list[str] = []
    monkeypatch.setattr(
        dialog_contract, "show_message_box", lambda message, *_a, **_k: shown.append(message)
    )
    dialog = mod.ListStudioDialog.__new__(mod.ListStudioDialog)
    dialog._wx = SimpleNamespace(OK=4)
    dialog.dialog = None
    before = object()
    dialog._flat = before  # type: ignore[assignment]
    dialog._import_text("", "notes.txt has no text to import.")
    assert shown == ["notes.txt has no text to import. Your list is unchanged."]
    assert dialog._flat is before
    dialog._import_text("   ")
    assert shown[-1] == "There is no text to import. Your list is unchanged."


# -- row 20: Quillin preferences show every page and say a failed save ---------


def _quillin_prefs_run(monkeypatch, pages: list[dict], save: Any) -> tuple[list[str], list[str]]:
    import wx

    from quill.core import quillin_settings
    from quill.ui import dialog_contract
    from quill.ui import quillin_prefs_dialog as mod

    built: list[str] = []
    monkeypatch.setattr(
        mod, "_build_tab_content", lambda _p, _s, tab, *_a: built.append(tab.get("title", ""))
    )
    monkeypatch.setattr(mod, "_collect_values", lambda _refs: {"k": 1})
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", lambda *_a, **_k: wx.ID_OK)
    monkeypatch.setattr(quillin_settings, "load_settings", lambda _id: {})
    monkeypatch.setattr(quillin_settings, "save_settings", save)
    said: list[str] = []
    manifest = SimpleNamespace(
        id="demo", name="Demo", contributes=SimpleNamespace(preferences=pages)
    )
    mod.build_quillin_pref_dialog(None, manifest, said.append)
    return built, said


def test_every_preference_page_is_shown(monkeypatch, wx_session_app) -> None:
    pages = [
        {"title": "General", "tabs": [{"id": "a", "title": "Basics"}]},
        {"title": "Voices", "tabs": [{"id": "b", "title": "Speech"}]},
    ]
    built, said = _quillin_prefs_run(monkeypatch, pages, lambda *_a: None)
    assert built == ["General: Basics", "Voices: Speech"]
    assert said == ["Demo preferences saved"]


def test_a_failed_preference_save_is_said(monkeypatch, wx_session_app) -> None:
    def refuse(*_a: Any) -> None:
        raise OSError("the disk is full")

    pages = [{"title": "General", "tabs": [{"id": "a", "title": "Basics"}]}]
    _built, said = _quillin_prefs_run(monkeypatch, pages, refuse)
    assert said == ["Demo preferences could not be saved: the disk is full. Nothing changed."]


# -- row 21: Quick Insert says when nothing matches ----------------------------


def test_quick_insert_says_no_matches_once_and_enter_on_nothing(monkeypatch) -> None:
    from quill.ui import quick_insert_dialog as mod

    dialog = mod.QuickInsertDialog.__new__(mod.QuickInsertDialog)
    said: list[str] = []
    dialog._announce = said.append
    dialog._entries = []
    dialog._visible = []
    dialog._chosen = None
    dialog._had_matches = True
    query = {"text": "zzz"}
    dialog._filter_ctrl = SimpleNamespace(GetValue=lambda: query["text"])
    dialog._list = SimpleNamespace(DeleteAllItems=lambda: None, GetFirstSelected=lambda: -1)
    dialog._preview = SimpleNamespace(SetValue=lambda _t: None)
    dialog._rebuild()
    query["text"] = "zzzz"
    dialog._rebuild()  # still nothing: not said again on every keystroke
    assert said == ["No abbreviations match zzz."]
    dialog._on_accept(None)
    assert said[-1] == "Nothing matches, so there is nothing to insert."
    assert dialog.chosen is None


# -- row 23: Scribe conversions say a missing folder and a failed copy ---------


def test_open_folder_says_a_folder_that_is_gone(tmp_path: Path) -> None:
    from quill.ui.scribe_conversions_window import _open_folder

    said: list[str] = []
    _open_folder(tmp_path / "gone", said.append)
    assert said and "is no longer there" in said[0]


def test_copy_details_says_a_refused_clipboard(monkeypatch) -> None:
    from quill.ui import outcome_announce
    from quill.ui.scribe_conversions_window import _copied

    monkeypatch.setattr(outcome_announce, "write_clipboard_text", lambda _wx, _t: False)
    assert _copied("details") == outcome_announce.CLIPBOARD_FAILED
    monkeypatch.setattr(outcome_announce, "write_clipboard_text", lambda _wx, _t: True)
    assert _copied("details") == "Details copied."


# -- row 24: resuming a branch says a failed save and keeps the selection ------


def test_resume_branch_says_a_failed_save_and_keeps_selection(monkeypatch) -> None:
    from quill.ui import session_browser as mod

    rows = (SimpleNamespace(turn_id="t1", label="one"), SimpleNamespace(turn_id="t2", label="two"))
    monkeypatch.setattr(mod, "resume", lambda session, _turn: session)
    monkeypatch.setattr(mod, "branch_rows", lambda _s: rows)
    monkeypatch.setattr(mod, "summarize_session", lambda _s: "Two turns.")

    def refuse(_session: Any) -> None:
        raise OSError("read-only folder")

    monkeypatch.setattr(mod, "save_session", refuse)
    browser = mod.SessionBrowserDialog.__new__(mod.SessionBrowserDialog)
    said: list[str] = []
    browser._announce = said.append
    browser._session = object()
    browser._rows = rows
    browser.branch_list = _List()
    browser.branch_list.selection = 1
    browser._on_jump(None)
    assert browser.branch_list.GetSelection() == 1
    assert said[0].startswith("Resumed branch. Two turns. It could not be saved")


# -- row 25: a failed right-click verb write is tried again next time ----------


def test_shell_verbs_are_only_recorded_once_written(monkeypatch) -> None:
    from quill.ui import settings_live_switches as mod

    def refuse(_settings: Any) -> None:
        raise OSError("the key is locked")

    monkeypatch.setattr(mod, "_shell_snapshot", lambda _s: ("on",))
    monkeypatch.setattr(mod, "_apply_shell_verbs", refuse)
    host = SimpleNamespace(_shell_verbs_applied=("off",), settings=object())
    assert mod.apply_shell_verbs_if_changed(host) is False
    assert host._shell_verbs_applied == ("off",)  # so the next OK tries again
    written: list[object] = []
    monkeypatch.setattr(mod, "_apply_shell_verbs", written.append)
    assert mod.apply_shell_verbs_if_changed(host) is True
    assert host._shell_verbs_applied == ("on",) and written


# -- row 26: the setup wizard names the feature switches that did not take ----


def test_setup_feature_switches_report_the_ones_that_failed() -> None:
    from quill.ui.setup_wizard_apply import apply_feature_wishes, failure_sentence

    class Manager:
        def __init__(self) -> None:
            self.set: list[tuple[str, bool]] = []

        def set_feature_enabled(self, feature_id: str, enabled: bool) -> None:
            if feature_id == "core.braille":
                raise RuntimeError("locked")
            self.set.append((feature_id, enabled))

    manager = Manager()
    wishes = [("future.ai", True), ("core.braille", True), ("not.a.feature", True)]
    failed = apply_feature_wishes(manager, wishes, {"future.ai", "core.braille"})
    assert failed == ["core.braille"]
    assert manager.set == [("future.ai", True)]
    sentence = failure_sentence(failed, {"core.braille": SimpleNamespace(name="Braille")})
    assert sentence.startswith("Setup could not change these features: Braille.")


def test_setup_finish_keeps_its_choices_and_returns_the_failures() -> None:
    from quill.ui.setup_wizard_pages import SetupWizardDialog

    class Manager:
        def switch_profile(self, _profile: str) -> None:
            pass

        def set_feature_enabled(self, feature_id: str, _enabled: bool) -> None:
            if feature_id == "core.braille":
                raise RuntimeError("locked")

    wizard = SetupWizardDialog.__new__(SetupWizardDialog)
    wizard._pending_overrides = {"_extras_braille": "on"}
    wizard._feature_manager = Manager()
    wizard._settings = SimpleNamespace()
    assert wizard._apply_pending() == ["core.braille"]
    # Not consumed: a second Finish applies the same choices again.
    assert wizard._pending_overrides == {"_extras_braille": "on"}
    assert wizard._settings.setup_wizard_wants_braille is True
