"""Quill Inkwell's clipboard history: the menu, the keys, the listener, pasting, Clipman.

Real frames and dialogs, never shown; Safe Mode, so no keyboard hook. The
service is a real one over a process-local clipboard and a fake protector;
the listener, Windows' hotkey table and Clipman are fakes, so nothing here
touches the real clipboard or registers a system-wide key.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.apps import inkwell_clipboard_keys as clip_keys  # noqa: E402
from quill.core.clipboard_history import commands, presentation  # noqa: E402
from quill.core.clipboard_history.keys import ANOTHER_PROGRAM, ClashKind, KeyClash  # noqa: E402
from quill.core.clipboard_history.privacy import (  # noqa: E402
    CaptureContext,
    ClipboardCapture,
    SkipReason,
)
from quill.core.clipboard_history.service import ClipboardHistoryService  # noqa: E402
from quill.core.copy_tray import CopyTray  # noqa: E402
from tests.unit.core.clipboard_history.cliphist_fakes import (  # noqa: E402
    FakeClipboard,
    FakeProtector,
)

pytestmark = pytest.mark.usefixtures("closed_machine_doors")

PLAIN = CaptureContext(owner_process="notepad.exe")


class FakeWatcher:
    def __init__(self) -> None:
        self.started = 0
        self.stopped = 0

    def start(self) -> bool:
        self.started += 1
        return True

    def stop(self) -> None:
        self.stopped += 1


class FakeStatus:
    def __init__(self, installed: bool = False, running: bool = False) -> None:
        self.installed = installed
        self.running = running
        self.executable = "C:/Clipman/clipman.exe" if installed else None


@pytest.fixture
def hotkeys(monkeypatch):
    """Windows' hotkey table, in the test: id -> chord; *refuse* holds chords it denies."""
    table: dict[int, str] = {}
    refuse: set[str] = set()

    def register(_frame: Any, hotkey_id: int, chord: str) -> bool:
        if chord in refuse:
            return False
        table[hotkey_id] = chord
        return True

    monkeypatch.setattr(clip_keys, "_register", register)
    monkeypatch.setattr(clip_keys, "_release", lambda _f, hotkey_id: table.pop(hotkey_id, None))
    table_refuse = (table, refuse)
    return table_refuse


@pytest.fixture
def inkwell(quill_data_dir: Path, wx_session_app, hotkeys, monkeypatch):
    from quill.apps.inkwell import QuillInkwellFrame

    frame = QuillInkwellFrame(safe_mode=True)
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    frame.said = said
    clip = FakeClipboard()
    service = ClipboardHistoryService(
        quill_data_dir / "cliptest",
        protector=FakeProtector(),
        clipboard=clip,
        tray=CopyTray(quill_data_dir / "cliptest"),
    )
    frame._clip_service = service
    frame.clip = clip
    frame.watcher = FakeWatcher()
    monkeypatch.setattr(frame, "_build_clipboard_watcher", lambda _s: frame.watcher)
    monkeypatch.setattr(frame, "_clipman_status", lambda: FakeStatus())
    monkeypatch.setattr(frame, "_copied_clipman_entries", lambda: [])
    monkeypatch.setattr(frame, "_clipboard_has_text", lambda: bool(clip.text))
    monkeypatch.setattr(frame, "_clipboard_text", lambda: clip.text)

    def inline(name, work, *, on_success=None, on_failure=None, **_kw):
        # The real manager calls the work with these, so a work that takes no
        # arguments must be wrapped (a bare lambda failed every Clipman call).
        try:
            result = work(cancellation_token=None, operation_id=name, progress_callback=None)
        except BaseException as error:  # noqa: BLE001
            if on_failure:
                on_failure(name, error)
            return None
        if on_success:
            on_success(name, result)
        return None

    monkeypatch.setattr(frame._task_manager, "submit", inline)
    yield frame
    frame._stop_clipboard_history()
    frame._preference_saver.flush()
    frame._task_manager.shutdown(wait=True)
    timer = getattr(frame, "_ipc_timer", None)
    if timer is not None:
        timer.Stop()
    frame._remove_tray_icon()
    frame.frame.Destroy()


def _copy(frame: Any, text: str) -> None:
    sequence = frame.clip.copy(text)
    frame._clip_service.on_clipboard_change(ClipboardCapture(text=text, sequence=sequence), PLAIN)


def _turn_on(frame: Any) -> None:
    frame._clip_service.set_enabled(True)
    frame._sync_clipboard_history()


# -- the pure decisions ------------------------------------------------------ #


def test_list_keys_are_space_full_stop_and_slash() -> None:
    assert presentation.list_key_action(" ") == "mark"
    assert presentation.list_key_action(".") == "unmark"
    assert presentation.list_key_action("/") == "clear_marks"
    assert presentation.list_key_action("a") == ""


def test_the_listener_runs_only_while_history_or_append_mode_is_on() -> None:
    assert presentation.watcher_wanted(False, False) is False
    assert presentation.watcher_wanted(True, False) is True
    assert presentation.watcher_wanted(False, True) is True


def test_ctrl_v_is_wanted_only_during_a_run_or_append_with_clearing() -> None:
    want = presentation.ctrl_v_wanted
    assert not want(sequence_active=False, append_on=False, clear_after_paste=True)
    assert want(sequence_active=True, append_on=False, clear_after_paste=False)
    assert not want(sequence_active=False, append_on=True, clear_after_paste=False)
    assert want(sequence_active=False, append_on=True, clear_after_paste=True)


def test_quills_own_alt_shift_9_and_0_count_as_taken() -> None:
    assert presentation.taken_by_family("Alt+Shift+9")
    assert presentation.taken_by_family("Alt+Shift+0")
    assert not presentation.taken_by_family("Alt+Shift+1")


def test_several_refused_keys_are_said_once_and_generically() -> None:
    clashes = [
        KeyClash("a", "Alt+Shift+9", ClashKind.ANOTHER_PROGRAM, "x"),
        KeyClash("b", "Alt+Shift+0", ClashKind.ANOTHER_PROGRAM, "y"),
    ]
    said = presentation.clash_summary(clashes)
    assert said.startswith("2 keys were not set")
    assert ANOTHER_PROGRAM in said and "Alt+Shift+9" in said and "Alt+Shift+0" in said
    assert "QUILL" not in said


def test_a_command_that_cannot_act_says_why() -> None:
    reason = presentation.reason_unavailable
    assert reason("history", history_on=False) == presentation.HISTORY_OFF
    assert reason("marks", history_on=True, has_marks=False) == presentation.NO_MARKS
    assert reason("clipman_send", history_on=True, clipman_installed=False) == (
        presentation.CLIPMAN_MISSING
    )
    assert reason("clipman_show", history_on=True, clipman_running=False) == (
        presentation.CLIPMAN_STOPPED
    )
    assert reason("always", history_on=False) == ""


def test_row_columns_say_the_marked_position_and_pin() -> None:
    from quill.core.clipboard_history.model import EntryKind, HistoryEntry

    entry = HistoryEntry("id1", EntryKind.TEXT, "hello there", 0, 0, source_program="notepad.exe")
    order, words, source, pinned = presentation.row_columns(entry, 2)
    assert order == "Marked 2" and "hello" in words and source == "Notepad" and pinned == ""


# -- off until turned on ----------------------------------------------------- #


def test_the_clipboard_menu_sits_between_abbreviations_and_tools(inkwell) -> None:
    bar = inkwell.frame.GetMenuBar()
    titles = [bar.GetMenuLabelText(i) for i in range(bar.GetMenuCount())]
    assert titles.index("Abbreviations") + 1 == titles.index("Clipboard")
    assert titles.index("Clipboard") + 1 == titles.index("Tools")
    append = bar.FindItemById(int(inkwell._clip_append_id))
    assert append.IsCheckable() and append.GetItemLabel() == "&Append Mode\tCtrl+Shift+J"


def test_off_nothing_listens_and_no_key_is_taken(inkwell, hotkeys) -> None:
    inkwell._sync_clipboard_history()
    assert inkwell.watcher.started == 0
    assert hotkeys[0] == {}


def test_turning_on_listens_and_takes_eight_keys_and_refuses_none(inkwell, hotkeys) -> None:
    _turn_on(inkwell)
    assert inkwell.watcher.started == 1
    taken = set(hotkeys[0].values())
    assert "Alt+Shift+1" in taken and "Alt+Shift+8" in taken
    assert "Alt+Shift+9" not in taken and "Alt+Shift+0" not in taken
    assert inkwell.clipboard_key_clashes() == []  # so turning it on reports no problem


def test_the_user_guide_opens_from_help(inkwell, monkeypatch) -> None:
    import webbrowser

    import wx

    opened: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda url: bool(opened.append(url)) or True)
    bar = inkwell.frame.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu("Help"))
    (row,) = [i for i in menu.GetMenuItems() if i.GetItemLabel() == "User &Guide\tShift+F1"]
    event = wx.CommandEvent(wx.EVT_MENU.typeId, row.GetId())
    inkwell.frame.ProcessEvent(event)
    assert len(opened) == 1 and opened[0].endswith("/standalone/inkwell/docs/userguide.html")


def test_a_key_windows_refuses_is_another_programs(inkwell, hotkeys) -> None:
    hotkeys[1].add("Alt+Shift+3")
    _turn_on(inkwell)
    assert "Alt+Shift+3" not in hotkeys[0].values()
    assert "Alt+Shift+3" in {clash.chord for clash in inkwell.clipboard_key_clashes()}


def test_shutdown_stops_the_listener_and_gives_back_every_key(inkwell, hotkeys) -> None:
    _turn_on(inkwell)
    inkwell._stop_clipboard_history()
    assert inkwell.watcher.stopped == 1
    assert hotkeys[0] == {}
    inkwell._stop_clipboard_history()  # twice is harmless
    assert inkwell.watcher.stopped == 1


def test_turning_off_asks_first_and_then_deletes(inkwell, hotkeys, monkeypatch) -> None:
    _turn_on(inkwell)
    _copy(inkwell, "secret plan")
    monkeypatch.setattr(inkwell, "_confirm_history_off", lambda: False)
    assert inkwell.set_clipboard_history(False) is False
    assert len(inkwell._clip_service.store) == 1
    monkeypatch.setattr(inkwell, "_confirm_history_off", lambda: True)
    assert inkwell.set_clipboard_history(False) is True
    assert len(inkwell._clip_service.store) == 0
    assert inkwell.said[-1].startswith("Clipboard history off.")
    assert inkwell.watcher.stopped == 1 and hotkeys[0] == {}


def test_turning_on_with_clipman_running_asks_the_question(inkwell, monkeypatch) -> None:
    monkeypatch.setattr(inkwell, "_clipman_status", lambda: FakeStatus(True, True))
    asked: list[bool] = []
    monkeypatch.setattr(inkwell, "_ask_clipman_question", lambda: asked.append(True) or False)
    inkwell.set_clipboard_history(True)
    assert asked == [True]
    assert inkwell._clip_service.config.enabled is False  # kept using Clipman


def test_safe_mode_builds_nothing_and_says_why(quill_data_dir, wx_session_app) -> None:
    from quill.apps.inkwell import QuillInkwellFrame

    frame = QuillInkwellFrame(safe_mode=True)
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    try:
        assert frame._clip_service is None and frame._clip_watcher is None
        frame.speak_clipboard()
        assert said and said[-1] == presentation.SAFE_MODE_OFF
        frame._stop_clipboard_history()
    finally:
        frame._task_manager.shutdown(wait=True)
        timer = getattr(frame, "_ipc_timer", None)
        if timer is not None:
            timer.Stop()
        frame._remove_tray_icon()
        frame.frame.Destroy()


# -- dimmed by state --------------------------------------------------------- #


def test_rows_dim_while_open_by_state(inkwell) -> None:
    states = inkwell._sync_command_states()
    assert states["_clip_history_id"] is False  # history off
    assert states["_clip_stop_id"] is False  # no run
    assert states["_clipman_send_id"] is False  # Clipman not installed
    assert states["_clip_speak_id"] is True
    _turn_on(inkwell)
    assert inkwell._sync_command_states()["_clip_history_id"] is True


def test_a_dimmed_key_pressed_anyway_says_why(inkwell) -> None:
    inkwell.open_clipboard_history()
    assert inkwell.said[-1] == presentation.HISTORY_OFF
    inkwell.send_clipboard_to_clipman()
    assert inkwell.said[-1] == presentation.CLIPMAN_MISSING
    _turn_on(inkwell)
    inkwell.stop_paste_in_order()
    assert inkwell.said[-1]


# -- commands, pasting and Ctrl+V ------------------------------------------- #


def test_speak_and_clear_go_through_the_announcement_service(inkwell) -> None:
    inkwell.clip.copy("hello world")
    inkwell.speak_clipboard()
    assert "hello world" in inkwell.said[-1]
    inkwell.clear_clipboard()
    assert inkwell.clip.text == ""


def test_append_mode_starts_the_listener_and_checks_the_row(inkwell) -> None:
    inkwell.toggle_append_mode()
    assert inkwell._clip_service.append_mode_on
    assert inkwell.watcher.started == 1
    bar = inkwell.frame.GetMenuBar()
    assert bar.IsChecked(int(inkwell._clip_append_id))
    inkwell.toggle_append_mode()
    assert inkwell.watcher.stopped == 1
    assert not bar.IsChecked(int(inkwell._clip_append_id))


class FakeRuntime:
    def __init__(self, clip: FakeClipboard, status: Any) -> None:
        self.clip = clip
        self.status = status
        self.calls: list[tuple[str, Any]] = []

    def insert_text(self, text, *, expected_window, expected_target, use_clipboard, **_kw):
        from types import SimpleNamespace

        self.calls.append((text, expected_target))
        self.clip.write_text(text)  # the borrow
        return SimpleNamespace(status=self.status, message="", reason="")


def test_paste_recent_pastes_through_the_transaction_into_the_target(inkwell, monkeypatch) -> None:
    from quill.core.external_text import OperationStatus, TargetSnapshot

    _turn_on(inkwell)
    _copy(inkwell, "first")
    _copy(inkwell, "second")
    target = TargetSnapshot(target_id="t", window_handle=42)
    runtime = FakeRuntime(inkwell.clip, OperationStatus.APPLIED)
    monkeypatch.setattr(inkwell, "_destination_now", lambda: target)
    monkeypatch.setattr(inkwell, "_text_runtime", lambda: runtime)
    inkwell.paste_recent(2)
    assert runtime.calls == [("first", target)]
    assert inkwell.said[-1]
    # Inkwell's own borrow is not recorded as a copy.
    assert [e.text for e in inkwell._clip_service.store.entries()] == ["second", "first"]


def test_a_menu_paste_with_inkwell_in_front_copies_instead(inkwell, monkeypatch) -> None:
    _turn_on(inkwell)
    _copy(inkwell, "only")
    monkeypatch.setattr(inkwell, "_destination_now", lambda: None)
    inkwell.paste_recent(1)
    assert inkwell.clip.text == "only" and "Copied" in inkwell.said[-1]


def test_paste_in_order_holds_ctrl_v_only_during_the_run(inkwell, hotkeys, monkeypatch) -> None:
    from quill.core.external_text import OperationStatus, TargetSnapshot

    _turn_on(inkwell)
    _copy(inkwell, "one")
    _copy(inkwell, "two")
    service = inkwell._clip_service
    for entry in reversed(service.store.entries()):
        service.mark(entry.entry_id)
    target = TargetSnapshot(target_id="t", window_handle=7)
    runtime = FakeRuntime(inkwell.clip, OperationStatus.APPLIED)
    monkeypatch.setattr(inkwell, "_destination_now", lambda: target)
    monkeypatch.setattr(inkwell, "_text_runtime", lambda: runtime)
    assert clip_keys.CTRL_V_HOTKEY_ID not in hotkeys[0]
    inkwell.start_paste_in_order()
    assert hotkeys[0].get(clip_keys.CTRL_V_HOTKEY_ID) == "Ctrl+V"
    inkwell._on_ctrl_v()
    assert hotkeys[0].get(clip_keys.CTRL_V_HOTKEY_ID) == "Ctrl+V"  # held again after the paste
    inkwell._on_ctrl_v()
    assert [text for text, _t in runtime.calls] == ["one", "two"]
    assert clip_keys.CTRL_V_HOTKEY_ID not in hotkeys[0]  # released at the end


def test_stop_paste_in_order_releases_ctrl_v(inkwell, hotkeys) -> None:
    _turn_on(inkwell)
    _copy(inkwell, "one")
    service = inkwell._clip_service
    service.mark(service.store.entries()[0].entry_id)
    inkwell.start_paste_in_order()
    inkwell.stop_paste_in_order()
    assert clip_keys.CTRL_V_HOTKEY_ID not in hotkeys[0]


def test_a_refused_paste_says_why_and_nothing_else(inkwell, monkeypatch) -> None:
    from quill.core.external_text import OperationStatus, TargetSnapshot

    _turn_on(inkwell)
    _copy(inkwell, "text")
    monkeypatch.setattr(
        inkwell, "_destination_now", lambda: TargetSnapshot(target_id="t", window_handle=1)
    )
    monkeypatch.setattr(
        inkwell, "_text_runtime", lambda: FakeRuntime(inkwell.clip, OperationStatus.STALE)
    )
    inkwell.paste_recent(1)
    assert "pasted" in inkwell.said[-1].lower() or "not" in inkwell.said[-1].lower()


def test_the_keys_dispatch_to_their_commands(inkwell, monkeypatch) -> None:
    seen: list[tuple[str, int]] = []
    monkeypatch.setattr(inkwell, "paste_recent", lambda n: seen.append(("recent", n)))
    monkeypatch.setattr(inkwell, "store_slot", lambda n, text=None: seen.append(("store", n)))
    monkeypatch.setattr(inkwell, "speak_clipboard", lambda: seen.append(("speak", 0)))
    inkwell.run_clipboard_command("clipboard.paste_recent_3")
    inkwell.run_clipboard_command("clipboard.slot_store_12")
    inkwell.run_clipboard_command("clipboard.speak")
    assert seen == [("recent", 3), ("store", 12), ("speak", 0)]


def test_a_listener_skip_reaches_the_ui_thread_through_call_after(
    inkwell, monkeypatch, wx_call_after
) -> None:
    from types import SimpleNamespace

    wx_call_after()
    inkwell._outcome_from_listener(SimpleNamespace(reason=SkipReason.TOO_LARGE))
    assert inkwell.said and inkwell.said[-1] == presentation.skip_note(SkipReason.TOO_LARGE)


# -- choosing keys ----------------------------------------------------------- #


def test_with_key_sets_each_kind_of_command() -> None:
    from quill.core.clipboard_history.config import ClipboardHistoryConfig

    config = ClipboardHistoryConfig()
    changed = clip_keys._with_key(config, "clipboard.paste_recent_2", "Alt+Shift+Q")
    assert changed.recent_keys[1] == "Alt+Shift+Q"
    changed = clip_keys._with_key(config, "clipboard.slot_paste_4", "Ctrl+Alt+F4")
    assert changed.slot_paste_keys[3] == "Ctrl+Alt+F4"
    assert commands.key_bindings(changed, live_only=False)["clipboard.slot_paste_4"] == (
        "Ctrl+Alt+F4"
    )


def test_clearing_a_key_releases_it(inkwell, hotkeys) -> None:
    _turn_on(inkwell)
    assert "Alt+Shift+1" in hotkeys[0].values()
    inkwell.clear_clipboard_key("clipboard.paste_recent_1")
    assert "Alt+Shift+1" not in hotkeys[0].values()
    assert inkwell.said[-1].endswith("has no key now.")


def test_the_keys_page_rows_say_none_and_why_a_key_was_not_set(inkwell) -> None:
    from quill.apps.inkwell_clipboard_prefs import key_rows

    _turn_on(inkwell)
    rows = dict(key_rows(inkwell._clip_service.config, inkwell.clipboard_key_clashes()))
    assert rows["clipboard.paste_recent_1"].endswith("Alt+Shift+1")
    assert rows["clipboard.paste_recent_9"].endswith(": None")
    config = inkwell._clip_service.config
    clash = KeyClash("clipboard.paste_recent_9", "Alt+Shift+9", ClashKind.ANOTHER_PROGRAM, "x")
    chosen = config.with_changes(recent_keys=(*config.recent_keys[:8], "Alt+Shift+9", ""))
    assert "not set" in dict(key_rows(chosen, [clash]))["clipboard.paste_recent_9"]
    assert rows["clipboard.slot_paste_1"].endswith(": None")


# -- the window -------------------------------------------------------------- #


@pytest.fixture
def history(inkwell):
    from quill.apps.inkwell_clipboard_window import ClipboardHistoryWindow

    _turn_on(inkwell)
    for text in ("alpha", "beta", "gamma"):
        _copy(inkwell, text)
    window = ClipboardHistoryWindow(inkwell.frame, inkwell, inkwell._clip_service)
    yield window
    window.Destroy()


def test_the_window_lists_newest_first_with_its_columns(history) -> None:
    assert history._list.GetItemCount() == 3
    assert "gamma" in history._list.GetItemText(0, 1)
    assert history._list.GetColumnCount() == len(presentation.ROW_COLUMNS)


def test_space_marks_full_stop_unmarks_and_slash_clears(history, inkwell) -> None:
    history.run("mark")
    assert history._list.GetItemText(0, 0) == "Marked 1"
    history.run("unmark")
    assert history._list.GetItemText(0, 0) == ""
    history.run("mark")
    history.run("clear_marks")
    assert len(inkwell._clip_service.marks) == 0


def test_search_narrows_the_list(history) -> None:
    history._search.SetValue("beta")
    history.refresh()
    assert history._list.GetItemCount() == 1


def test_pin_delete_and_copy_back(history, inkwell) -> None:
    history.run("pin")
    assert history._list.GetItemText(0, 3) == "Pinned"
    history.run("copy")
    assert inkwell.clip.text == "gamma"
    history._list.Select(1)
    history.run("delete")
    assert history._list.GetItemCount() == 2


def test_combine_copies_the_marked_entries_joined(history, inkwell, monkeypatch) -> None:
    from quill.core.clip_library import COMBINE_SEPARATORS

    service = inkwell._clip_service
    for entry in reversed(service.store.entries()):
        service.mark(entry.entry_id)
    labels = list(COMBINE_SEPARATORS)

    def choose(dialog, _title):
        dialog.SetSelection(labels.index("Comma and space"))
        return wx.ID_OK

    monkeypatch.setattr(inkwell, "_show_modal_dialog", choose)
    history.run("combine")
    assert inkwell.clip.text == "alpha, beta, gamma"


def test_clear_all_keeps_pinned_and_asks_first(history, inkwell, monkeypatch) -> None:
    history.run("pin")
    monkeypatch.setattr(inkwell, "_show_modal_dialog", lambda _d, _t: wx.ID_NO)
    history.run("clear")
    assert len(inkwell._clip_service.store) == 3
    monkeypatch.setattr(inkwell, "_show_modal_dialog", lambda _d, _t: wx.ID_YES)
    history.run("clear")
    assert [e.text for e in inkwell._clip_service.store.entries()] == ["gamma"]


def test_the_context_menu_has_every_command_with_its_key(history) -> None:
    rows = history.context_rows()
    keys = {row.label.replace("&", ""): row.key for row in rows}
    assert keys["Mark"] == "Space" and keys["Unmark"] == "Period"
    assert keys["Clear Marks"] == "Slash" and keys["Paste"] == "Enter"


def test_every_window_control_has_help(history) -> None:
    for control in (history._search, history._list, *history._buttons.values()):
        assert control.GetHelpText()


# -- Open Link and Open Folder (IW-CLIP-9) ----------------------------------- #


def _select_text(window: Any, text: str) -> None:
    ids = [entry.text for entry in window._visible]
    window._list.Select(ids.index(text))
    window._sync_buttons()


def test_open_link_and_open_folder_are_enabled_exactly_when_they_can_act(history, inkwell) -> None:
    _copy(inkwell, "https://example.com/page")
    _copy(inkwell, "C:\\Users\\Me\\Documents")
    history.refresh()
    _select_text(history, "https://example.com/page")
    rows = {row.label.replace("&", ""): row for row in history.context_rows()}
    assert history._buttons["open_link"].IsEnabled() and rows["Open Link"].enabled
    assert not history._buttons["open_folder"].IsEnabled() and not rows["Open Folder"].enabled
    assert rows["Open Link"].key == "Ctrl+K" and rows["Open Folder"].key == "Ctrl+E"
    _select_text(history, "C:\\Users\\Me\\Documents")
    assert history._buttons["open_folder"].IsEnabled()
    assert not history._buttons["open_link"].IsEnabled()
    _select_text(history, "alpha")
    assert not history._buttons["open_link"].IsEnabled()
    assert not history._buttons["open_folder"].IsEnabled()


def test_open_link_opens_the_address_in_the_browser(history, inkwell, monkeypatch) -> None:
    from quill.apps import inkwell_clipboard

    opened: list[str] = []
    monkeypatch.setattr(inkwell_clipboard, "_open_in_browser", opened.append)
    _copy(inkwell, "https://example.com/page")
    history.refresh()
    _select_text(history, "https://example.com/page")
    history.run("open_link")
    assert opened == ["https://example.com/page"]
    assert inkwell.said[-1] == "Opening the link in your browser."
    _select_text(history, "alpha")
    history.run("open_link")  # the key pressed while the row is dimmed says why
    assert opened == ["https://example.com/page"]
    assert inkwell.said[-1] == presentation.NOT_A_LINK


def test_open_folder_shows_the_path_in_file_explorer(history, inkwell, monkeypatch) -> None:
    from quill.apps import inkwell_clipboard

    shown: list[str] = []
    monkeypatch.setattr(
        inkwell_clipboard, "_show_in_explorer", lambda path: shown.append(path) or "Shown."
    )
    _copy(inkwell, "C:\\Users\\Me\\Documents")
    history.refresh()
    _select_text(history, "C:\\Users\\Me\\Documents")
    history.run("open_folder")
    assert shown == ["C:\\Users\\Me\\Documents"] and inkwell.said[-1] == "Shown."
    _select_text(history, "alpha")
    history.run("open_folder")
    assert inkwell.said[-1] == presentation.NOT_A_PATH


def test_show_in_explorer_opens_a_folder_and_selects_a_file(tmp_path, monkeypatch) -> None:
    from quill.apps import inkwell_clipboard
    from quill.core import file_manager
    from quill.stability import safe_subprocess

    runs: list[list[str]] = []
    monkeypatch.setattr(
        safe_subprocess, "run_subprocess_safely", lambda argv, **_kw: runs.append(list(argv))
    )
    monkeypatch.setattr(file_manager, "reveal_in_file_manager", lambda path: runs.append([path]))
    picture = tmp_path / "note.txt"
    picture.write_text("x", encoding="utf-8")
    assert inkwell_clipboard._show_in_explorer(str(tmp_path)).startswith("Opening the folder")
    assert runs[-1] == ["explorer", str(tmp_path)]
    assert inkwell_clipboard._show_in_explorer(str(picture)) == "Showing note.txt in File Explorer."
    assert inkwell_clipboard._show_in_explorer(str(tmp_path / "gone")) == (
        "That file or folder is not there any more."
    )


def test_ctrl_k_and_ctrl_e_are_the_windows_keys(history) -> None:
    assert history._CTRL_KEYS[ord("K")] == "open_link"
    assert history._CTRL_KEYS[ord("E")] == "open_folder"


# -- pictures (IW-CLIP-9) ---------------------------------------------------- #


def _dib(width: int, height: int) -> bytes:
    import struct

    pixels = b"\x00" * (width * height * 4)
    return struct.pack("<IiiHHIIiiII", 40, width, height, 1, 32, 0, len(pixels), 0, 0, 0, 0) + (
        pixels
    )


def _copy_picture(frame: Any, width: int, height: int) -> None:
    sequence = frame.clip.copy("")
    frame._clip_service.on_clipboard_change(
        ClipboardCapture(image=_dib(width, height), sequence=sequence),
        CaptureContext(owner_process="msedge.exe"),
    )


def test_a_picture_row_says_its_shape_and_where_it_came_from(history, inkwell) -> None:
    _copy_picture(inkwell, 1024, 768)
    history.refresh()
    assert history._list.GetItemText(0, 1).startswith("Image, 1024 by 768, ")
    assert history._list.GetItemText(0, 2) == "Edge"
    history._list.Select(0)
    history._sync_buttons()
    for key in ("abbreviation", "open_link", "open_folder"):
        assert not history._buttons[key].IsEnabled(), key
    assert history._buttons["copy"].IsEnabled() and history._buttons["pin"].IsEnabled()
    history.run("mark")
    assert (
        inkwell.said[-1] == presentation.PICTURE_NO_TEXT and len(inkwell._clip_service.marks) == 0
    )


def test_copy_back_puts_the_picture_on_the_clipboard(history, inkwell) -> None:
    _copy_picture(inkwell, 4, 3)
    history.refresh()
    history._list.Select(0)
    history.run("copy")
    assert inkwell.clip.image == _dib(4, 3)
    assert inkwell.said[-1].startswith("Copied: Image, 4 by 3")


def test_enter_on_a_picture_pastes_it_where_you_were(inkwell, monkeypatch) -> None:
    from types import SimpleNamespace

    _turn_on(inkwell)
    _copy_picture(inkwell, 4, 3)
    target = SimpleNamespace(window_handle=42)
    pressed: list[str] = []
    monkeypatch.setattr(inkwell, "_destination_now", lambda: target)
    monkeypatch.setattr(inkwell, "_bring_back", lambda _w: None)
    monkeypatch.setattr(inkwell, "_after_focus_settles", lambda action: action())
    monkeypatch.setattr(inkwell, "_press_paste", lambda: pressed.append("Ctrl+V") or "")

    def choose(window, _title):
        window._list.Select(0)
        window.run("paste")
        return wx.ID_OK

    monkeypatch.setattr(inkwell, "_show_modal_dialog", choose)
    inkwell.open_clipboard_history()
    assert pressed == ["Ctrl+V"] and inkwell.clip.image == _dib(4, 3)
    assert inkwell.said[-1].startswith("Image, 4 by 3")


def test_paste_recent_of_a_picture_stays_on_the_clipboard_when_inkwell_is_in_front(
    inkwell, monkeypatch
) -> None:
    _turn_on(inkwell)
    _copy_picture(inkwell, 2, 2)
    monkeypatch.setattr(inkwell, "_destination_now", lambda: None)
    inkwell.paste_recent(1)
    assert inkwell.clip.image == _dib(2, 2)
    assert inkwell.said[-1].endswith("It is on the clipboard; press Ctrl+V to paste it.")


# -- Clipman's entries beside Inkwell's (IW-CLIP-17) ------------------------- #


class FakeClipmanBridge:
    """Clipman's ``--export``, as the window's snapshot sees it."""

    def __init__(self, entries: list[Any], *, password: str = "") -> None:
        self.entries = entries
        self.password = password
        self.exports: list[str | None] = []

    def export_snapshot(self, *, password: str | None = None) -> list[Any]:
        from quill.core.clipboard_history.clipman import ClipmanPasswordRequiredError

        self.exports.append(password)
        if self.password and password != self.password:
            raise ClipmanPasswordRequiredError("Clipman's history is protected.")
        return list(self.entries)


@pytest.fixture
def clipman_here(inkwell, monkeypatch):
    from quill.core.clipboard_history.clipman import ClipmanEntry

    bridge = FakeClipmanBridge([
        ClipmanEntry("c1", "Best regards, Jeff", name="Sign-off", pinned=True),
        ClipmanEntry("c2", "alpha"),  # Inkwell has it too: listed once
        ClipmanEntry("c3", "https://example.com/clipman"),
    ])
    monkeypatch.setattr(inkwell, "_clipman_status", lambda: FakeStatus(True, True))
    monkeypatch.setattr(inkwell, "_clipman_bridge", lambda: bridge)
    return bridge


def _window(inkwell: Any) -> Any:
    from quill.apps.inkwell_clipboard_window import ClipboardHistoryWindow

    return ClipboardHistoryWindow(inkwell.frame, inkwell, inkwell._clip_service)


def test_clipmans_entries_follow_inkwells_from_a_fresh_export(inkwell, clipman_here) -> None:
    _turn_on(inkwell)
    for text in ("alpha", "beta"):
        _copy(inkwell, text)
    window = _window(inkwell)
    try:
        assert clipman_here.exports == [None]  # one snapshot as the window opened
        rows = [window._list.GetItemText(i, 1) for i in range(window._list.GetItemCount())]
        sources = [window._list.GetItemText(i, 2) for i in range(window._list.GetItemCount())]
        assert len(rows) == 4 and sources[2:] == ["Clipman", "Clipman"]
        assert rows[2] == "Sign-off, Text, 1 line" and rows[3] == "Link: example.com"
        assert window._list.GetItemText(2, 3) == "Pinned"
        assert "Clipman's 3 entries follow Inkwell's" in window._note.GetLabel()
        assert len(inkwell._clip_service.store) == 2  # nothing was stored
    finally:
        window.Destroy()


def test_a_clipman_row_pastes_and_copies_but_changes_nothing(inkwell, clipman_here) -> None:
    _turn_on(inkwell)
    window = _window(inkwell)
    try:
        window._list.Select(0)
        window._sync_buttons()
        for key in ("pin", "name", "delete", "clipman"):
            assert not window._buttons[key].IsEnabled(), key
        assert window._buttons["paste"].IsEnabled() and window._buttons["abbreviation"].IsEnabled()
        window.run("pin")
        assert inkwell.said[-1] == presentation.CLIPMAN_ROW_ONLY
        window.run("copy")
        assert inkwell.clip.text == "Best regards, Jeff" and inkwell.said[-1].startswith("Copied")
        assert len(inkwell._clip_service.store) == 0
        window._list.Select(2)
        window._sync_buttons()
        assert window._buttons["open_link"].IsEnabled()
    finally:
        window.Destroy()


def test_f5_reads_clipmans_entries_again_and_says_how_many(inkwell, clipman_here) -> None:
    from quill.core.clipboard_history.clipman import ClipmanEntry

    _turn_on(inkwell)
    window = _window(inkwell)
    try:
        clipman_here.entries = [ClipmanEntry("c9", "newer in Clipman")]
        window.run("refresh_clipman")
        assert clipman_here.exports == [None, None]
        assert window._list.GetItemText(0, 1).endswith("newer in Clipman")
        assert inkwell.said[-1] == "Read 1 Clipman entry."
        assert any(row.key == "F5" for row in window.context_rows())
    finally:
        window.Destroy()


def test_a_protected_clipman_history_asks_once_and_holds_it_while_open(
    inkwell, clipman_here, monkeypatch
) -> None:
    clipman_here.password = "s3cret"
    asked: list[str] = []
    monkeypatch.setattr(
        inkwell, "_ask_clipman_password", lambda message="": asked.append(message) or "s3cret"
    )
    _turn_on(inkwell)
    window = _window(inkwell)
    try:
        assert len(asked) == 1 and "only while this window is open" in asked[0]
        assert clipman_here.exports == [None, "s3cret"]
        window.run("refresh_clipman")
        assert len(asked) == 1 and clipman_here.exports[-1] == "s3cret"
        clipman_here.password = "changed"
        window.run("refresh_clipman")
        assert inkwell.said[-1].startswith("That is not Clipman's history password")
    finally:
        window.Destroy()
    assert not hasattr(inkwell, "_clipman_password")  # held by the window, not the app


def test_a_failed_snapshot_is_said_and_keeps_inkwells_entries(inkwell, monkeypatch) -> None:
    from quill.platform.windows.clipman_bridge import ClipmanUnavailableError

    class Broken:
        def export_snapshot(self, **_kw: Any) -> list[Any]:
            raise ClipmanUnavailableError("Clipman did not answer.")

    monkeypatch.setattr(inkwell, "_clipman_status", lambda: FakeStatus(True, False))
    monkeypatch.setattr(inkwell, "_clipman_bridge", lambda: Broken())
    _turn_on(inkwell)
    _copy(inkwell, "mine")
    window = _window(inkwell)
    try:
        assert window._list.GetItemCount() == 1
        assert "Clipman did not answer." in window._note.GetLabel()
        window.run("refresh_clipman")
        assert inkwell.said[-1].endswith("Clipman's entries are not shown.")
    finally:
        window.Destroy()


def test_without_clipman_the_window_does_not_change(history, inkwell, monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(inkwell, "_clipman_bridge", lambda: calls.append("bridge"))
    assert not history.shows_clipman and calls == []
    assert "F5" not in {row.key for row in history.context_rows()}
    history.run("refresh_clipman")
    assert inkwell.said[-1] == presentation.CLIPMAN_MISSING and calls == []


def test_with_history_off_the_window_still_opens_for_clipman(inkwell, clipman_here, monkeypatch):
    assert inkwell._sync_command_states()["_clip_history_id"] is True
    shown: list[int] = []

    def show(window, _title):
        shown.append(window._list.GetItemCount())
        return wx.ID_CANCEL

    monkeypatch.setattr(inkwell, "_show_modal_dialog", show)
    inkwell.open_clipboard_history()
    assert shown == [3]  # Clipman's three entries; Inkwell's own history is off and empty


# -- Preferences, Clipboard -------------------------------------------------- #


def test_the_clipboard_page_saves_through_the_service(inkwell) -> None:
    from quill.apps.inkwell_clipboard_prefs import ClipboardPage, apply_clipboard_page

    panel = wx.Panel(inkwell.frame)
    try:
        page = ClipboardPage(panel, wx.BoxSizer(wx.VERTICAL), inkwell)
        page.size.SetValue(250)
        page.days.SetValue(10)
        page._snapshot = page._read()
        assert apply_clipboard_page(inkwell, page) == 1
        config = inkwell._clip_service.config
        assert (config.max_entries, config.keep_days) == (250, 10)
        assert config.enabled is False  # the switch was not touched
        assert set(page.controls()) >= {"inkwell.clipboard_history", "inkwell.clipman_path"}
    finally:
        panel.Destroy()


def test_ticking_the_switch_turns_the_history_on(inkwell) -> None:
    from quill.apps.inkwell_clipboard_prefs import ClipboardPage, apply_clipboard_page

    panel = wx.Panel(inkwell.frame)
    try:
        page = ClipboardPage(panel, wx.BoxSizer(wx.VERTICAL), inkwell)
        page.enabled.SetValue(True)
        page._snapshot = page._read()
    finally:
        panel.Destroy()
    apply_clipboard_page(inkwell, page)  # read after the page is gone, as on OK
    assert inkwell._clip_service.config.enabled is True
    assert inkwell.watcher.started == 1


# -- Clipman ----------------------------------------------------------------- #


def test_clipman_document_reads_back_through_the_importer() -> None:
    from quill.apps.inkwell_clipman import clipman_document
    from quill.core.clipboard_history.clipman import ClipmanEntry
    from quill.core.expansion.importers import clipman as clipman_import

    entries = [
        ClipmanEntry("1", "Best regards", name="sig", group="Mail"),
        ClipmanEntry("2", "unnamed text"),
    ]
    data = clipman_document(entries)
    assert json.loads(data)["Entries"][0]["Name"] == "sig"
    report = clipman_import.parse(data, source_name="The copied Clipman entries")
    assert [e.expansion for e in report.entries] == ["Best regards"]


def test_pause_clipman_is_a_check_item_that_needs_clipman(inkwell, monkeypatch) -> None:
    inkwell.toggle_pause_clipman()
    assert inkwell.said[-1] == presentation.CLIPMAN_MISSING
    monkeypatch.setattr(inkwell, "_clipman_status", lambda: FakeStatus(True, True))
    inkwell.toggle_pause_clipman()
    assert inkwell._clip_service.config.pause_clipman is True
    bar = inkwell.frame.GetMenuBar()
    assert bar.IsChecked(int(inkwell._clipman_pause_id))


def test_clipman_is_paused_around_a_paste_when_chosen(inkwell, monkeypatch) -> None:
    signals: list[str] = []

    class Bridge:
        def signal(self, flag: str) -> None:
            signals.append(flag)

    monkeypatch.setattr(inkwell, "_clipman_status", lambda: FakeStatus(True, True))
    monkeypatch.setattr(inkwell, "_clipman_bridge", lambda: Bridge())
    service = inkwell._clip_service
    service.update_config(service.config.with_changes(pause_clipman=True))
    with inkwell._clipman_paused():
        signals.append("paste")
    assert signals == ["--pause", "paste", "--resume"]


# -- File > Import Abbreviations and Undo Last Import ------------------------ #


def test_file_has_import_and_undo_last_import_with_keys(inkwell) -> None:
    bar = inkwell.frame.GetMenuBar()
    assert bar.FindItemById(int(inkwell._import_id)).GetItemLabel() == (
        "&Import Abbreviations...\tCtrl+O"
    )
    assert bar.FindItemById(int(inkwell._undo_import_id)).GetItemLabel() == (
        "U&ndo Last Import\tCtrl+Shift+Z"
    )


def test_undo_last_import_dims_without_an_import(inkwell, monkeypatch) -> None:
    monkeypatch.setattr(inkwell, "_has_last_import", lambda: False)
    assert inkwell._sync_command_states()["_undo_import_id"] is False
    monkeypatch.setattr(inkwell, "_has_last_import", lambda: True)
    assert inkwell._sync_command_states()["_undo_import_id"] is True


def test_the_import_commands_reach_the_shared_importer(inkwell, monkeypatch) -> None:
    from quill.ui import abbreviation_import_dialog as importer

    calls: list[str] = []
    monkeypatch.setattr(
        importer, "run_import", lambda parent, library, host, **kw: calls.append("import")
    )
    monkeypatch.setattr(
        importer, "undo_last_import", lambda parent, library, host, **kw: calls.append("undo")
    )
    inkwell.import_abbreviations()
    inkwell.undo_last_import()
    assert calls == ["import", "undo"]


# -- Preferences, Expansion: Plain time code types --------------------------- #


def test_the_time_style_choice_reads_and_writes_the_setting() -> None:
    from types import SimpleNamespace

    from quill.apps.inkwell_preferences import _time_style_choice, _time_style_from
    from quill.core.expansion.settings import PLAIN_TIME_STYLES

    spec = _time_style_choice(SimpleNamespace(plain_time_style="24-hour"))
    assert spec.options[spec.selected_index] == "24-hour, like 14:30"
    assert spec.options[0] == "As before (abbreviations 12-hour, snippets 24-hour)"
    assert spec.key == "inkwell.plain_time_style" and spec.help_text
    assert [_time_style_from([i]) for i in range(4)] == list(PLAIN_TIME_STYLES)
    assert _time_style_from([]) == ""
