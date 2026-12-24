"""QuillBeacon's External Player dialog (PRD 11.5, 44.3).

Moved out of :mod:`quill.apps.beacon.dialogs` (GATE-11) so that module could
take its check boxes' and radio buttons' F1 help without growing past its
budget. Every control is named and helped at its construction site.
"""

from __future__ import annotations

import wx

from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size
from quill.ui.preferences_search import install_preferences_context_help as _context_help


def _name(ctrl: wx.Control, name: str) -> None:
    """Set the accessible name wx exposes to platform accessibility APIs."""
    ctrl.SetName(name)


class PlayerSettingsDialog(wx.Dialog):
    """Configure the external media player (PRD 11.5, 44.3).

    Sets a default player, an optional custom executable path per player (for
    installs not on PATH), and a per-resource-type player override so radio and
    podcasts can open in different players. Returns a
    :class:`external_player.PlayerSettings` via ``result()``.
    """

    # Media types that benefit from a per-type player override.
    MEDIA_TYPES = (
        "radioStream",
        "radioStation",
        "podcastEpisode",
        "podcastChapter",
        "video",
        "timePoint",
    )

    def __init__(self, parent, *, settings):
        from quill.apps.beacon import external_player

        self._ep = external_player
        super().__init__(
            parent, title="External Player", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._settings = settings
        self._type_combos: dict[str, wx.ComboBox] = {}

        sizer = wx.BoxSizer(wx.VERTICAL)
        form = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        form.AddGrowableCol(1, proportion=1)

        choices = list(external_player.PLAYERS)
        self.default_combo = self._combo(
            form,
            "&Default player:",
            choices,
            settings.default_player,
            help_text=(
                "The player used when no per-type override applies: the "
                "system default, VLC, or mpv."
            ),
        )
        self.vlc_path = self._row(
            form,
            "&VLC path:",
            settings.custom_path.get("vlc", ""),
            help_text=(
                "The full path to VLC's executable, for installs not on "
                "PATH. Blank uses the vlc found on PATH."
            ),
        )
        self.mpv_path = self._row(
            form,
            "&mpv path:",
            settings.custom_path.get("mpv", ""),
            help_text=(
                "The full path to mpv's executable, for installs not on "
                "PATH. Blank uses the mpv found on PATH."
            ),
        )

        sizer.Add(form, 0, wx.EXPAND | wx.ALL, 10)

        note = wx.StaticText(
            self,
            label="Per-type players override the default for that media "
            "type. Leave a path blank to use the player on PATH.",
        )
        _name(note, "Player settings help")
        sizer.Add(note, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        type_box = wx.StaticBox(self, label="Per-type player")
        _name(type_box, "Per-type player")
        ts = wx.StaticBoxSizer(type_box, wx.VERTICAL)
        tform = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        tform.AddGrowableCol(1, proportion=1)
        for t in self.MEDIA_TYPES:
            self._type_combos[t] = self._combo(
                tform,
                f"{t}:",
                choices,
                settings.per_type.get(t, ""),
                help_text=(
                    f"The player used for {t} items, overriding the "
                    "default player. Left unset, the default applies."
                ),
            )
        ts.Add(tform, 1, wx.EXPAND | wx.ALL, 8)
        sizer.Add(ts, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        btns = wx.BoxSizer(wx.HORIZONTAL)
        self._save_btn = wx.Button(self, label="&Save")
        _name(self._save_btn, "Save")
        self._save_btn.SetHelpText(
            "Save these player settings and close; the next Play in External Player uses them."
        )
        self._save_btn.SetDefault()
        cancel_btn = wx.Button(self, label="Cancel", id=wx.ID_CANCEL)
        _name(cancel_btn, "Cancel")
        cancel_btn.SetHelpText("Close without saving.")
        btns.Add(self._save_btn, 0, wx.RIGHT, 8)
        btns.Add(cancel_btn, 0)
        sizer.Add(btns, 0, wx.ALIGN_RIGHT | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        self.SetSizer(sizer)
        sizer.Fit(self)

        self._save_btn.Bind(wx.EVT_BUTTON, self._on_save)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL)
        _context_help(self)

    def _row(self, sizer, label, value, *, help_text="") -> wx.TextCtrl:
        lbl = wx.StaticText(self, label=label)
        ctrl = wx.TextCtrl(self, value=value, size=dip_size(self, 320, -1))
        _name(ctrl, label.replace("&", "").replace(":", "").strip())
        if help_text:
            ctrl.SetHelpText(help_text)
        sizer.Add(lbl, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer.Add(ctrl, 1, wx.EXPAND)
        return ctrl

    def _combo(self, sizer, label, choices, value, *, help_text="") -> wx.ComboBox:
        lbl = wx.StaticText(self, label=label)
        combo = wx.ComboBox(self, choices=choices, style=wx.CB_READONLY)
        if value in choices:
            combo.SetValue(value)
        _name(combo, label.replace("&", "").replace(":", "").strip())
        if help_text:
            combo.SetHelpText(help_text)
        sizer.Add(lbl, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer.Add(combo, 1, wx.EXPAND)
        return combo

    def _on_save(self, _e) -> None:
        if self.IsModal():
            self.EndModal(wx.ID_OK)

    def result(self):
        """Return a PlayerSettings built from the dialog, or None on cancel."""
        ep = self._ep
        custom = {}
        vlc = self.vlc_path.GetValue().strip()
        mpv = self.mpv_path.GetValue().strip()
        if vlc:
            custom["vlc"] = vlc
        if mpv:
            custom["mpv"] = mpv
        per_type = {
            t: c.GetValue()
            for t, c in self._type_combos.items()
            if c.GetValue() and c.GetValue() != ep.PLAYER_DEFAULT
        }
        return ep.PlayerSettings(
            default_player=self.default_combo.GetValue() or ep.PLAYER_DEFAULT,
            custom_path=custom,
            per_type=per_type,
        )
