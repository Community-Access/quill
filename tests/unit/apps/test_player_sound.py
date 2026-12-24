"""QUILL Player's sound effects round (winamp.md part 4), through the real window.

The keys are pressed as the frame's key hook sees them and speech is caught one
level below ``_announce``, as in :mod:`tests.unit.apps.test_player_listening`.
A fake engine that takes filters stands in for libmpv; without
``set_audio_filters`` the panel is the Windows Media engine, which cannot.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.unit.apps.test_player_deck_home import _FakeEngine, _key, _playing, player

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")

__all__ = ["player"]


class _MpvLike(_FakeEngine):
    def __init__(self) -> None:
        super().__init__()
        self.chains: list[str] = []
        self.replaygain: list[str] = []

    def set_audio_filters(self, chain: str) -> None:
        self.chains.append(chain)

    def set_replaygain(self, mode: str) -> None:
        self.replaygain.append(mode)


def _mpv(app: Any) -> _MpvLike:
    _playing(app)
    engine = _MpvLike()
    app._player._engine = engine
    return engine


def test_shift_n_turns_night_mode_on_and_off_and_says_which(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _mpv(player)
    _key(player, ord("N"), player._deck, monkeypatch, shift=True)
    assert player.spoken[-1] == "Night mode on"
    assert "acompressor=threshold=-40dB" in engine.chains[-1]
    assert engine.chains[-1].startswith("lavfi=[") and "alimiter=" in engine.chains[-1]
    _key(player, ord("N"), player._deck, monkeypatch, shift=True)
    assert player.spoken[-1] == "Night mode off"
    assert engine.chains[-1] == ""


def test_alt_shift_0_sets_every_effect_aside_and_keeps_them(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _mpv(player)
    panel = player._effects_panel
    panel._low_cut.SetSelection(2)
    panel._fire()
    assert "highpass=f=120" in engine.chains[-1]
    _key(player, ord("0"), player._deck, monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "Effects off"
    assert engine.chains[-1] == ""
    assert panel.effects().low_cut == "strong"  # the setting is kept
    _key(player, ord("0"), player._deck, monkeypatch, shift=True, alt=True)
    assert player.spoken[-1] == "Effects on"
    assert "highpass=f=120" in engine.chains[-1]


def test_the_sound_keys_answer_to_the_what_the_keys_say_switches(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.unit.apps.test_player_deck_home import _set

    _mpv(player)
    _set("media_say_night", "off")
    _set("media_say_effects", "off")
    before = list(player.spoken)
    _key(player, ord("N"), player._deck, monkeypatch, shift=True)
    _key(player, ord("0"), player._deck, monkeypatch, shift=True, alt=True)
    assert player.spoken == before
    assert player._effects_panel.effects().night_mode


def test_on_windows_media_the_keys_say_the_effect_is_not_heard(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _playing(player)  # an engine without set_audio_filters
    _key(player, ord("N"), player._deck, monkeypatch, shift=True)
    assert player.spoken[-1].startswith("Night mode on. It needs the libmpv playback engine")


def test_choosing_an_effect_on_windows_media_names_what_is_not_heard(player: Any) -> None:
    _playing(player)
    player._dsp_refusal_said = False
    player._sound_refused = frozenset()
    panel = player._effects_panel
    panel._swap.SetValue(True)
    panel._fire()
    assert player.spoken[-1] == (
        "Audio effects need the libmpv engine. Left and right swapped is not heard without it."
    )
    before = list(player.spoken)
    panel._fire()  # the same again is not said twice
    assert player.spoken == before


def test_ctrl_shift_e_names_every_effect_in_the_order_applied(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mpv(player)
    panel = player._effects_panel
    panel._voice.SetValue(True)
    panel._pitch.SetValue(2)
    panel._fire()
    _key(player, ord("E"), player._deck, monkeypatch, ctrl=True, shift=True)
    said = player.spoken[-1]
    assert said.startswith("Equalizer, preset ")
    assert "In the order they are applied: Voice clarity, Pitch up 2 semitones, Limiter." in said


def test_even_loudness_sets_replaygain_or_measures_an_untagged_file(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.media.audio_facts as facts

    engine = _mpv(player)
    monkeypatch.setattr(facts, "has_replaygain_tags", lambda _p: True)
    player._replaygain_cache = ("", True)
    player._effects_panel._loudness.SetSelection(1)  # ReplayGain, track
    player._effects_panel._fire()
    assert engine.replaygain[-1] == "track" and "loudnorm" not in engine.chains[-1]
    monkeypatch.setattr(facts, "has_replaygain_tags", lambda _p: False)
    player._replaygain_cache = ("", True)
    player._effects_panel._fire()
    assert engine.replaygain[-1] == "no" and "loudnorm=" in engine.chains[-1]


def test_the_stereo_width_sits_beside_mono_and_reads_as_words(player: Any) -> None:
    engine = _mpv(player)
    width = player._dsp_panel._width
    width.SetValue(0)
    player._dsp_panel._fire()
    assert "extrastereo=m=0" in engine.chains[-1]
    assert player._dsp_panel.width() == 0


def test_the_effects_are_kept_for_next_time(player: Any) -> None:
    from quill.apps.player_transport import deck_pref

    _mpv(player)
    panel = player._effects_panel
    panel._bass.SetSelection(1)
    panel._fire()
    assert '"bass": "light"' in deck_pref("media_sound_effects")
    panel.set_effects(panel.effects().__class__(), keep_bypass=False)
    player._restore_balance()
    assert panel.effects().bass == "light"


def test_a_remembered_book_loads_and_says_so_only_when_it_loads(
    player: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.media.sound_effects import SoundEffects
    from quill.core.media.sound_memory import SoundSetup, item_scopes

    _mpv(player)
    book = tmp_path / "Dune.m4b"
    player._book_path, player._book_key = book, str(book)
    memory = player._sound_memory()
    memory.remember(
        item_scopes(str(book), str(book))[0][1], SoundSetup(effects=SoundEffects(pitch=-2))
    )
    player._sound_item_changed()
    assert player.spoken[-1] == "Your sound settings for this book loaded."
    assert player._effects_panel.effects().pitch == -2
    before = list(player.spoken)
    other = tmp_path / "elsewhere" / "Other.mp3"
    player._book_path, player._book_key = other, str(other)
    player._sound_item_changed()  # nothing remembered: the usual sound, silently
    assert player.spoken == before
    assert player._effects_panel.effects().pitch == 0


def test_remember_for_this_book_is_offered_and_kept(
    player: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mpv(player)
    book = tmp_path / "Dune.m4b"
    player._book_path, player._book_key = book, str(book)
    seen: list[list[str]] = []

    def answer(dialog: Any, _title: str) -> int:
        seen.append([dialog.GetStringSelection()])
        dialog.SetSelection(0)
        return wx.ID_OK

    monkeypatch.setattr(player, "_show_modal_dialog", answer)
    player._effects_panel._night.SetValue(True)
    player._effects_panel._fire()
    player._on_remember_sound()
    assert player.spoken[-1] == "Remembered for this book."
    found = player._sound_memory().remembered(player._sound_scopes())
    assert found is not None and found[0] == "book" and found[2].effects.night_mode


def test_sound_presets_save_and_load_under_your_own_name(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mpv(player)
    answers = iter([(0, None), ("name", "Late Night"), (1, None)])

    def answer(dialog: Any, _title: str) -> int:
        kind, value = next(answers)
        if kind == "name":
            dialog.SetValue(value)
        else:
            dialog.SetSelection(kind)
        return wx.ID_OK

    monkeypatch.setattr(player, "_show_modal_dialog", answer)
    player._effects_panel._compressor.SetSelection(3)
    player._effects_panel._fire()
    player._on_sound_presets()  # Save...
    assert player.spoken[-1] == "Late Night saved."
    player._effects_panel._compressor.SetSelection(0)
    player._effects_panel._fire()
    player._on_sound_presets()  # Load Late Night
    assert player.spoken[-1] == "Late Night loaded."
    assert player._effects_panel.effects().compressor == "strong"


def test_the_sound_effects_menu_shows_every_key(player: Any) -> None:
    from tests.unit.apps.test_player_listening import _menu_labels

    labels = _menu_labels(player)
    for label in (
        "&Night Mode On or Off\tShift+N",
        "Effects &Off, to Compare\tAlt+Shift+0",
        "&Remember Sound for This Item...\tCtrl+Alt+Shift+E",
        "Sound &Presets...\tCtrl+Alt+Shift+P",
        "Restore Sound &Defaults\tCtrl+Alt+Shift+0",
    ):
        assert label in labels


def test_the_advanced_page_shows_the_chain_playing_now(player: Any) -> None:
    _mpv(player)
    player._effects_panel._deesser.SetSelection(1)
    player._effects_panel._fire()
    text = player._advanced_panel._text.GetValue()
    assert "1. deesser=i=0.3:m=0.5:f=0.5" in text
    assert "What each step means:" in text


# -- Restore Sound Defaults (owner, 2026-12-24) ------------------------------------


def test_restore_defaults_flattens_the_equalizer_and_turns_every_effect_off(
    player: Any,
) -> None:
    from quill.core.media.sound_effects import SoundEffects

    engine = _mpv(player)
    dsp, fx_panel = player._dsp_panel, player._effects_panel
    dsp._preset.SetSelection(2)
    dsp._on_preset(None)
    dsp._band_sliders[0].SetValue(9)
    dsp._boost.SetSelection(2)
    dsp._normalize.SetValue(True)
    dsp._balance.SetValue(-40)
    dsp._mono.SetValue(True)
    dsp._width.SetValue(150)
    fx_panel._night.SetValue(True)
    fx_panel._bypass.SetValue(True)  # Effects off, to compare
    fx_panel._fire()
    player._on_restore_sound_defaults()
    assert player.spoken[-1] == "Sound settings restored to defaults."
    assert [s.GetValue() for s in dsp._band_sliders] == [0] * len(dsp._band_sliders)
    assert dsp._preset.GetSelection() == 0 and dsp._boost.GetSelection() == 0
    assert not dsp._normalize.GetValue() and dsp.width() == 100
    assert fx_panel.effects() == SoundEffects()  # Effects off is cleared too
    assert dsp.balance() == -40 and dsp.mono()  # the listener's, kept
    assert "equalizer" not in engine.chains[-1] and "acompressor" not in engine.chains[-1]


def test_restore_defaults_keeps_what_is_remembered_and_says_so(player: Any, tmp_path: Path) -> None:
    from quill.core.media.sound_effects import SoundEffects
    from quill.core.media.sound_memory import SoundSetup, item_scopes

    _mpv(player)
    book = tmp_path / "Dune.m4b"
    player._book_path, player._book_key = book, str(book)
    memory = player._sound_memory()
    memory.remember(
        item_scopes(str(book), str(book))[0][1], SoundSetup(effects=SoundEffects(pitch=-2))
    )
    player._sound_item_changed()
    player._on_restore_sound_defaults()
    assert player.spoken[-1] == (
        "Sound settings restored to defaults. "
        "What is remembered for this book is kept for next time."
    )
    assert player._effects_panel.effects().pitch == 0
    found = player._sound_memory().remembered(player._sound_scopes())
    assert found is not None and found[2].effects.pitch == -2


def test_the_audio_page_has_a_restore_defaults_button(player: Any) -> None:
    buttons = [
        child
        for child in player._dsp_panel.GetChildren()
        if isinstance(child, wx.Button) and child.GetLabel() == "Restore Defaults"
    ]
    assert len(buttons) == 1 and buttons[0].GetHelpText().startswith("Restore Defaults:")


def test_ctrl_alt_shift_0_is_left_to_the_menu() -> None:
    from quill.ui.radio.winamp_keys import resolve_player_action

    for on_deck in (False, True):
        assert resolve_player_action("0", ctrl=True, shift=True, alt=True, on_deck=on_deck) is None
