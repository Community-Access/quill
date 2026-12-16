"""Player audio track selection and automatic restoration for local files."""

from __future__ import annotations

from typing import Any


class PlayerTracksMixin:
    _chosen_track_device: Any = None

    def _on_audio_track(self, _event: Any = None) -> None:
        import wx

        from quill.core.media.player_tracks import read_options, switch

        panel = self._player
        item = getattr(panel, "item", None)
        if not item or not item.local or not panel.has_media() or panel.awaiting_audio:
            self._announce("Open a local file to choose its audio track.")
            return
        device = getattr(panel._engine, "_mpv", None)
        if device is None:
            self._announce("Audio Track needs the built-in mpv engine.")
            return
        try:
            options = sorted(read_options(device), key=lambda row: not row.described)
            if not options:
                self._announce("This file does not report any audio tracks.")
                return
            if len(options) == 1 and not self._sound_state.track_for(item.path):
                self._announce(f"This file has one audio track. {options[0].name}.")
                return
            labels = [row.row() for row in options] + ["Automatic. Forget this file's choice."]
            with wx.SingleChoiceDialog(
                self.frame,
                "Select &audio for this file. Described tracks come first.",
                "Audio Track",
                labels,
            ) as dialog:
                dialog.SetSelection(next((i for i, row in enumerate(options) if row.active), 0))
                if self._show_modal_dialog(dialog, "Audio Track") != wx.ID_OK:
                    return
                choice = dialog.GetSelection()
            if panel.item is not item or device is not getattr(panel._engine, "_mpv", None):
                self._announce("The file changed. Open Audio Track again.")
                return
            if not 0 <= choice <= len(options):
                return
            target = options[choice] if choice < len(options) else None
            switch(device, target)
        except (OSError, ValueError, RuntimeError) as error:
            self._announce(str(error))
            return
        self._chosen_track_device = device if target else None
        self._sound_state.set_track(item.path, target.token if target else "")
        self._store_sound(f"Selected {target.name}." if target else "Automatic audio track.")

    def _restore_track(self, item: Any, engine: Any) -> None:
        from quill.core.media.player_tracks import read_options, switch

        client = getattr(engine, "_mpv", None)
        if client is None:
            return
        token = self._sound_state.track_for(item.path) if item.local else ""
        try:
            # A manual aid can survive the next load when layouts are similar.
            # Select before autoplay and reset only the device we overrode.
            target = None
            if token:
                target = next((t for t in read_options(client) if t.token == token), None)
            if target is not None:
                switch(client, target)
                self._chosen_track_device = client
            elif self._chosen_track_device is client:
                switch(client, None)
                self._chosen_track_device = None
            if token and target is None:
                self._announce("The saved audio track is unavailable. Using automatic selection.")
        except (OSError, ValueError, RuntimeError):
            if self._chosen_track_device is client:
                try:
                    switch(client, None)
                    self._chosen_track_device = None
                except (OSError, ValueError, RuntimeError):
                    self._announce("Could not reset the audio track. Check Sound, Audio Track.")
                    return
            self._announce("Could not restore the audio track. Check Sound, Audio Track.")
