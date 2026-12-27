"""QUILL Player's "When closing the window": Exit, Minimize to Tray, or Ask.

Jeff, 2026-12-24: Alt+F4 always exited the Player. It now answers the same
setting Quill Radio and QUILL Cast have, in the same words, through the shared
``AppShellFrame.handle_app_close`` -- and File > Exit still always exits.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.apps import player_close  # noqa: E402


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    from quill.apps.player import QuillMediaPlayerFrame

    frame = QuillMediaPlayerFrame()
    said: list[str] = []
    frame._announce = said.append  # type: ignore[method-assign]
    saved: list[str] = []
    trayed: list[bool] = []
    monkeypatch.setattr(frame, "_save_resume", lambda: saved.append("resume"))
    monkeypatch.setattr(frame, "_send_to_tray", lambda: trayed.append(True))
    frame.saved_resume = saved  # type: ignore[attr-defined]
    frame.trayed = trayed  # type: ignore[attr-defined]
    # Capture the real cleanup before a test can replace it to observe whether
    # minimizing stops any clocks. Fixture teardown runs before monkeypatch undo.
    stop_clocks = player_close.stop_player_clocks
    try:
        yield frame
    finally:
        stop_clocks(frame)
        frame.frame.Destroy()


def _close(app: Any) -> Any:
    event = wx.CloseEvent(wx.wxEVT_CLOSE_WINDOW, app.frame.GetId())
    event.SetCanVeto(True)
    player_close.on_player_close(app, event)
    return event


def _playing(app: Any, monkeypatch: pytest.MonkeyPatch, on: bool) -> None:
    monkeypatch.setattr(app._player, "is_playing", lambda: on)


def test_the_answers_are_radios_and_exit_is_the_default(player: Any) -> None:
    from quill.apps.radio import _CLOSE_ACTION_LABELS, _CLOSE_ACTION_VALUES

    assert player_close.CLOSE_ACTION_LABELS == _CLOSE_ACTION_LABELS
    assert player_close.CLOSE_ACTION_VALUES == _CLOSE_ACTION_VALUES
    assert player_close.saved_close_action() == "exit"


def test_exit_saves_the_place_and_closes(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    _playing(player, monkeypatch, True)
    event = _close(player)
    assert not event.GetVeto()
    assert player.saved_resume == ["resume"]
    assert player.trayed == []


def test_exit_takes_down_the_tray_icon(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """A live TaskBarIcon keeps wx's main loop running: File > Exit closed the
    window and left the Player running in the tray (2026-12-26)."""
    removed: list[bool] = []
    monkeypatch.setattr(player, "_remove_tray_icon", lambda: removed.append(True))
    event = _close(player)
    assert not event.GetVeto()
    assert removed == [True]


def test_minimize_goes_to_the_tray_and_keeps_playing(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    player_close.save_close_action("minimize")
    _playing(player, monkeypatch, True)
    stopped: list[bool] = []
    monkeypatch.setattr(player_close, "stop_player_clocks", lambda _app: stopped.append(True))
    event = _close(player)
    assert event.GetVeto()
    assert player.trayed == [True]
    assert player.saved_resume == [] and stopped == []  # nothing was shut down


def test_file_exit_always_exits_even_when_closing_minimizes(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    player_close.save_close_action("minimize")
    player._exit_requested = True  # what File > Exit and the tray's Exit set
    event = _close(player)
    assert not event.GetVeto()
    assert player.trayed == []
    assert player.saved_resume == ["resume"]


def test_file_exit_sets_the_flag_the_close_honours(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    closed: list[bool] = []
    monkeypatch.setattr(player.frame, "Close", lambda *_a: closed.append(player._exit_requested))
    player._exit_application()
    assert closed == [True]


def test_ask_with_nothing_playing_just_exits(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    player_close.save_close_action("ask")
    _playing(player, monkeypatch, False)
    event = _close(player)
    assert not event.GetVeto()
    assert player.saved_resume == ["resume"]


def test_ask_while_playing_asks_outside_the_close_handler(
    player: Any, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.ui.media import player_close_confirm_dialog as confirm

    player_close.save_close_action("ask")
    _playing(player, monkeypatch, True)
    queued: list[Any] = []
    wx_call_after(lambda fn, *a, **k: queued.append((fn, a, k)))
    shown: list[str] = []

    def answer(self: Any) -> tuple[str, bool]:
        shown.append(self.dialog.GetTitle())
        self.dialog.Destroy()
        return ("minimize", True)

    monkeypatch.setattr(confirm.PlayerCloseConfirmDialog, "show", answer)
    event = _close(player)
    assert event.GetVeto()
    assert shown == []  # never a modal from inside EVT_CLOSE
    for fn, args, kwargs in queued:
        fn(*args, **kwargs)
    assert shown == ["Closing QUILL Player"]
    assert player.trayed == [True]
    assert player_close.saved_close_action() == "minimize"  # Don't ask me again


def test_cancel_in_the_question_keeps_the_window(
    player: Any, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.ui.media import player_close_confirm_dialog as confirm

    player_close.save_close_action("ask")
    _playing(player, monkeypatch, True)
    queued: list[Any] = []
    wx_call_after(lambda fn, *a, **k: queued.append((fn, a, k)))

    def cancel(self: Any) -> None:
        self.dialog.Destroy()

    monkeypatch.setattr(confirm.PlayerCloseConfirmDialog, "show", cancel)
    closed: list[bool] = []
    monkeypatch.setattr(player.frame, "Close", lambda *_a: closed.append(True))
    _close(player)
    for fn, args, kwargs in queued:
        fn(*args, **kwargs)
    assert closed == [] and player.trayed == [] and player.saved_resume == []
    assert player_close.saved_close_action() == "ask"


def test_the_question_has_exit_as_default_and_f1_help(wx_session_app: Any) -> None:
    from quill.ui.media.player_close_confirm_dialog import PlayerCloseConfirmDialog

    dialog = PlayerCloseConfirmDialog(None)
    try:
        assert dialog.dialog.GetTitle() == "Closing QUILL Player"
        assert dialog.dialog.GetHelpText()
        for child in dialog.dialog.GetChildren():
            if isinstance(child, (wx.Button, wx.CheckBox)):
                assert child.GetHelpText(), child.GetLabel()
        dialog._dont_ask_check.SetValue(True)
        dialog._choose("exit")
        assert dialog._result == ("exit", True)
    finally:
        dialog.dialog.Destroy()


def test_minimize_hides_the_window_and_says_where_it_went(
    quill_data_dir: Path, wx_session_app: Any
) -> None:
    from quill.apps.player import QuillMediaPlayerFrame

    app = QuillMediaPlayerFrame()
    said: list[str] = []
    app._announce = said.append  # type: ignore[method-assign]
    real_icon = app._tray_icon
    try:
        app.frame.Show()
        app._tray_icon = None  # no tray icon: the taskbar, never nowhere
        app._send_to_tray()
        assert app.frame.IsShown() and app.frame.IsIconized()
        assert said[-1] == "QUILL Player is minimized to the taskbar and keeps playing."
        app.frame.Iconize(False)
        app._tray_icon = real_icon or object()
        app._send_to_tray()
        assert not app.frame.IsShown()
        assert said[-1].startswith("QUILL Player is in the tray")
    finally:
        app._tray_icon = real_icon
        from quill.apps.player_close import stop_player_clocks

        stop_player_clocks(app)
        app.frame.Destroy()
