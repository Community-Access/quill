"""Menu commands that raised instead of opening, each run on real windows (2026-12-31).

A sweep of every app's menus found them. Each test drives the code the menu
row runs, with the real wx or core object that the older tests replaced.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")


# -- the text box in a wx.TextEntryDialog ------------------------------------------


def test_the_text_box_of_a_real_text_entry_dialog_is_found(wx_session_app) -> None:
    from quill.ui.text_entry_field import text_entry_field

    dialog = wx.TextEntryDialog(None, "Queued message", "Edit", "hello")
    try:
        field = text_entry_field(dialog)
        assert isinstance(field, wx.TextCtrl)
        assert field.GetValue() == "hello"
    finally:
        dialog.Destroy()


def test_a_window_without_a_text_box_gives_none(wx_session_app) -> None:
    from quill.ui.text_entry_field import text_entry_field

    dialog = wx.Dialog(None)
    try:
        assert text_entry_field(dialog) is None
    finally:
        dialog.Destroy()


def test_nothing_asks_wx_for_a_text_box_it_does_not_offer() -> None:
    from pathlib import Path

    import quill.ui

    if hasattr(wx.TextEntryDialog, "GetTextCtrl"):
        pytest.skip("this wxPython has it")
    root = Path(quill.ui.__file__).parent
    callers = [path.name for path in root.rglob("*.py") if b".GetTextCtrl()" in path.read_bytes()]
    assert callers == []


# -- Quill Radio ---------------------------------------------------------------------


class _Registry:
    def get(self, _command_id: str) -> None:
        return None

    def list(self, *_args: Any) -> list[Any]:
        return []


def test_radio_command_windows_get_a_real_parent(wx_session_app) -> None:
    from quill.ui.command_key_hosts import _radio_host

    frame = wx.Frame(None)
    app = SimpleNamespace(
        frame=frame,
        commands=_Registry(),
        _show_modal_dialog=lambda *_a: wx.ID_CANCEL,
        _announce=lambda *_a, **_k: None,
    )
    try:
        assert _radio_host(app)._parent is frame
    finally:
        frame.Destroy()


def test_marking_a_moment_reads_the_oldest_recording(quill_data_dir) -> None:
    from quill.core.radio.recording import RadioRecorder
    from quill.ui.radio.live_moment_commands import mark_live_moment

    class _Recorder(RadioRecorder):
        def __init__(self, jobs: list[Any]) -> None:  # no ffmpeg, no threads
            self.jobs = jobs

        def active_jobs(self) -> list[Any]:
            return self.jobs

    first = SimpleNamespace(
        station_name="First FM", stream_url="https://a.example/live", destination="a.mp3"
    )
    second = SimpleNamespace(
        station_name="Second FM", stream_url="https://b.example/live", destination="b.mp3"
    )
    said: list[str] = []
    host = SimpleNamespace(_radio_recorder=_Recorder([first, second]), _announce=said.append)
    assert mark_live_moment(host) is True
    assert "First FM" in said[0]
    assert host._live_moment_draft.recording_path == "a.mp3"

    idle = SimpleNamespace(_radio_recorder=_Recorder([]), _announce=said.append)
    assert mark_live_moment(idle) is True
    assert "Live broadcast" in said[-1]


# -- QUILL's Watch Queue Monitor -------------------------------------------------------


def test_the_watch_queue_monitor_reads_a_real_queue(wx_session_app, tmp_path) -> None:
    from quill.core.watch_queue import WatchQueue
    from quill.ui.main_frame_watch_folder import WatchFolderRuntimeMixin

    dialog = wx.Dialog(None)
    queue = WatchQueue(storage_path=tmp_path / "queue.json")
    host = SimpleNamespace(
        _watch_queue_monitor=dialog,
        _watch_queue_listbox=wx.ListBox(dialog),
        _watch_queue_summary=wx.StaticText(dialog),
        _watch_queue_pause_button=wx.Button(dialog),
        _watch_queue_items_cache=[],
        _watch_service=SimpleNamespace(
            queue=queue, queue_items=list, queue_counts=dict, primed_count=lambda: 0
        ),
    )
    try:
        WatchFolderRuntimeMixin._refresh_watch_queue_monitor(host)
        assert host._watch_queue_pause_button.GetLabel() == "Pause"
        assert "(paused)" not in host._watch_queue_summary.GetLabel()
        queue.pause()
        WatchFolderRuntimeMixin._refresh_watch_queue_monitor(host)
        assert host._watch_queue_pause_button.GetLabel() == "Resume"
        assert "(paused)" in host._watch_queue_summary.GetLabel()
    finally:
        dialog.Destroy()


# -- the AI menus of Quill GitHub, QuillPress and QUILL Social ---------------------------


@pytest.mark.parametrize("app", ["quillgithub", "quillpress", "social"])
def test_these_apps_keep_an_ai_choice_of_their_own(app: str, tmp_path) -> None:
    from quill.core.ai.app_ai_settings import (
        AppAiSettings,
        load_app_ai_settings,
        save_app_ai_settings,
    )

    save_app_ai_settings(tmp_path, app, AppAiSettings(ai_connection="chatgpt"))
    assert (tmp_path / f"{app}-ai.json").is_file()
    assert load_app_ai_settings(tmp_path, app).ai_connection == "chatgpt"


@pytest.mark.parametrize(
    ("module", "name", "app_id"),
    [
        ("quill.apps.quillgithub", "QuillGitHubFrame", "quillgithub"),
        ("quill.apps.quillpress", "QuillPressFrame", "quillpress"),
    ],
)
def test_the_ai_menu_opens_choose_your_ai(
    wx_session_app, quill_data_dir, monkeypatch, module: str, name: str, app_id: str
) -> None:
    import importlib

    app = getattr(importlib.import_module(module), name)()
    opened: list[tuple[Any, ...]] = []
    try:
        monkeypatch.setattr(app, "_ai_open_choose", lambda *a, **_k: opened.append(a))
        host = app._ai_host()
        assert host._app == app_id and hasattr(host.settings, "ai_connection")
        app.cmd_ai_choose()
        app.cmd_ai_ask_document()  # no AI chosen yet: the choice comes first
        assert len(opened) == 2
        # Unlike the apps with no document, an answer goes into this one.
        app.control.SetValue("One.")
        app._insert_below("Two.")
        assert app.control.GetValue().split() == ["One.", "Two."]
    finally:
        app.frame.Destroy()


# -- QUILL's Look Up Word -------------------------------------------------------------


def test_look_up_word_gets_quills_own_word_service(monkeypatch) -> None:
    """MainFrame's ``_lexical_service`` attribute, None at start, hid the
    method of the same name, so looking up any word raised."""
    from quill.ui.main_frame import MainFrame

    seen: list[Any] = []
    monkeypatch.setattr(
        "quill.ui.lookup_window.show_lookup", lambda *_a, **kwargs: seen.append(kwargs["service"])
    )
    frame = MainFrame.__new__(MainFrame)
    frame._lexical_service = None  # as MainFrame.__init__ leaves it
    monkeypatch.setattr(MainFrame, "_ai_parent", lambda _self: None)
    monkeypatch.setattr(MainFrame, "_online_lookups_allowed", lambda _self: False)
    frame._look_up_word("house", None)
    assert seen == [frame._get_lexical_service()]
