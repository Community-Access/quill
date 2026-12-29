"""The Libraries window, its Entries list and Inkwell's Libraries rows (IW-LIB).

Real dialogs, never shown: a fake host answers the window's questions, runs
"background" work at once, and records what is said. No network: the web
getter is a fake, and Community Libraries is answered from a dict.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary  # noqa: E402
from quill.core.expansion.libraries.service import LibraryService  # noqa: E402


class FakeHost:
    def __init__(self, data_dir: Path, get: Any = None) -> None:
        self.service = LibraryService(data_dir, get=get)
        self.user = AbbreviationLibrary(version=2, abbreviations=[])
        self.said: list[str] = []
        self.saves = 0
        self.changed = 0
        #: title -> what show_modal returns, after an optional setup(dialog).
        self.answers: dict[str, Any] = {}

    def libraries(self) -> LibraryService:
        return self.service

    def user_library(self) -> AbbreviationLibrary:
        return self.user

    def save_user_library(self) -> bool:
        self.saves += 1
        return True

    def libraries_changed(self) -> None:
        self.changed += 1

    def announce(self, message: str) -> None:
        self.said.append(message)

    def show_modal(self, dialog: Any, title: str) -> int:
        answer = self.answers.get(title, wx.ID_CANCEL)
        if callable(answer):
            return int(answer(dialog))
        return int(answer)

    def background(self, name: str, work: Any, done: Any) -> None:
        done(work())


@pytest.fixture
def host(tmp_path: Path, wx_session_app: Any) -> FakeHost:
    return FakeHost(tmp_path / "data")


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    window = wx.Frame(None)
    yield window
    window.Destroy()


def _library(path: Path, rows: list[dict[str, str]], version: str = "1.0.0") -> Path:
    path.write_text(
        json.dumps({"manifest": {"name": "Desk", "version": version}, "abbreviations": rows}),
        encoding="utf-8",
    )
    return path


def _rows(dlg: Any) -> list[str]:
    return [dlg.list.GetString(i) for i in range(dlg.list.GetCount())]


def test_an_empty_window_says_so_and_offers_only_subscribing(host: FakeHost, frame: Any) -> None:
    from quill.ui.abbreviation_libraries_dialog import LibrariesDialog

    dlg = LibrariesDialog(frame, host)
    try:
        assert _rows(dlg) == ["No libraries yet. Subscribe to one, or add a built-in library."]
        assert not dlg.remove.IsEnabled() and dlg.add_file.IsEnabled()
        assert dlg.selected() is None
    finally:
        dlg.close()


def test_add_a_builtin_library_then_order_pin_and_remove(
    host: FakeHost, frame: Any, tmp_path: Path
) -> None:
    from quill.ui.abbreviation_libraries_dialog import LibrariesDialog

    dlg = LibrariesDialog(frame, host)
    try:

        def pick_folders(chooser: Any) -> int:
            chooser.SetSelection(2)  # Markdown, HTML, Folders
            return wx.ID_OK

        host.answers["Built-in Libraries"] = pick_folders
        dlg.add_builtin_library()
        assert host.said[-1] == "Subscribed to Folders 1.0.0: 8 entries."
        assert _rows(dlg) == ["1. Folders 1.0.0, built in, comes with Inkwell"]
        assert not dlg.check.IsEnabled()  # nothing to check: it ships inside Inkwell
        path = _library(tmp_path / "desk.json", [{"abbreviation": "thx", "expansion": "Thanks"}])
        host.answers["Subscribe to File"] = lambda d: (d.SetPath(str(path)), wx.ID_OK)[1]
        dlg.subscribe_file()
        assert host.said[-1] == "Subscribed to Desk 1.0.0: 1 entry."
        assert _rows(dlg)[1] == "2. Desk 1.0.0, a file, updates automatically"
        assert dlg.list.GetSelection() == 1
        dlg.move(-1)
        assert host.said[-1] == "Desk is now 1 of 2, after your own entries."
        assert _rows(dlg)[0].startswith("1. Desk")
        dlg.toggle_pin()
        assert "pinned at 1.0.0" in host.said[-1]
        assert dlg.pin.GetLabel() == "Update &Automatically"
        assert "pinned" in _rows(dlg)[0]
        assert [r.label for r in dlg.context_rows()][0] == "Check &Now"
        dlg.remove_selected()
        assert (
            host.said[-1] == "Removed Desk and its 1 entry. Your own abbreviations are unchanged."
        )
        assert _rows(dlg) == ["1. Folders 1.0.0, built in, comes with Inkwell"]
    finally:
        dlg.close()


def test_a_web_address_asks_first_and_fetches_nothing_on_no(
    host: FakeHost, frame: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui import cancel_prompts
    from quill.ui.abbreviation_libraries_dialog import LibrariesDialog

    calls: list[str] = []
    data = json.dumps({
        "manifest": {"name": "Web", "version": "1"},
        "abbreviations": [{"abbreviation": "w", "expansion": "x"}],
    }).encode()
    host.service._get = lambda url: calls.append(url) or data
    asked: list[str] = []
    monkeypatch.setattr(cancel_prompts, "ask_text", lambda *_a, **_k: "https://e.org/w.json")
    answer = {"value": False}
    monkeypatch.setattr(
        cancel_prompts,
        "ask_yes_no_cancel",
        lambda _p, _t, question, **_k: asked.append(question) or answer["value"],
    )
    dlg = LibrariesDialog(frame, host)
    try:
        dlg.subscribe_web()
        assert "once a day" in asked[-1] and calls == []
        assert host.said[-1] == "Not subscribed. Nothing was fetched."
        answer["value"] = True
        dlg.subscribe_web()
        assert calls == ["https://e.org/w.json"]
        assert host.said[-1] == "Subscribed to Web 1: 1 entry."
        assert "a web address" in _rows(dlg)[0]
    finally:
        dlg.close()


def test_a_library_with_keys_asks_and_allowing_turns_them_on(
    host: FakeHost, frame: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui import cancel_prompts
    from quill.ui.abbreviation_libraries_dialog import LibrariesDialog

    path = _library(tmp_path / "k.json", [{"abbreviation": "frm", "expansion": "a${key:Tab}b"}])
    asked: list[str] = []
    monkeypatch.setattr(
        cancel_prompts, "ask_yes_no_cancel", lambda _p, _t, q, **_k: asked.append(q) or True
    )
    host.answers["Subscribe to File"] = lambda d: (d.SetPath(str(path)), wx.ID_OK)[1]
    dlg = LibrariesDialog(frame, host)
    try:
        dlg.subscribe_file()
        assert asked and "1 entry presses keys or waits in Desk" in asked[0]
        assert host.said[-1] == "Entries in Desk that press keys or wait may be used now."
        assert "keys allowed" in _rows(dlg)[0]
        assert dlg.keys.GetLabel() == "Turn Off &Keys"
        dlg.toggle_keys()
        assert host.said[-1] == "Entries in Desk that press keys or wait are off."
    finally:
        dlg.close()


def test_check_now_says_the_update_and_lists_what_changed(
    host: FakeHost, frame: Any, tmp_path: Path
) -> None:
    from quill.ui.abbreviation_libraries_dialog import LibrariesDialog

    path = _library(tmp_path / "d.json", [{"abbreviation": "a", "expansion": "1"}])
    host.service.subscribe("file", str(path), host.user)
    dlg = LibrariesDialog(frame, host)
    try:
        _library(
            path,
            [{"abbreviation": "a", "expansion": "2"}, {"abbreviation": "b", "expansion": "3"}],
            "1.1",
        )
        dlg.check_selected()
        assert host.said[-1] == "Desk updated to 1.1: 1 new, 1 changed."
        details = dlg.details.GetValue()
        assert "What changed in the last update:\nNew: b\nChanged: a" in details
        host.user.abbreviations.append(Abbreviation(id="m", abbreviation="a", expansion="mine"))
        dlg.sync()
        assert (
            "a from Desk is not used, because your own abbreviations already has a."
            in dlg.details.GetValue()
        )
    finally:
        dlg.close()


def test_entries_are_read_only_and_copy_to_mine_wins(
    host: FakeHost, frame: Any, tmp_path: Path
) -> None:
    from quill.ui.abbreviation_library_entries_dialog import LibraryEntriesDialog

    path = _library(tmp_path / "d.json", [{"abbreviation": "sig", "expansion": "Desk team"}])
    sub = host.service.subscribe("file", str(path), host.user).subscription
    dlg = LibraryEntriesDialog(frame, host, sub)
    try:
        assert [dlg.list.GetString(i) for i in range(dlg.list.GetCount())] == ["sig: Desk team"]
        assert not dlg.edit.IsEnabled()  # a file, not a shared folder
        dlg.copy_selected()
        assert host.saves == 1
        assert [(a.abbreviation, a.category) for a in host.user.abbreviations] == [("sig", "Desk")]
        assert host.said[-1].startswith("Copied sig to your abbreviations, in the Desk group.")
        joined = host.service.layered(host.user)
        assert [a.expansion for a in joined.abbreviations] == ["Desk team"]
        assert not joined.abbreviations[0].id.startswith("library:")  # it is yours
    finally:
        dlg.close()


def test_edit_shared_entry_saves_or_warns_never_overwrites(
    host: FakeHost, frame: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.expansion.libraries.publish import export_group
    from quill.ui import cancel_prompts
    from quill.ui.abbreviation_library_entries_dialog import LibraryEntriesDialog

    team = AbbreviationLibrary(
        version=2,
        abbreviations=[Abbreviation(id="1", abbreviation="hi", expansion="Hello", category="T")],
    )
    folder = export_group(team, "T", tmp_path, name="Team", version="1.0.0")
    sub = host.service.subscribe("folder", str(folder), host.user).subscription
    monkeypatch.setattr(cancel_prompts, "ask_text", lambda *_a, **_k: "Hello there")
    dlg = LibraryEntriesDialog(frame, host, sub)
    try:
        assert dlg.edit.IsEnabled()
        # Somebody else saves first: this window's copy is now out of date.
        team.abbreviations[0].expansion = "Hi from Ben"
        export_group(team, "T", tmp_path, name="Team", version="1.0.1")
        dlg.edit_selected()
        assert host.said[-1].startswith("Someone changed hi in Team since you opened it.")
        assert "Hi from Ben" in (folder / "abbreviations.json").read_text(encoding="utf-8")
        host.service.check(sub.id, host.user)
        dlg.refresh()
        dlg.edit_selected()
        assert host.said[-1] == "Saved hi in Team, now version 1.0.2. Everybody subscribed is told."
        assert sub.version == "1.0.2"
    finally:
        dlg.close()


def test_community_libraries_ask_then_subscribe_signed(
    host: FakeHost, frame: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.expansion.libraries import web
    from quill.ui import cancel_prompts
    from quill.ui.abbreviation_libraries_dialog import LibrariesDialog

    index = json.dumps({
        "libraries": [{"name": "Help", "address": "https://e.org/h.json"}]
    }).encode()
    lib = json.dumps({
        "manifest": {"name": "Help", "version": "1"},
        "abbreviations": [{"abbreviation": "h", "expansion": "help"}],
    }).encode()
    pages = {
        "https://community-access.github.io/quill/libraries/index.json": index,
        "https://e.org/h.json": lib,
    }
    fetched: list[str] = []

    def get(url: str) -> bytes:
        fetched.append(url)
        return pages.get(url, b"sig")

    host.service._get = get
    from quill.core.expansion.libraries import community, service

    # The signature itself is tested in test_libraries.py; here it always verifies.
    for module in (community, service):
        monkeypatch.setattr(module, "fetch_signed", lambda url, g=web.fetch_bytes: g(url))
    answers = iter([False, True])
    monkeypatch.setattr(cancel_prompts, "ask_yes_no_cancel", lambda *_a, **_k: next(answers))
    host.answers["Community Libraries"] = wx.ID_OK
    dlg = LibrariesDialog(frame, host)
    try:
        dlg.open_community()
        assert fetched == []  # declined: nothing fetched
        dlg.open_community()
        assert host.said[-1] == "Subscribed to Help 1: 1 entry."
        assert host.service.subscriptions[0].signed is True
    finally:
        dlg.close()


# -- Quill Inkwell's rows, and the joined library ---------------------------------


@pytest.fixture
def inkwell(quill_data_dir: Path, wx_session_app: Any) -> Any:
    from quill.apps.inkwell import QuillInkwellFrame

    window = QuillInkwellFrame(safe_mode=True)
    said: list[str] = []
    window._announce = lambda message, **_kw: said.append(str(message))
    window.said = said
    yield window
    window._preference_saver.flush()
    window._task_manager.shutdown(wait=True)
    for name in ("_ipc_timer", "_library_timer"):
        timer = getattr(window, name, None)
        if timer is not None:
            timer.Stop()
    window._remove_tray_icon()
    window.frame.Destroy()


def test_inkwell_offers_libraries_and_expands_a_subscribed_entry(
    inkwell: Any, tmp_path: Path
) -> None:
    bar = inkwell.frame.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu("Abbreviations"))
    labels = [i.GetItemLabel() for i in menu.GetMenuItems() if not i.IsSeparator()]
    assert "&Libraries...\tCtrl+L" in labels
    assert "Export Group as Li&brary...\tCtrl+Shift+L" in labels
    path = _library(tmp_path / "d.json", [{"abbreviation": "zq", "expansion": "from Desk"}])
    inkwell.libraries().subscribe("file", str(path), inkwell._library)
    inkwell.libraries_changed()
    merged = inkwell._merged_library(inkwell._library)
    assert any(a.abbreviation == "zq" for a in merged.abbreviations)
    assert not any(a.abbreviation == "zq" for a in inkwell._library.abbreviations)


def test_a_changed_file_is_said_by_the_once_a_minute_look(inkwell: Any, tmp_path: Path) -> None:
    import os

    path = _library(tmp_path / "d.json", [{"abbreviation": "zq", "expansion": "1"}])
    service = inkwell.libraries()
    sub = service.subscribe("file", str(path), inkwell._library).subscription
    _library(path, [{"abbreviation": "zq", "expansion": "2"}], "2.0")
    os.utime(path, ns=(1, 10**18))
    assert service.due_for_check() == [sub]
    inkwell._apply_library_reads([(sub.id, service.read_existing(sub))])
    assert inkwell.said[-1] == "Desk updated to 2.0: 1 changed."


def test_export_group_as_library_writes_the_folder(
    inkwell: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui import cancel_prompts

    inkwell._library.abbreviations.append(
        Abbreviation(id="x", abbreviation="hd", expansion="Help desk", category="Desk")
    )
    answers = iter(["Desk replies", "1.0.0"])
    monkeypatch.setattr(cancel_prompts, "ask_text", lambda *_a, **_k: next(answers))

    def modal(dialog: Any, title: str) -> int:
        if isinstance(dialog, wx.DirDialog):
            dialog.SetPath(str(tmp_path))
        elif isinstance(dialog, wx.SingleChoiceDialog):
            dialog.SetSelection(0)
        return wx.ID_OK

    inkwell._show_modal_dialog = modal
    inkwell.export_group_as_library()
    assert inkwell.said[-1].startswith("Exported Desk as Desk replies 1.0.0")
    assert (tmp_path / "Desk replies" / "inkwell-library.txt").is_file()
