"""Quill Converter's Auphonic (beta) switch: off hides every Auphonic surface, on shows it.

Owner's request (2026-12-15): "Auphonic should be put behind a beta checkbox
for Converter and hide all Auphonic features unless checked." The switch is
File > Preferences > Auphonic (beta), ``ConverterSettings.auphonic_beta``,
off for a new user; somebody who had already used Auphonic starts with it on
(``converter_settings.auphonic_used_before``). Turning it off only hides:
the stored token, Production History and the waiting work are kept.

The real window is built in Safe Mode on an empty data folder, as the
documented-menus gate builds it: a new install has no show/hide key, so
nothing is registered system-wide and this file is not ``machine_global``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from quill.core import converter_settings
from quill.core.converter_settings import ConverterSettings
from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

#: The real token signal: read before tests/conftest.py's autouse fixture
#: replaces it, per test, so the developer's own token never counts.
_REAL_TOKEN_STORED = converter_settings.auphonic_token_stored

#: The four Auphonic rows, by the words of their labels, and their keys.
AUPHONIC_ROWS = {
    "Process with Auphonic": "Ctrl+Shift+A",
    "Auphonic Work Waiting": "Ctrl+Alt+A",
    "Auphonic Production History": "Ctrl+Alt+H",
    "Auphonic Account": "Ctrl+Alt+Shift+A",
}


@pytest.fixture
def frame(quill_data_dir, monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    from quill.apps import converter as converter_app

    monkeypatch.setattr(converter_app, "_find_ffmpeg", lambda: None)
    app = shared_wx_app()
    window = converter_app.QuillConverterFrame(safe_mode=True)
    said: list[str] = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: said.append(text))
    window.said = said
    try:
        yield window
    finally:
        window._ipc_timer.Stop()
        window._remove_tray_icon()
        window.frame.Destroy()
        del app


def _rows(window: Any) -> list[Any]:
    from quill.ui.menu_palette import menu_rows

    return menu_rows(window.frame.GetMenuBar())


def _auphonic_rows(window: Any) -> list[Any]:
    return [row for row in _rows(window) if "auphonic" in row.label.lower()]


def _convert_menu_labels(window: Any) -> list[str]:
    bar = window.frame.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu("Convert"))
    return ["-" if item.IsSeparator() else item.GetItemLabelText() for item in menu.GetMenuItems()]


# -- off: nothing Auphonic is visible or reachable ------------------------------------- #


def test_a_new_install_starts_with_auphonic_off_and_shows_none_of_it(frame) -> None:
    from quill.apps.converter_menu import shortcut_list

    assert frame._settings.auphonic_beta is False
    assert _auphonic_rows(frame) == []  # the menu bar, so Find a Setting or Command too
    keys = shortcut_list(frame.frame.GetMenuBar())
    assert "Auphonic" not in keys
    for key in AUPHONIC_ROWS.values():
        assert f": {key}\n" not in keys + "\n", key
    labels = _convert_menu_labels(frame)
    assert "-" not in (labels[0], labels[-1])
    assert all(a != "-" or b != "-" for a, b in zip(labels, labels[1:], strict=False)), labels


def test_off_its_keys_are_not_bound_by_any_row(frame) -> None:
    bar = frame.frame.GetMenuBar()
    rows = [item for _m, item, _p in frame._auphonic_rows if not item.IsSeparator()]
    assert len(rows) == len(AUPHONIC_ROWS)
    for item in rows:
        assert bar.FindItemById(item.GetId()) is None


def test_off_f1_and_about_do_not_mention_auphonic(frame, monkeypatch) -> None:
    from quill.apps import converter_actions

    assert "Auphonic" not in frame._converter_purpose("Quill Converter")
    assert "Auphonic" not in frame._app_ai_purpose()
    shown: list[str] = []
    monkeypatch.setattr(
        converter_actions, "show_app_about", lambda _h, text, **_k: shown.append(text)
    )
    frame._show_about()
    assert "Auphonic" not in shown[0] and "nothing is uploaded." in shown[0]


def test_off_the_commands_decline_and_open_nothing(frame, monkeypatch) -> None:
    from quill.apps.converter_auphonic_history import BETA_OFF
    from quill.ui import converter_auphonic_dialog, converter_auphonic_history_dialog

    def opened(*_a: Any, **_k: Any) -> None:
        raise AssertionError("an Auphonic window opened while Auphonic (beta) is off")

    monkeypatch.setattr(converter_auphonic_history_dialog, "ask_history", opened)
    monkeypatch.setattr(converter_auphonic_history_dialog, "show_account", opened)
    monkeypatch.setattr(converter_auphonic_dialog, "ask_resume", opened)
    frame.process_with_auphonic()
    frame.show_auphonic_work()
    frame.show_auphonic_history()
    frame.show_auphonic_account()
    assert frame.said == [BETA_OFF] * 4


def test_off_waiting_work_is_kept_but_not_announced_at_launch(frame, monkeypatch) -> None:
    from quill.apps import converter_auphonic
    from quill.core.publish.auphonic_plan import PendingProduction, add_pending, pending_path

    add_pending(pending_path(), PendingProduction("U1", "separate", "Talk", [], "", "x"))
    later: list[str] = []
    monkeypatch.setattr(
        converter_auphonic.wx, "CallLater", lambda _ms, _fn, text: later.append(text)
    )
    frame._note_pending_auphonic()
    assert later == []
    frame._settings.auphonic_beta = True
    frame._note_pending_auphonic()
    assert later and "Ctrl+Alt+A" in later[0]


# -- on: everything at once, without a restart --------------------------------------- #


def test_turning_it_on_shows_every_row_with_its_key_at_once(frame) -> None:
    from quill.apps.converter_preferences import set_auphonic_beta

    before = _convert_menu_labels(frame)
    set_auphonic_beta(frame, True)
    rows = {row.label: row for row in _auphonic_rows(frame)}
    for words in AUPHONIC_ROWS:
        assert any(label.startswith(words) for label in rows), (words, sorted(rows))
    bar = frame.frame.GetMenuBar()
    for _menu, item, _position in frame._auphonic_rows:
        if not item.IsSeparator():
            assert bar.FindItemById(item.GetId()) is not None
            key = item.GetItemLabel().partition("\t")[2]
            assert key in AUPHONIC_ROWS.values()
    after = _convert_menu_labels(frame)
    # In place: after Split by Chapters, before Conversion Report, one separator each side.
    start = after.index("Split by Chapters") + 2
    assert after[start - 1] == "-" and after[start].startswith("Process with Auphonic")
    assert after[start + 4] == "-" and after[start + 5] == "Conversion Report..."
    assert frame._settings.auphonic_beta is True
    assert converter_settings.load().auphonic_beta is True  # remembered
    assert "Auphonic is on" in frame.said[-1]
    assert "Auphonic" in frame._converter_purpose("Quill Converter")
    set_auphonic_beta(frame, False)
    assert _convert_menu_labels(frame) == before
    assert _auphonic_rows(frame) == []
    assert "Auphonic is off" in frame.said[-1]


def test_switching_rebuilds_the_window_keys_so_a_hidden_key_stops_answering(frame) -> None:
    """wxMSW builds a bar's keys on attach: a row removed later kept its key.

    Found by pressing the key (2026-12-15), so the switch re-attaches the bar,
    and the bar the window holds afterwards has exactly the rows shown.
    """
    from quill.apps.converter_preferences import set_auphonic_beta

    bar = frame.frame.GetMenuBar()
    attached: list[Any] = []
    real = frame.frame.SetMenuBar

    def recording(new_bar: Any) -> None:
        attached.append(new_bar)
        real(new_bar)

    frame.frame.SetMenuBar = recording
    try:
        set_auphonic_beta(frame, True)
        assert attached == [None, bar]
        set_auphonic_beta(frame, False)
        assert attached == [None, bar, None, bar]
        set_auphonic_beta(frame, False)  # no change, no re-attach
        assert len(attached) == 4
    finally:
        del frame.frame.SetMenuBar
    assert frame.frame.GetMenuBar() is bar and bar.GetFrame() is frame.frame


def _record_destroyed_menu_items(monkeypatch) -> list[int]:
    """Record real native Destroy calls, without touching the deleted C++ peer."""
    destroyed: list[int] = []
    real = wx.MenuItem.Destroy

    def destroy(item: Any) -> None:
        identity = id(item)
        real(item)
        destroyed.append(identity)

    monkeypatch.setattr(wx.MenuItem, "Destroy", destroy)
    return destroyed


def _assert_ids_returned(ids: set[int]) -> None:
    """Reserve real free wx IDs until the retired rows' IDs are available again.

    Holding every acquired reference prevents the allocator from simply
    giving back the same one. Bound the probe by the actual auto-ID range;
    always release every temporary reservation, including on assertion failure.
    """
    assert ids
    available = set()
    taken = []
    ref = None
    quiet = wx.LogNull()
    try:
        for _ in range(wx.ID_AUTO_HIGHEST - wx.ID_AUTO_LOWEST + 1):
            ref = wx.NewIdRef()
            key = int(ref)
            if not wx.ID_AUTO_LOWEST <= key <= wx.ID_AUTO_HIGHEST:
                break
            taken.append(ref)
            if key in ids:
                available.add(key)
                if available == ids:
                    break
        assert available == ids, f"Detached menu IDs still reserved: {sorted(ids - available)}"
    finally:
        taken.clear()
        ref = None
        del quiet


def test_rebuilding_destroys_retired_hidden_rows_and_preserves_new_toggle(
    frame, monkeypatch
) -> None:
    from quill.apps.converter_preferences import set_auphonic_beta

    # Keep Python wrappers alive, record their real native retirement and
    # verify the allocator has their IDs back, rather than relying on SIP's
    # proxy-deleted flag for an inherited wx.Object.Destroy.
    old_rows = frame._auphonic_rows
    retired = [item for _menu, item, _position in old_rows]
    retired_ids = {int(item.GetId()) for item in retired if not item.IsSeparator()}
    assert len(retired_ids) == len(AUPHONIC_ROWS)
    destroyed = _record_destroyed_menu_items(monkeypatch)
    frame._build_menu_bar()
    assert old_rows == []
    assert all(destroyed.count(id(item)) == 1 for item in retired)
    _assert_ids_returned(retired_ids)

    new_rows = [item for _menu, item, _position in frame._auphonic_rows]
    assert len(new_rows) == len(retired)
    assert all(id(item) not in destroyed for item in new_rows)
    set_auphonic_beta(frame, True)
    assert len(_auphonic_rows(frame)) == len(AUPHONIC_ROWS)
    set_auphonic_beta(frame, False)
    assert _auphonic_rows(frame) == []
    assert all(id(item) not in destroyed for item in new_rows)


def test_frame_teardown_destroys_detached_rows(quill_data_dir, monkeypatch, request) -> None:
    from tests.unit.docs._app_menu_bar import real_app_shell

    destroyed = _record_destroyed_menu_items(monkeypatch)
    with real_app_shell(
        monkeypatch, request, "quill.apps.converter", "QuillConverterFrame"
    ) as host:
        old_rows = host._auphonic_rows
        retained = [item for _menu, item, _position in old_rows]
        retired_ids = {int(item.GetId()) for item in retained if not item.IsSeparator()}
        assert len(retired_ids) == len(AUPHONIC_ROWS)
        assert not host._auphonic_shown
    for _ in range(3):
        wx.GetApp().ProcessPendingEvents()
        wx.Yield()
    assert old_rows == []
    assert all(destroyed.count(id(item)) == 1 for item in retained)
    _assert_ids_returned(retired_ids)


def test_preferences_has_the_checkbox_off_with_its_help(frame, monkeypatch) -> None:
    from quill.apps import converter_preferences
    from quill.ui import app_preferences_dialog

    built: dict[str, Any] = {}

    class _Dialog:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            built.update(kwargs)

        def show(self) -> Any:
            values = [box.value for box in built["checkboxes"]]
            values[-1] = True  # the person checks Auphonic (beta) and presses OK
            return (tuple(values), [], [])

    monkeypatch.setattr(app_preferences_dialog, "PreferencesDialog", _Dialog)
    converter_preferences.open_preferences(frame)
    box = built["checkboxes"][-1]
    assert box.name == "&Auphonic (beta)" and box.value is False
    assert box.key == "converter.auphonic_beta"
    assert "Off unless you check it" in box.help_text and "kept" in box.help_text
    assert frame._settings.auphonic_beta is True
    assert len(_auphonic_rows(frame)) == len(AUPHONIC_ROWS)


def test_the_setting_is_findable_in_preferences() -> None:
    from quill.core.app_settings_index import CONVERTER_SETTINGS

    entry = next(e for e in CONVERTER_SETTINGS if e.key == "converter.auphonic_beta")
    assert entry.label == "Auphonic (beta)" and "auphonic" in entry.aliases


# -- turning it off deletes nothing -------------------------------------------------- #


def test_switching_off_and_on_keeps_token_history_and_waiting_work(frame, monkeypatch) -> None:
    from quill.apps import converter_auphonic_history
    from quill.apps.converter_preferences import set_auphonic_beta
    from quill.core.publish.auphonic_history import history_path
    from quill.core.publish.auphonic_plan import pending_path
    from quill.platform.windows import credential_manager

    def never(*_a: Any, **_k: Any) -> None:
        raise AssertionError("the Auphonic token was touched")

    monkeypatch.setattr(converter_auphonic_history, "forget_token", never)
    monkeypatch.setattr(credential_manager, "delete_generic_credential", never, raising=False)
    monkeypatch.setattr(credential_manager, "save_generic_credential", never, raising=False)
    history, pending = history_path(), pending_path()
    history.parent.mkdir(parents=True, exist_ok=True)
    history.write_text(json.dumps({"schema": 1, "entries": [{"uuid": "H1"}]}), encoding="utf-8")
    pending.write_text(json.dumps({"schema": 1, "pending": [{"uuid": "P1"}]}), encoding="utf-8")
    kept = (history.read_bytes(), pending.read_bytes())
    set_auphonic_beta(frame, True)
    set_auphonic_beta(frame, False)
    set_auphonic_beta(frame, True)
    set_auphonic_beta(frame, False)
    assert (history.read_bytes(), pending.read_bytes()) == kept


# -- migration: decided once, from what is on this computer --------------------------- #


def _stored(tmp_path: Path) -> dict[str, Any]:
    raw = json.loads(converter_settings.settings_path(tmp_path).read_text(encoding="utf-8"))
    assert isinstance(raw, dict)
    return raw


def test_a_new_user_starts_off_and_the_answer_is_kept(tmp_path: Path) -> None:
    assert converter_settings.load(tmp_path).auphonic_beta is False
    assert _stored(tmp_path)["auphonic_beta"] is False


def test_an_older_file_without_auphonic_use_starts_off(tmp_path: Path) -> None:
    converter_settings.settings_path(tmp_path).write_text(
        json.dumps({"schema": 1, "fmt": "wav", "auphonic_mode": "separate"}), encoding="utf-8"
    )
    loaded = converter_settings.load(tmp_path)
    assert loaded.auphonic_beta is False and loaded.fmt == "wav"


@pytest.mark.parametrize("signal", ["history", "pending", "remembered choices", "stored token"])
def test_somebody_who_used_auphonic_starts_on(tmp_path: Path, monkeypatch, signal: str) -> None:
    from quill.core.publish.auphonic_history import history_path
    from quill.core.publish.auphonic_plan import pending_path

    settings = {"schema": 1, "fmt": "mp3"}
    if signal == "history":
        path = history_path(tmp_path)
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"entries": [{"uuid": "H1"}]}), encoding="utf-8")
    elif signal == "pending":
        path = pending_path(tmp_path)
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"pending": [{"uuid": "P1"}]}), encoding="utf-8")
    elif signal == "remembered choices":
        settings["auphonic_preset"] = "preset-uuid"
    else:
        monkeypatch.setattr(converter_settings, "auphonic_token_stored", lambda: True)
    converter_settings.settings_path(tmp_path).write_text(json.dumps(settings), encoding="utf-8")
    assert converter_settings.load(tmp_path).auphonic_beta is True
    assert _stored(tmp_path)["auphonic_beta"] is True  # decided once, not every launch


def test_a_choice_already_made_is_never_decided_again(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(converter_settings, "auphonic_token_stored", lambda: True)
    path = converter_settings.settings_path(tmp_path)
    path.write_text(json.dumps({"schema": 1, "auphonic_beta": False}), encoding="utf-8")
    assert converter_settings.load(tmp_path).auphonic_beta is False
    path.write_text(json.dumps({"schema": 1, "auphonic_beta": True}), encoding="utf-8")
    monkeypatch.setattr(converter_settings, "auphonic_token_stored", lambda: False)
    assert converter_settings.load(tmp_path).auphonic_beta is True


def test_the_token_signal_reads_the_family_credential_and_never_raises(monkeypatch) -> None:
    from quill.core.publish.auphonic import CREDENTIAL_TARGET
    from quill.platform.windows import credential_manager

    asked: list[str] = []

    class _Stored:
        secret = " token "

    def load(target: str) -> Any:
        asked.append(target)
        return _Stored()

    monkeypatch.setattr(credential_manager, "load_generic_credential", load)
    assert _REAL_TOKEN_STORED() is True and asked == [CREDENTIAL_TARGET]

    def broken(_target: str) -> Any:
        raise OSError("no store")

    monkeypatch.setattr(credential_manager, "load_generic_credential", broken)
    assert _REAL_TOKEN_STORED() is False


def test_defaults_are_off() -> None:
    assert ConverterSettings().auphonic_beta is False
    assert ConverterSettings.from_json({"auphonic_beta": True}).auphonic_beta is True
