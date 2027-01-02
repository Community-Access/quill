"""QUILL Player's sound effects: the Effects and Advanced pages, and what they do.

The sound effects round (winamp.md part 4). The chain itself is pure
(:func:`quill.core.media.dsp.build_audio_filters`, with every effect in
:mod:`quill.core.media.sound_effects`); this mixin is the Player's half:

* the **Effects** page (:class:`quill.ui.media.sound_effects_panel.SoundEffectsPanel`)
  and the **Advanced** page that shows the numbers behind its words;
* one place the whole chain is applied (:meth:`_apply_sound`), with
  ReplayGain set on the engine and the effects kept for next time;
* **Shift+N** and **Alt+Shift+0**, the family's sound keys
  (:mod:`quill.ui.media.family_sound`), answered from the Effects page;
* **remembered sound per item** (Ctrl+Alt+Shift+E), loaded when the book, show
  or folder opens, and said only when one actually loads;
* **sound presets** (Ctrl+Alt+Shift+P), the whole setup under your own name;
* **Restore Sound Defaults** (Ctrl+Alt+Shift+0, and a button on the Audio
  page), the equalizer flat and every effect off in one step;
* Ctrl+Shift+E's summary, which now names every effect in the order applied.

On the Windows Media engine nothing here can be heard, and the Player says so
in words, naming what is not heard, rather than doing nothing silently.
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

from quill.core.media import sound_effects as fx
from quill.core.media.dsp import DspSettings, build_audio_filters, effects_in_order
from quill.core.media.sound_effects import SoundEffects
from quill.core.media.sound_memory import FILE_NAME, SoundMemory, SoundSetup, item_scopes
from quill.ui.media.family_sound import effects_words, night_words

__all__ = ["PlayerSoundMixin"]

_NEEDS_ENGINE = "It needs the libmpv playback engine, so it is not heard yet."


class PlayerSoundMixin:
    """The Effects page, the whole chain, per-item memory and presets."""

    frame: Any
    _announce: Any
    _player: Any
    _dsp_panel: Any

    #: The remembered key whose setup is loaded now, or None for your usual one.
    _sound_loaded_key: str | None = None
    #: Your usual setup, kept while a remembered one is loaded.
    _sound_usual: SoundSetup | None = None
    #: Names already said to be unheard on the Windows Media engine.
    _sound_refused: frozenset[str] = frozenset()
    _replaygain_cache: tuple[str, bool] = ("", True)

    # -- the pages ------------------------------------------------------------

    def _build_effects_pages(self, notebook: Any) -> None:
        from quill.ui.media.sound_effects_panel import SoundEffectsPanel

        self._effects_panel = SoundEffectsPanel(
            notebook,
            on_change=self._apply_sound,
            on_remember=self._on_remember_sound,
            on_presets=self._on_sound_presets,
        )
        notebook.AddPage(self._effects_panel, "Effects")
        self._advanced_panel = None
        self._advanced_pending = ([], True)
        if getattr(self, "_classic_start_requested", False):
            import wx

            self._advanced_placeholder = wx.Panel(notebook)
            notebook.AddPage(self._advanced_placeholder, "Advanced")
        else:
            from quill.ui.media.sound_advanced_panel import SoundAdvancedPanel

            self._advanced_panel = SoundAdvancedPanel(notebook)
            notebook.AddPage(self._advanced_panel, "Advanced")

    def _ensure_advanced_page(self) -> None:
        if self._advanced_panel is not None:
            return
        import wx

        from quill.ui.media.sound_advanced_panel import SoundAdvancedPanel

        parent = getattr(self, "_advanced_placeholder", None)
        if parent is None:
            return
        self._advanced_panel = SoundAdvancedPanel(parent)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(self._advanced_panel, 1, wx.EXPAND)
        parent.SetSizer(root)
        filters, engine_ok = self._advanced_pending
        self._advanced_panel.show(filters, engine_ok=engine_ok)
        parent.Layout()

    # -- the chain --------------------------------------------------------------

    def _apply_dsp(self, _settings: DspSettings) -> None:
        """The Audio page changed: apply the whole chain, the effects with it."""
        self._apply_sound()

    def _sound_settings(self) -> DspSettings:
        dsp = self._dsp_panel.settings()
        panel = getattr(self, "_effects_panel", None)
        effects = panel.effects() if panel is not None else SoundEffects()
        return replace(dsp, effects=replace(effects, width=self._dsp_panel.width()))

    def _apply_sound(self) -> None:
        """Silent when it works: a control's new value is the reader's to say
        (GATE-13). On the engine that cannot apply effects, what is not heard
        is said, once per effect (owner, 2026-12-23; winamp.md part 4)."""
        settings = self._sound_settings()
        self._remember_balance(settings)  # type: ignore[attr-defined]
        if self._sound_loaded_key is None:
            self._keep_effects(settings.effects)
        tags = self._replaygain_tags()
        filters = build_audio_filters(settings, has_replaygain_tags=tags)
        applied = bool(self._player.apply_audio_filters(filters))
        setter = getattr(getattr(self._player, "_engine", None), "set_replaygain", None)
        if applied and callable(setter):
            setter(fx.replaygain_option(settings.effects, has_tags=tags))
        self._advanced_pending = (filters, applied)
        advanced = getattr(self, "_advanced_panel", None)
        if advanced is not None:
            advanced.show(filters, engine_ok=applied)
        if not applied:
            self._refuse_effects(settings)

    def _sound_engine_ok(self) -> bool:
        supports = getattr(self._player, "supports_dsp", None)
        return bool(supports()) if callable(supports) else False

    def _refuse_effects(self, settings: DspSettings) -> None:
        names = effects_in_order(settings)
        if settings.balance or settings.mono:
            names.append("Balance and Mono")
        first = not getattr(self, "_dsp_refusal_said", False)
        fresh = [name for name in names if name not in self._sound_refused]
        if not first and not fresh:
            return
        self._dsp_refusal_said = True
        self._sound_refused = self._sound_refused | frozenset(fresh)
        said = "Audio effects need the libmpv engine."
        if fresh:
            verb = "is" if len(fresh) == 1 else "are"
            said += f" {', '.join(fresh)} {verb} not heard without it."
        self._announce(said)

    def _replaygain_tags(self) -> bool:
        path = str(getattr(self, "_book_path", "") or "")
        if self._replaygain_cache[0] != path:
            from quill.core.media.audio_facts import has_replaygain_tags

            self._replaygain_cache = (path, has_replaygain_tags(path) if path else False)
        return self._replaygain_cache[1]

    # -- kept for next time --------------------------------------------------

    def _keep_effects(self, effects: SoundEffects) -> None:
        from quill.apps.player_transport import save_deck_pref
        from quill.core.media.deck_settings import SOUND_EFFECTS_KEY

        try:
            save_deck_pref(SOUND_EFFECTS_KEY, json.dumps(effects.to_dict(), sort_keys=True))
        except Exception:  # noqa: BLE001 - not remembering is no reason to stop
            return

    def _restore_balance(self) -> None:
        """At start: the balance and Mono, then every effect you left, silently."""
        super()._restore_balance()  # type: ignore[misc]
        from quill.apps.player_transport import deck_pref
        from quill.core.media.deck_settings import SOUND_EFFECTS_KEY

        try:
            effects = SoundEffects.from_dict(json.loads(deck_pref(SOUND_EFFECTS_KEY) or "{}"))
        except ValueError:
            effects = SoundEffects()
        panel = getattr(self, "_effects_panel", None)
        if panel is None or effects == SoundEffects():
            return
        panel.set_effects(effects, keep_bypass=False)
        self._dsp_panel.show_setup(self._dsp_panel.setup(), effects.width)
        self._apply_sound()

    # -- the family's sound keys, from the Effects page -----------------------

    def _family_night_mode(self) -> None:
        """Shift+N: Night mode on or off, from anywhere in the window."""
        panel = getattr(self, "_effects_panel", None)
        if panel is None:
            return
        said = night_words(panel.toggle_night())
        if self._sound_engine_ok():
            self._say("night", said)  # type: ignore[attr-defined]
        else:  # always said: it is the only sign the key did not work
            self._announce(f"{said}. {_NEEDS_ENGINE}")

    def _family_effects_off(self) -> None:
        """Alt+Shift+0: every effect set aside to compare, or back on."""
        panel = getattr(self, "_effects_panel", None)
        if panel is None:
            return
        said = effects_words(panel.toggle_bypass())
        if self._sound_engine_ok():
            self._say("effects", said)  # type: ignore[attr-defined]
        else:
            self._announce(f"{said}. {_NEEDS_ENGINE}")

    # -- Ctrl+Shift+E -----------------------------------------------------------

    def _say_eq_summary(self) -> None:
        """The preset, every band and the balance, then every effect in order."""
        settings = self._sound_settings()
        said = self._dsp_panel.summary()
        if settings.effects.bypass:
            said += " Effects are off, to compare; Alt+Shift+0 turns them back on."
        else:
            names = effects_in_order(settings)
            said += (
                f" In the order they are applied: {', '.join(names)}."
                if names
                else " No effects are on."
            )
        if not self._sound_engine_ok():
            said += " None of it is heard: audio effects need the libmpv engine."
        self._announce(said)

    # -- remembered per item -----------------------------------------------------

    def _sound_memory(self) -> SoundMemory:
        from quill.core.paths import app_data_dir

        return SoundMemory(app_data_dir() / FILE_NAME)

    def _sound_scopes(self) -> list[tuple[str, str]]:
        key = str(getattr(self, "_book_key", "") or "")
        path = str(getattr(self, "_book_path", "") or "")
        if self._classic_sound_context() and not getattr(self, "_whole_book", False):
            # Ordinary local playlist tracks have their own association even
            # when the original book key or displayed title is shared.
            from quill.core.media.player_playlist import item_path

            playlist = getattr(self, "_playlist", [])
            row = getattr(self, "_playlist_index", -1)
            target = item_path(playlist[row]) if 0 <= row < len(playlist) else ""
            if target and "://" in target:
                key = path = target
            elif path and "://" not in path:
                key = path
        return item_scopes(key, path)

    def _current_setup(self) -> SoundSetup:
        effects = replace(self._effects_panel.effects(), width=self._dsp_panel.width())
        return replace(self._dsp_panel.setup(), effects=replace(effects, bypass=False))

    def _show_setup(self, setup: SoundSetup) -> None:
        self._dsp_panel.show_setup(setup, setup.effects.width)
        self._effects_panel.set_effects(setup.effects)

    def _on_title_changed(self, title: str) -> None:
        """What is playing changed: load its remembered sound, if it has one."""
        super()._on_title_changed(title)  # type: ignore[misc]
        try:
            self._sound_item_changed()
        except Exception:  # noqa: BLE001 - a sound memory must never stop playback
            return

    def _classic_sound_context(self) -> bool:
        return bool(
            getattr(self, "_classic_active", False)
            or getattr(self, "_classic_start_requested", False)
        )

    def _sound_auto_allowed(self) -> bool:
        """Whether saved sound loads by itself: always, unless A turned it off in Classic."""
        if not self._classic_sound_context():
            return True
        from quill.apps.player_transport import deck_pref

        value = getattr(self, "_classic_auto_sound_session", None)
        return value if isinstance(value, bool) else deck_pref("classic_auto_sound") != "off"

    def _classic_toggle_auto_presets(self) -> None:
        """A, in Classic: stop saved sound loading by itself, or start it again."""
        from quill.apps.player_transport import save_deck_pref

        enabled = not self._sound_auto_allowed()
        self._classic_auto_sound_session = enabled
        save_deck_pref("classic_auto_sound", "on" if enabled else "off")
        if enabled:
            try:
                self._sound_item_changed()
            except Exception:  # noqa: BLE001 - invalid stored sound must not stop playback
                self._announce("Automatic sound is on, but the saved setup could not be loaded.")
                return
        self._announce(
            "Automatic remembered sound " + ("on." if enabled else "off; current sound unchanged.")
        )

    def _sound_item_changed(self) -> None:
        """Load the setup remembered for this item, saying so only when one loads;
        an item with none brings your usual setup back, silently."""
        if getattr(self, "_effects_panel", None) is None:
            return
        self._replaygain_cache = ("", True)  # a new file: read its tags again
        found = (
            self._sound_memory().remembered(self._sound_scopes())
            if self._sound_auto_allowed()
            else None
        )
        if found is None:
            usual, self._sound_usual = self._sound_usual, None
            if self._sound_loaded_key is not None and usual is not None:
                self._sound_loaded_key = None
                self._show_setup(usual)
                self._apply_sound()
            self._sound_loaded_key = None
            return
        scope, key, setup = found
        if key == self._sound_loaded_key:
            return
        if self._sound_loaded_key is None:
            self._sound_usual = self._current_setup()
        self._sound_loaded_key = key
        self._show_setup(setup)
        self._apply_sound()
        self._say("sound_loaded", f"Your sound settings for this {scope} loaded.")  # type: ignore[attr-defined]

    def _on_remember_sound(self) -> None:
        """Ctrl+Alt+Shift+E: remember the sound for this book, show or folder."""
        import wx

        scopes = self._sound_scopes()
        if not scopes:
            self._announce("Open a book, a show or a folder first.")
            return
        memory = self._sound_memory()
        rows: list[tuple[str, str, str]] = []  # (label, what, key)
        for scope, key in scopes:
            rows.append((f"Remember for this {scope}", "remember", key))
        for scope, key in scopes:
            if memory.remembered([(scope, key)]) is not None:
                rows.append((f"Forget what is remembered for this {scope}", "forget", key))
        dialog = wx.SingleChoiceDialog(
            self.frame,
            "Keep the whole sound setup -- the equalizer, Volume boost and every "
            "effect -- for what is playing, and load it whenever it opens again:",
            "Remember Sound Settings",
            [label for label, _what, _key in rows],
        )
        try:
            if self._show_modal_dialog(dialog, "Remember Sound Settings") != wx.ID_OK:  # type: ignore[attr-defined]
                return
            label, what, key = rows[max(0, dialog.GetSelection())]
        finally:
            dialog.Destroy()
        scope = label.rsplit(" ", 1)[-1]
        if what == "forget":
            memory.forget(key)
            if key == self._sound_loaded_key:
                self._sound_loaded_key, self._sound_usual = None, None
            self._announce(f"Forgotten. This {scope} now plays with your usual sound.")
            return
        if self._sound_loaded_key is None:
            self._sound_usual = self._current_setup()
        memory.remember(key, self._current_setup())
        if self._sound_auto_allowed():
            self._sound_loaded_key = key
        self._announce(f"Remembered for this {scope}.")

    # -- back to the defaults -----------------------------------------------------

    def _on_restore_sound_defaults(self) -> None:
        """Ctrl+Alt+Shift+0, or Restore Defaults on the Audio page: the equalizer
        flat, Volume boost, Normalize, Skip silence and every effect off.

        Volume, Balance and Mono are the listener's and stay (as with a preset).
        Nothing is asked: what is remembered for an item and the named presets
        live in their own file, which this never writes, so nothing is lost --
        and the sentence says so when a remembered setup was the one playing.
        """
        if getattr(self, "_effects_panel", None) is None:
            return
        defaults = SoundSetup()
        self._dsp_panel.show_setup(defaults, defaults.effects.width)
        self._effects_panel.set_effects(defaults.effects, keep_bypass=False)  # Effects off too
        self._apply_sound()
        said = "Sound settings restored to defaults."
        if self._sound_loaded_key is not None:
            scope = next(
                (s for s, key in self._sound_scopes() if key == self._sound_loaded_key), "item"
            )
            said += f" What is remembered for this {scope} is kept for next time."
        self._announce(said)

    # -- named presets -----------------------------------------------------------

    def _on_sound_presets(self) -> None:
        """Ctrl+Alt+Shift+P: save the whole setup under a name, or load one."""
        import wx

        memory = self._sound_memory()
        names = memory.preset_names()
        rows = [("Save the sound as a preset...", "save", "")]
        rows += [(f"Load {name}", "load", name) for name in names]
        rows += [(f"Delete {name}...", "delete", name) for name in names]
        dialog = wx.SingleChoiceDialog(
            self.frame,
            "Your sound presets: the equalizer, Volume boost and every effect, "
            "under your own names. Balance and Mono stay as you have them.",
            "Sound Presets",
            [label for label, _what, _name in rows],
        )
        try:
            if self._show_modal_dialog(dialog, "Sound Presets") != wx.ID_OK:  # type: ignore[attr-defined]
                return
            _label, what, name = rows[max(0, dialog.GetSelection())]
        finally:
            dialog.Destroy()
        if what == "save":
            self._save_sound_preset(memory)
        elif what == "load":
            self._load_sound_preset(memory, name)
        else:
            self._delete_sound_preset(memory, name)

    def _save_sound_preset(self, memory: SoundMemory) -> None:
        import wx

        dialog = wx.TextEntryDialog(self.frame, "Name for this sound:", "Save Sound Preset")
        try:
            if self._show_modal_dialog(dialog, "Save Sound Preset") != wx.ID_OK:  # type: ignore[attr-defined]
                return
            name = dialog.GetValue().strip()
        finally:
            dialog.Destroy()
        if not name:
            self._announce("A preset needs a name. Nothing was saved.")
            return
        replaced = name in memory.preset_names()
        memory.save_preset(name, self._current_setup())
        self._announce(f"{name} {'replaced' if replaced else 'saved'}.")

    def _load_sound_preset(self, memory: SoundMemory, name: str) -> None:
        setup = memory.preset(name)
        if setup is None:
            self._announce(f"{name} could not be read.")
            return
        self._show_setup(setup)
        self._apply_sound()
        self._announce(f"{name} loaded.")

    def _delete_sound_preset(self, memory: SoundMemory, name: str) -> None:
        import wx

        with wx.MessageDialog(
            self.frame,
            f"Delete the sound preset {name}? This cannot be undone.",
            "Delete Sound Preset",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        ) as dialog:
            answer = self._show_modal_dialog(dialog, "Delete Sound Preset")  # type: ignore[attr-defined]
        if answer != wx.ID_YES:
            return
        memory.delete_preset(name)
        self._announce(f"{name} deleted.")
