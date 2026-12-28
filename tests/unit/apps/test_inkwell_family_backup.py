"""Quill Inkwell's File > Back Up Family Settings and Restore Family Settings.

The rows reach the shared family backup (quill.ui.family_backup_commands) with
Inkwell's own window, announcer and modal path, and Restore names Inkwell as the
app asking; the labels show the keys bound in APP_KEYMAPS["inkwell"]. Through
Inkwell's own handler, Restore refuses and names another open QUILL app, asks
Yes or No with No the default, and makes nothing ready on No.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.apps.inkwell_family import InkwellFamilyMixin  # noqa: E402
from quill.core.app_keymaps import APP_KEYMAPS  # noqa: E402
from quill.core.quillville import restore_at_launch  # noqa: E402
from quill.core.quillville.backup import BackupSource, backup_family_settings  # noqa: E402
from quill.ui import family_backup_commands as fbc  # noqa: E402


class _Host(InkwellFamilyMixin):
    def __init__(self, frame: Any = None) -> None:
        self.frame = frame
        self.said: list[str] = []
        self.kept: list[Any] = []

    def _announce(self, text: str) -> None:
        self.said.append(text)

    def _show_modal_dialog(self, _dialog: Any, _label: str) -> int:
        return wx.ID_CANCEL

    def _menu_label(self, title: str, command_id: str) -> str:
        binding = APP_KEYMAPS["inkwell"].get(command_id)
        return f"{title}\t{binding}" if binding else title

    def _keep_menu_ids(self, *ids: Any) -> None:
        self.kept.extend(ids)


@pytest.fixture
def backup_file(tmp_path: Path) -> Path:
    folder = tmp_path / "old"
    folder.mkdir()
    (folder / "inkwell.json").write_text('{"start_in_tray": true}', encoding="utf-8")
    target = tmp_path / "family.zip"
    sources = [BackupSource("inkwell", "Quill Inkwell", folder, ("inkwell.json",))]
    assert backup_family_settings(target, stamped="2026-12-28", sources=sources).ok
    return target


@pytest.fixture
def staged(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """Every restore made ready; nothing is staged on disk."""
    calls: list[Path] = []

    def fake_stage(source: Path, **_kw: Any) -> str:
        calls.append(source)
        return "pending"

    monkeypatch.setattr(restore_at_launch, "stage_restore", fake_stage)
    return calls


def test_back_up_hands_the_shared_command_inkwells_window_and_announcer(monkeypatch) -> None:
    calls: list[tuple[Any, dict[str, Any]]] = []
    monkeypatch.setattr(
        fbc, "back_up_family_settings", lambda parent, **kw: calls.append((parent, kw)) or "made"
    )
    host = _Host(frame="the frame")
    assert host.back_up_family_settings() == "made"
    ((parent, kwargs),) = calls
    assert parent == "the frame"
    kwargs["announce"]("Backed up.")
    assert host.said == ["Backed up."]
    assert kwargs["show_modal"] == host._show_modal_dialog


def test_back_up_cancelled_in_the_chooser_says_and_writes_nothing(
    wx_session_app, monkeypatch, tmp_path
) -> None:
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: None)
    host = _Host()
    assert host.back_up_family_settings() is None
    assert host.said == []
    assert list(tmp_path.iterdir()) == []


def test_restore_names_quill_inkwell_as_the_app_asking(monkeypatch) -> None:
    calls: list[tuple[Any, dict[str, Any]]] = []
    monkeypatch.setattr(
        fbc, "restore_family_settings", lambda parent, **kw: calls.append((parent, kw)) or None
    )
    host = _Host(frame="the frame")
    assert host.restore_family_settings() is None
    ((parent, kwargs),) = calls
    assert parent == "the frame"
    assert kwargs["app_key"] == "inkwell" and kwargs["app_name"] == "Quill Inkwell"
    assert kwargs["show_modal"] == host._show_modal_dialog


def test_restore_cancelled_in_the_chooser_writes_nothing(monkeypatch, tmp_path, staged) -> None:
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: None)
    host = _Host()
    assert host.restore_family_settings() is None
    assert staged == []
    assert list(tmp_path.iterdir()) == []


def test_restore_refuses_and_names_another_open_app(
    wx_session_app, monkeypatch, backup_file, staged
) -> None:
    asked_to_exclude: list[str] = []

    def open_apps(*, exclude: str = "") -> list[str]:
        asked_to_exclude.append(exclude)
        return ["Quill Radio"]

    monkeypatch.setattr(restore_at_launch, "open_family_apps", open_apps)
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: backup_file)
    boxes: list[tuple[str, bool]] = []
    monkeypatch.setattr(
        fbc,
        "_message",
        lambda _p, text, _t, *, show_modal, question=False: (
            boxes.append((text, question)) or wx.ID_OK
        ),
    )
    assert _Host().restore_family_settings() is None
    assert asked_to_exclude == ["inkwell"]  # Inkwell itself being open is fine
    ((text, question),) = boxes
    assert not question and text.startswith("Close Quill Radio first, then restore.")
    assert "Nothing was changed." in text
    assert staged == []


@pytest.mark.parametrize(
    ("answer", "ready"), [(wx.ID_NO, False), (wx.ID_YES, True)], ids=["no", "yes"]
)
def test_restore_asks_yes_or_no_and_makes_ready_only_on_yes(
    wx_session_app, monkeypatch, backup_file, staged, answer, ready
) -> None:
    monkeypatch.setattr(restore_at_launch, "open_family_apps", lambda *, exclude="": [])
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: backup_file)
    questions: list[str] = []

    def message(_p: Any, text: str, _t: str, *, show_modal: Any, question: bool = False) -> int:
        if question:
            questions.append(text)
            return answer
        return wx.ID_OK

    monkeypatch.setattr(fbc, "_message", message)
    result = _Host().restore_family_settings()
    assert len(questions) == 1
    assert "This backup has the settings of Quill Inkwell." in questions[0]
    assert "Nothing is written yet" in questions[0] and "close Quill Inkwell" in questions[0]
    assert (result == "pending") is ready
    assert staged == ([backup_file] if ready else [])


def test_the_restore_question_defaults_to_no(wx_session_app, monkeypatch) -> None:
    styles: list[int] = []

    class _Dialog:
        def __init__(self, _parent: Any, _text: str, _title: str, style: int) -> None:
            styles.append(style)

        def Destroy(self) -> None:  # noqa: N802 - wx's name
            pass

    monkeypatch.setattr(fbc.wx, "MessageDialog", _Dialog)
    monkeypatch.setattr(fbc, "apply_modal_ids", lambda *_a, **_k: None)
    answer = fbc._message(
        None, "Restore?", fbc.RESTORE_TITLE, show_modal=lambda *_a: wx.ID_NO, question=True
    )
    assert answer == wx.ID_NO
    (style,) = styles
    assert style & wx.YES_NO and style & wx.NO_DEFAULT


def test_file_menu_rows_show_the_bound_keys_and_run_the_handlers(
    wx_session_app, monkeypatch
) -> None:
    ran: list[str] = []
    monkeypatch.setattr(_Host, "back_up_family_settings", lambda self: ran.append("backup"))
    monkeypatch.setattr(_Host, "restore_family_settings", lambda self: ran.append("restore"))
    frame = wx.Frame(None)
    try:
        host = _Host(frame)
        menu = wx.Menu()
        host._append_family_backup_rows(menu)
        labels = [menu.FindItemByPosition(i).GetItemLabel() for i in range(2)]
        assert labels == [
            "Back &Up Family Settings...\tCtrl+Shift+F10",
            "&Restore Family Settings...\tCtrl+Shift+F11",
        ]
        assert menu.FindItemByPosition(2).IsSeparator()
        assert len(host.kept) == 2
        for item_id in host.kept:
            event = wx.CommandEvent(wx.wxEVT_MENU, int(item_id))
            frame.GetEventHandler().ProcessEvent(event)
        assert ran == ["backup", "restore"]
    finally:
        frame.Destroy()


def test_the_inkwell_keys_match_the_other_apps() -> None:
    inkwell = APP_KEYMAPS["inkwell"]
    assert inkwell["inkwell.family_backup"] == "Ctrl+Shift+F10"
    assert inkwell["inkwell.family_restore"] == "Ctrl+Shift+F11"
    assert inkwell["inkwell.family_backup"] == APP_KEYMAPS["weather"]["weather.family_backup"]
    # The AI rows Inkwell already had are still there.
    assert inkwell["inkwell.ai_suggest"] == "Ctrl+Shift+A"


def test_inkwell_main_applies_a_staged_restore_before_the_first_window() -> None:
    import inspect

    from quill.apps import inkwell

    source = inspect.getsource(inkwell.main)
    assert source.index("apply_pending_at_launch()") < source.index("QuillInkwellFrame(")
