"""Back Up and Restore Family Settings in Converter, Studio, Transcribe, Capture,
QuillPress, Quill Beacon and QUILL Social (#5291, #5293 to #5298).

The rows and their keys are checked on each app's real menu bar in
``tests/unit/ui/test_family_settings_and_palette_keys.py``. Here: both handlers
run, a cancelled chooser writes nothing, Restore names another open app, and a
restore that is ready is applied before the app opens its first window.
"""

from __future__ import annotations

import importlib
import inspect
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.app_keymaps import APP_KEYMAPS  # noqa: E402
from quill.core.quillville import restore_at_launch  # noqa: E402
from quill.core.quillville.backup import BackupSource, backup_family_settings  # noqa: E402
from quill.ui import family_backup_commands as fbc  # noqa: E402

_APPS = {
    "converter": "Quill Converter",
    "studio": "QUILL Studio",
    "transcribe": "QUILL Transcribe",
    "capture": "QUILL Capture",
    "quillpress": "QuillPress",
    "beacon": "Quill Beacon",
    "social": "QUILL Social",
}


class _Shell:
    """What the shared rows need of an ``AppShellFrame``."""

    def __init__(self, frame: Any, app_key: str) -> None:
        self.frame = frame
        self.app_key = app_key
        self.said: list[str] = []
        self.kept: list[Any] = []

    def _announce(self, text: str) -> None:
        self.said.append(text)

    def _show_modal_dialog(self, _dialog: Any, _label: str) -> int:
        return wx.ID_CANCEL

    def _menu_label(self, title: str, command_id: str) -> str:
        return f"{title}\t{APP_KEYMAPS[self.app_key][command_id]}"

    def _keep_menu_ids(self, *ids: Any) -> None:
        self.kept.extend(ids)


@pytest.fixture
def backup_file(tmp_path: Path) -> Path:
    folder = tmp_path / "old"
    folder.mkdir()
    (folder / "settings.json").write_text('{"font": 21}', encoding="utf-8")
    target = tmp_path / "family.zip"
    sources = [BackupSource("radio", "Quill Radio", folder, ("settings.json",))]
    assert backup_family_settings(target, stamped="2026-12-31", sources=sources).ok
    return target


@pytest.fixture
def staged(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    calls: list[Path] = []
    monkeypatch.setattr(
        restore_at_launch, "stage_restore", lambda source, **_kw: calls.append(source)
    )
    return calls


@pytest.mark.parametrize("app_key", list(_APPS))
def test_a_cancelled_chooser_writes_nothing(wx_session_app, monkeypatch, staged, app_key) -> None:
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: None)
    said: list[str] = []
    back_up, restore = fbc.family_backup_handlers(
        None, app_key=app_key, app_name=_APPS[app_key], announce=said.append
    )
    assert back_up() is None and restore() is None
    assert said == [] and staged == []


@pytest.mark.parametrize("app_key", list(_APPS))
def test_restore_names_another_open_app_and_changes_nothing(
    wx_session_app, monkeypatch, backup_file, staged, app_key
) -> None:
    excluded: list[str] = []

    def open_apps(*, exclude: str = "") -> list[str]:
        excluded.append(exclude)
        return ["Quill Weather"]

    monkeypatch.setattr(restore_at_launch, "open_family_apps", open_apps)
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: backup_file)
    boxes: list[str] = []
    monkeypatch.setattr(fbc, "_message", lambda _p, text, _t, **_kw: boxes.append(text) or wx.ID_OK)
    _back_up, restore = fbc.family_backup_handlers(
        None, app_key=app_key, app_name=_APPS[app_key], announce=boxes.append
    )
    assert restore() is None
    assert excluded == [app_key] and staged == []
    assert len(boxes) == 1 and boxes[0].startswith("Close Quill Weather first")


@pytest.mark.parametrize("app_key", ["converter", "studio", "transcribe"])
def test_the_shared_rows_show_the_bound_keys_and_run(wx_session_app, monkeypatch, app_key) -> None:
    ran: list[Any] = []
    monkeypatch.setattr(fbc, "back_up_family_settings", lambda *_a, **_k: ran.append("backup"))
    monkeypatch.setattr(fbc, "restore_family_settings", lambda *_a, **kw: ran.append(kw["app_key"]))
    frame = wx.Frame(None)
    try:
        host = _Shell(frame, app_key)
        menu = wx.Menu()
        fbc.append_family_backup_rows(
            host,
            menu,
            app_key=app_key,
            app_name=_APPS[app_key],
            backup_label="&Back Up",
            restore_label="&Restore",
            from_keymap=True,
        )
        rows = [menu.FindItemByPosition(i).GetItemLabel().split("\t")[1] for i in range(2)]
        keys = APP_KEYMAPS[app_key]
        assert rows == [keys[f"{app_key}.family_backup"], keys[f"{app_key}.family_restore"]]
        for item_id in host.kept:
            frame.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, int(item_id)))
        assert ran == ["backup", app_key]
    finally:
        frame.Destroy()


def test_quillpress_hands_the_shared_code_its_own_window(monkeypatch) -> None:
    from quill.apps import quillpress_family

    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(
        quillpress_family, "back_up_family_settings", lambda parent, **kw: calls.append(kw)
    )
    monkeypatch.setattr(
        quillpress_family, "restore_family_settings", lambda parent, **kw: calls.append(kw)
    )

    class Press(quillpress_family.QuillPressFamilyMixin, _Shell):
        pass

    press = Press("the frame", "quillpress")
    press.back_up_family_settings()
    press.restore_family_settings()
    assert calls[0]["announce"] == press._announce
    assert (calls[1]["app_key"], calls[1]["app_name"]) == ("quillpress", "QuillPress")


def test_beacons_palette_runs_the_same_two_commands(monkeypatch) -> None:
    from quill.apps.beacon import family

    ran: list[Any] = []
    monkeypatch.setattr(fbc, "back_up_family_settings", lambda *_a, **_k: ran.append("backup"))
    monkeypatch.setattr(
        fbc, "restore_family_settings", lambda *_a, **kw: ran.append(kw["app_name"])
    )
    frame = SimpleNamespace(announcer=SimpleNamespace(say=ran.append))
    rows = family.palette_rows(frame)
    assert [(row.name, row.shortcut) for row in rows] == [
        ("Back Up Family Settings", "Ctrl+Shift+F10"),
        ("Restore Family Settings", "Ctrl+Shift+F11"),
    ]
    for row in rows:
        row.handler(None)
    assert ran == ["backup", "Quill Beacon"]


@pytest.mark.parametrize(
    ("module", "first_window"),
    [
        ("quill.apps.converter", "QuillConverterFrame("),
        ("quill.apps.studio", "StudioAppFrame("),
        ("quill.apps.transcribe", "QuillTranscribeFrame("),
        ("quill.apps.quillpress", "QuillPressFrame("),
        ("quill.apps.capture", "CaptureFrame("),
        ("quill.apps.beacon", "return run()"),
        ("quill.apps.social", "return run()"),
    ],
)
def test_main_applies_a_ready_restore_before_the_first_window(module, first_window) -> None:
    source = inspect.getsource(importlib.import_module(module).main)
    assert source.index("apply_pending_at_launch()") < source.index(first_window)


def test_a_packaged_capture_applies_a_ready_restore_too() -> None:
    from quill.apps import capture

    source = inspect.getsource(capture.main)
    assert source.index("apply_pending_family_restore()") < source.index("CaptureFrame(")


@pytest.mark.skipif(not wx.Platform == "__WXMSW__", reason="a Windows mutex")
@pytest.mark.parametrize("app_key", ["capture", "social", "beacon"])
def test_an_app_with_no_guard_is_seen_as_open_while_it_holds_its_marker(
    monkeypatch, app_key
) -> None:
    from quill.core.quillville import local

    monkeypatch.setitem(local._MUTEX_PREFIXES, app_key, f"quill-test-{app_key}")
    prefix = local.running_mutex_prefix(app_key)
    assert local._probe_mutex(prefix) is False
    marker = fbc.hold_running_marker(app_key)
    assert local._probe_mutex(prefix) is True
    del marker
    assert local._probe_mutex(prefix) is False
