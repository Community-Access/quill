"""Capture Advanced settings for positioning individual sources or whole tracks."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import wx

from quill.core.demo_pan import PanSettings, pan_label
from quill.core.demo_recording import SoundSource
from quill.core.demo_tracks import assign_tracks
from quill.ui.app_context_help import ensure_help_provider
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.pan_keys import PanPositionKeys
from quill.ui.spin_value import spin_value
from quill.ui.spoken_name import set_spoken_name

_TITLE = "Stereo position"


def edit_pan(
    parent: wx.Window | None,
    sources: Sequence[SoundSource],
    settings: PanSettings | None = None,
    *,
    announce: Callable[[str], None] | None = None,
) -> PanSettings | None:
    """Return the accepted choices. Cancel leaves both sets of positions intact."""
    enabled = [s for s in sources if s.enabled]
    if not enabled:
        show_message_box(
            "Choose a sound source first.",
            _TITLE,
            wx.OK | wx.ICON_INFORMATION,
            parent,
        )
        return None
    dialog = _PanDialog(parent, enabled, settings or PanSettings(), announce=announce)
    try:
        # No announce here: it would say "Entered/Exited ... dialog", which the
        # screen reader already says by the title and the focus (GATE-13; owner,
        # 2026-12-14: "do not announce exiting dialogs in capture").
        if show_modal_dialog(dialog, _TITLE, search_announce=announce) == wx.ID_OK:
            return dialog.result()
        return None
    finally:
        dialog.Destroy()


class _PanDialog(wx.Dialog):
    def __init__(
        self,
        parent: wx.Window | None,
        sources: Sequence[SoundSource],
        settings: PanSettings,
        *,
        announce: Callable[[str], None] | None = None,
    ) -> None:
        ensure_help_provider()
        super().__init__(parent, title=_TITLE)
        self.SetHelpText(
            "Choose a position for each source or move all sources on a track together. "
            "Only the selected mode applies when you press OK."
        )
        self._sources = list(sources)
        self._tracks = assign_tracks(sources)
        self._source_positions = dict(settings.sources)
        self._track_positions = dict(settings.tracks)
        self._by_track = settings.by_track
        self._index = 0
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(wx.StaticText(self, label="Position &by"), 0, wx.LEFT | wx.TOP, 8)
        self.mode = wx.Choice(self, choices=["Source", "Track"])
        set_spoken_name(self.mode, "Position by")
        self.mode.SetHelpText(self.GetHelpText())
        self.mode.SetSelection(int(settings.by_track))
        outer.Add(self.mode, 0, wx.EXPAND | wx.ALL, 8)

        outer.Add(wx.StaticText(self, label="&Source or track"), 0, wx.LEFT | wx.TOP, 8)
        self.target = wx.Choice(self, size=dip_size(self, 400, -1))
        set_spoken_name(self.target, "Source or track")
        self.target.SetHelpText("Choose whose position to adjust. Changes stay as you move.")
        outer.Add(self.target, 0, wx.EXPAND | wx.ALL, 8)

        label = "Position, -100 left, 0 center, 100 right"
        outer.Add(wx.StaticText(self, label="&" + label), 0, wx.LEFT | wx.TOP, 8)
        self.position = wx.SpinCtrl(self, min=-100, max=100, initial=0)
        set_spoken_name(self.position, label)
        self.position.SetHelpText(
            "Type a whole number, or use Up and Down to move by 1, Page Up and Page Down "
            "by 10, Home for full left and End for full right. Up and Page Up move right. "
            "After a key moves it, the position is said in words, such as 30% left."
        )
        # Page Up/Down, Home/End, and the position said in words once keys rest.
        self._keys = PanPositionKeys(self.position, announce)
        outer.Add(self.position, 0, wx.EXPAND | wx.ALL, 8)

        shortcuts = wx.BoxSizer(wx.HORIZONTAL)
        for caption, value in [("&Left", -100), ("&Center", 0), ("&Right", 100)]:
            button = wx.Button(self, label=caption)
            button.SetHelpText(f"Set the stereo position to {pan_label(value)}.")
            button.Bind(wx.EVT_BUTTON, lambda _event, n=value: self._set_position(n))
            shortcuts.Add(button, 0, wx.RIGHT, 8)
        outer.Add(shortcuts, 0, wx.ALL, 8)

        buttons = wx.StdDialogButtonSizer()
        ok = wx.Button(self, wx.ID_OK)
        ok.SetHelpText("Use the selected mode and keep these positions.")
        cancel = wx.Button(self, wx.ID_CANCEL)
        cancel.SetHelpText("Leave all positions unchanged.")
        buttons.AddButton(ok)
        buttons.AddButton(cancel)
        buttons.Realize()
        outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self._fill()
        self.mode.Bind(wx.EVT_CHOICE, self._change_mode)
        self.target.Bind(wx.EVT_CHOICE, self._change_target)
        self.SetSizerAndFit(outer)
        self.mode.SetFocus()

    def _fill(self) -> None:
        if self._by_track:
            rows = [
                f"Track {number}, " + " and ".join(s.label for s in members)
                for number, members in self._tracks
            ]
        else:
            rows = [s.label for s in self._sources]
        self.target.Set(rows)
        self.target.SetSelection(0)
        self._load(0)

    def _load(self, index: int) -> None:
        self._index = index
        if self._by_track:
            position = self._track_positions.get(self._tracks[index][0], 0)
        else:
            source = self._sources[index]
            position = self._source_positions.get(source.source_id, source.pan)
        self.position.SetValue(position)

    def _save(self) -> None:
        value = int(spin_value(self.position))
        if self._by_track:
            self._track_positions[self._tracks[self._index][0]] = value
        else:
            self._source_positions[self._sources[self._index].source_id] = value

    def _set_position(self, value: int) -> None:
        self.position.SetValue(value)
        self.position.SetFocus()
        self._keys.moved()

    def _change_mode(self, _event: wx.CommandEvent) -> None:
        self._save()
        self._by_track = self.mode.GetSelection() == 1
        self._fill()

    def _change_target(self, _event: wx.CommandEvent) -> None:
        index = self.target.GetSelection()
        if index != wx.NOT_FOUND:
            self._save()
            self._load(index)

    def result(self) -> PanSettings:
        self._save()
        return PanSettings(self._by_track, self._source_positions, self._track_positions)
