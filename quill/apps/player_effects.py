"""Ordered live effects for Player, with explicit scope, audition and rollback."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from quill.core.media.dsp import DspSettings
from quill.core.media.player_effects import PRESETS, Chain
from quill.core.media.player_playlist import item_path
from quill.core.media.player_sound import SoundChoice, pitch_filter

_ENGINE = "Audio effects need the libmpv engine."


class PlayerEffectsMixin:
    _live_chain = Chain()
    _chain_source = ""
    _session_chain = Chain()
    _pending_dsp: Any = None
    _using_bs2b = True

    def _effect_commands(self, menu: Any) -> None:
        import wx

        presets = wx.Menu()
        for i, (label, chain) in enumerate(PRESETS.items(), 1):
            key = wx.NewIdRef()
            presets.Append(key, f"&{i}. {label}")
            self._keep_menu_ids(key)
            self.frame.Bind(wx.EVT_MENU, lambda _e, c=chain: self._preset_for_item(c), id=key)
        saved = wx.NewIdRef()
        presets.Append(saved, "&Saved Preset...")
        self.frame.Bind(wx.EVT_MENU, self._load_effect_preset, id=saved)
        menu.AppendSubMenu(presets, "Effe&ct Presets")
        current = wx.NewIdRef()
        menu.Append(current, "Effects for T&his Item...\tCtrl+Alt+Shift+G")
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self._edit_effects(self._sound_path(), "item"), id=current
        )
        self._keep_menu_ids(saved, current)

    def _load_effect_preset(self, _event: Any = None) -> None:
        import wx

        from quill.ui.searchable_picker import choose_searchable_option

        presets = self._sound_state.presets
        if not presets:
            self._announce("No saved presets. Use Save Preset in Effects, Alt+G.")
            return
        labels = sorted(presets, key=str.casefold)
        label = choose_searchable_option(
            wx,
            self.frame,
            self._show_modal_dialog,
            {},
            title="Saved Effect Preset",
            prompt="&Find a preset:",
            dialog_label="Saved Effect Preset",
            initial_choices=labels,
            search_callback=lambda q: [name for name in labels if q.casefold() in name.casefold()],
        )
        if label:
            self._preset_for_item(presets[label])

    def _preset_for_item(self, chain: Chain) -> None:
        if not self._speed_ready():
            return
        if not self._player.supports_dsp():
            self._announce(_ENGINE)
            return
        self._commit_effects(self._sound_path(), "item", chain, {})

    def _row_effects(self, side: str, row: int) -> None:
        path = (
            self._up_next.entries[row].path if side == "up_next" else item_path(self._playlist[row])
        )
        self._edit_effects(path, "item")

    def _edit_effects(self, path: str, scope: str = "") -> None:
        import wx

        from quill.ui.media.player_effects_dialog import PlayerEffectsDialog

        if not self._player.supports_dsp():
            self._announce(_ENGINE)
            return
        if scope == "item" and not path:
            self._announce("Play or select an item first.")
            return
        current = self._row_sound(path)
        if not scope:
            scope = current.effect_source or ("item" if path else "everything")
        chain = current.effects or self._session_chain
        if path == self._sound_path():
            chain = self._live_chain
        committed = False
        with PlayerEffectsDialog(self, path, scope, chain) as dialog:
            try:
                if self._show_modal_dialog(dialog, "Player Effects") == wx.ID_OK:
                    committed = self._commit_effects(
                        path,
                        dialog.scope,
                        None if dialog.clear_override else dialog.chain,
                        dialog.saved,
                    )
            finally:
                dialog.stop_preview()
                # Only a committed chain becomes live. Escape and window close
                # restore the current track, even if playback advanced meanwhile.
                if not committed or self._sound_path() != path:
                    self._apply_chain(self._live_chain, self._pitch)

    def _effect_scope_error(self, path: str, scope: str) -> str:
        if scope == "playlist" and path not in self._sound_members:
            return "Choose a member of this playlist first."
        if scope == "folder" and (not path or "://" in path):
            return "Folder effects need a local file."
        if scope == "item" and not path:
            return "Open or select an item first."
        return ""

    def _commit_effects(
        self, path: str, scope: str, chain: Chain | None, saved: dict[str, Chain]
    ) -> bool:
        if error := self._effect_scope_error(path, scope):
            self._announce(error)
            return False
        state = self._sound_state
        if scope == "playlist":
            original = self._playlist_sound
        elif scope == "folder":
            original = state.folder(path)
        elif scope == "item":
            original = state.item(path)
        else:
            original = state.default

        def update(new: SoundChoice) -> None:
            if scope == "playlist":
                self._playlist_sound = new
            else:
                state.put(path, scope, new)
            self._sound_cache.clear()

        update(replace(original, effects=chain))
        active = self._sound_path()
        resolved = self._row_sound(active)
        target = (
            resolved.effects
            or (state.default.effects if not active else None)
            or self._session_chain
        )
        if active == path or scope in ("playlist", "folder", "everything"):
            if not self._set_live_chain(target, resolved.effect_source):
                update(original)
                self._announce(
                    "The engine could not apply those effects. Kept your previous settings."
                )
                return False
        state.presets.update(saved)
        message = (
            f"Saved effects for {scope}." if chain is not None else f"Removed the {scope} override."
        )
        if scope != resolved.effect_source and resolved.effect_source and active == path:
            message += f" Playing the {resolved.effect_source} choice."
        self._store_sound(message)
        return True

    def _apply_chain(self, chain: Chain, pitch: int) -> bool:
        """Only use a fallback when the built-in headphone filter was refused."""

        def send(bs2b: bool) -> bool:
            filters = chain.filters(
                bs2b=bs2b,
                plugins=None
                if getattr(self, "_safe_mode", False)
                else getattr(self, "_plugin_filters", None),
            )
            if shifted := pitch_filter(pitch):
                filters.append(shifted)
            return self._player.apply_audio_filters(filters)

        if send(self._using_bs2b):
            return True
        if self._using_bs2b and any(e.key == "crossfeed" for e in chain.rows) and send(False):
            self._using_bs2b = False
            return True
        return False

    def _set_live_chain(self, chain: Chain, source: str) -> bool:
        if not self._apply_chain(chain, self._pitch):
            self._apply_chain(self._live_chain, self._pitch)
            return False
        self._live_chain, self._chain_source = chain, source
        panel = getattr(self, "_dsp_panel", None)
        if panel is not None:
            panel.show_settings(chain.controls())
        return True

    def _effects_ready(self, path: str) -> None:
        self._stop_pending_dsp()
        choice = self._row_sound(path)
        chain = choice.effects or self._session_chain
        if not self._player.supports_dsp():
            if chain.rows:
                self._announce(_ENGINE)
            return
        if not self._set_live_chain(chain, choice.effect_source):
            if not self._set_live_chain(Chain(), ""):
                self._apply_chain(Chain(), 0)
                self._live_chain, self._pitch = Chain(), 0
            self._announce("Could not apply the saved effects. Playing without them.")

    def _send_dsp(self, settings: DspSettings, pitch: int) -> bool:
        return self._apply_chain(self._live_chain.from_controls(settings), pitch)

    def _stop_pending_dsp(self) -> None:
        if self._pending_dsp is not None:
            self._pending_dsp.Stop()
            self._pending_dsp = None

    def _apply_dsp(self, settings: DspSettings) -> None:
        """Keep the familiar Audio page. Its edits last for this session."""
        import wx

        self._stop_pending_dsp()
        self._pending_dsp = wx.CallLater(220, self._tab_settings, settings)

    def _tab_settings(self, settings: DspSettings) -> None:
        self._pending_dsp = None
        if not self._player.supports_dsp():
            self._announce(_ENGINE)
            return
        chain = self._live_chain.from_controls(settings)
        if self._set_live_chain(chain, "session"):
            if not self._row_sound(self._sound_path()).effects:
                self._session_chain = chain
            self._announce(f"Effects: {len(chain.rows)} on.")
        else:
            self._dsp_panel.show_settings(self._live_chain.controls())
            self._announce("These settings could not be played. Kept your previous effects.")
