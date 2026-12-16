"""Player's real playlist, chain, menu and engine transition paths with isolated controls."""

from __future__ import annotations

from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.core.media.player_effects import EFFECTS, PRESETS, Chain, Effect
from quill.core.media.player_library import PlayerLibrary
from quill.core.media.player_playlist import track_item
from quill.core.media.player_sound import SoundChoice
from quill.core.media.playlist_files import playlist_file_text
from quill.ui.media import player_effects_dialog as editor
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_resume_policy import _book, _loaded
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening


@pytest.fixture
def music(listening, quill_data_dir):
    path = _book(quill_data_dir, "A.mp3")
    assert listening._open_launch_arguments([str(path)])
    _loaded(listening, 20_000)
    return listening


def test_scopes_store_presets_restore_and_report_source(music, quill_data_dir):
    host = music
    path = host._sound_path()
    session = Chain((Effect("width"), Effect("room")), "Practice")
    assert host._commit_effects(path, "everything", PRESETS["Late night"], {})
    assert host._commit_effects(path, "folder", PRESETS["Headphones"], {})
    assert host._commit_effects(path, "playlist", session, {"Practice": session})
    host._preset_for_item(PRESETS["One ear"])
    info = host._file_info_text()
    assert "One ear" in info and "(item)" in info
    assert "One ear" in host._row_status(0, path)
    saved = PlayerLibrary(quill_data_dir)
    assert saved.sound.presets["Practice"] == session
    assert saved.current.sound.effects == session
    assert saved.sound.resolve(path, saved.current.sound).effects == PRESETS["One ear"]
    for scope, source, chain in [
        ("item", "playlist", session),
        ("playlist", "folder", PRESETS["Headphones"]),
        ("folder", "everything", PRESETS["Late night"]),
        ("everything", "", Chain()),
    ]:
        assert host._commit_effects(path, scope, None, {})
        assert host._live_chain == chain and host._chain_source == source
    assert host._player._engine._af_chain == ""


def test_playlist_file_open_reaches_load_and_keeps_effects_until_playlist_changes(
    listening, quill_data_dir
):
    src = _book(quill_data_dir, "A.mp3")
    playlist, text = playlist_file_text(
        [track_item(src)],
        quill_data_dir / "mix.m3u8",
        choice=SoundChoice(effects=PRESETS["One ear"]),
    )
    playlist.write_text(text, encoding="utf8")
    assert listening._open_launch_arguments([str(playlist)])
    _loaded(listening, 40_000)
    assert "pan=mono" in listening._player._engine._af_chain
    assert listening._chain_source == "playlist"
    assert listening._open_launch_arguments([str(src)])
    _loaded(listening, 40_000)
    assert listening._player._engine._af_chain == ""


def test_failed_apply_rolls_back_and_crossfeed_can_fall_back(music):
    engine = music._player._engine
    path = music._sound_path()
    music._preset_for_item(PRESETS["One ear"])
    original = engine._af_chain
    engine._mpv.set_str.side_effect = [-2, 0]
    assert not music._commit_effects(path, "item", PRESETS["Late night"], {})
    assert engine._af_chain == original
    assert music._row_sound(path).effects == PRESETS["One ear"]
    engine._mpv.set_str.side_effect = [-2, 0]
    assert music._commit_effects(path, "item", PRESETS["Headphones"], {})
    assert "crossfeed=strength" in engine._af_chain
    assert "bs2b=" not in engine._af_chain


def test_alt_g_cancel_after_preview_and_auto_advance_restores_new_track(
    music, monkeypatch, quill_data_dir
):
    host = music
    song = _book(quill_data_dir, "B.mp3")
    host._sound_state.put(str(song), "item", SoundChoice(effects=PRESETS["One ear"]))
    dialog = MagicMock()
    fake = MagicMock()
    fake.return_value.__enter__.return_value = dialog
    monkeypatch.setattr(editor, "PlayerEffectsDialog", fake)

    def cancel(window, title):
        assert window is dialog and title == "Player Effects"
        assert host._apply_chain(PRESETS["Headphones"], 0)
        assert host._open_launch_arguments([str(song)])
        _loaded(host, 80_000)
        return wx.ID_CANCEL

    host._show_modal_dialog = cancel
    host._on_toggle_effects()
    dialog.stop_preview.assert_called()
    assert "pan=mono" in host._player._engine._af_chain
    assert host._live_chain == PRESETS["One ear"]


def test_keyboard_list_moves_keep_focus_and_only_last_preview_announces(music, monkeypatch):
    dialog = editor.PlayerEffectsDialog.__new__(editor.PlayerEffectsDialog)
    dialog._host = music
    dialog._path = music._sound_path()
    dialog.chain = Chain()
    dialog._last_summary = ""
    dialog._preview = None
    dialog._presets = PRESETS
    for attr in ("_list", "_effect", "_preset", "_up", "_down", "_remove", "_options"):
        setattr(dialog, attr, Mock())
    calls = []

    def later(delay, cb):
        assert delay == 220
        handle = Mock()
        calls.append((handle, cb))
        return handle

    monkeypatch.setattr(wx, "CallLater", later)
    for key in ("speech", "width", "room"):
        dialog._effect.GetSelection.return_value = tuple(EFFECTS).index(key)
        dialog._add(None)
    dialog._list.GetSelection.return_value = 2
    dialog._move(-1)
    assert [r.key for r in dialog.chain.rows] == ["speech", "room", "width"]
    dialog._list.SetSelection.assert_called_with(1)
    dialog._list.SetFocus.assert_called()
    for handle, _cb in calls[:-1]:
        handle.Stop.assert_called_once()
    calls[-1][1]()
    dialog._audition()
    assert music.said.count("Effects: 3 on.") == 1
    dialog._list.GetSelection.return_value = 1
    key = Mock()
    key.GetKeyCode.return_value = wx.WXK_DELETE
    dialog._key(key)
    assert [r.key for r in dialog.chain.rows] == ["speech", "width"]
    dialog.stop_preview()
    calls[-1][0].Stop.assert_called_once()


def test_fallback_explains_no_effects_and_rejects_invalid_scope(music, monkeypatch):
    monkeypatch.setattr(music._player, "supports_dsp", lambda: False)
    music._on_toggle_effects()
    assert "libmpv" in music.said[-1]
    assert music._effect_scope_error("https://example.org/one", "folder")
    assert music._effect_scope_error("x", "playlist")
    assert music._effect_scope_error("", "item")
