"""Explicit, previewed local track relocation for Player."""

from __future__ import annotations

from pathlib import Path, PureWindowsPath
from typing import Any

from quill.core.media import local_paths
from quill.core.media import player_relocation as relocation
from quill.core.media.player_playlist import item_path, remap_views
from quill.core.paths import app_data_dir

UNDO_LABEL = "Relocate tracks"


class PlayerRelocationMixin:
    def _missing_rows(self, items, *, playing=-1):
        return [
            i
            for i, item in enumerate(items)
            if i != playing
            and relocation.availability(item_path(item))
            in (relocation.MISSING, relocation.UNAVAILABLE)
        ]

    def _playing_relocation_row(self):
        return self._playlist_index if self._player.has_media() else -1

    def _choose_relocation_plan(self, items, rows, *, selected=None):
        import wx

        if not rows:
            self._announce("No missing or unavailable local tracks are eligible for relocation.")
            return None
        if selected not in rows:
            selected = rows[0]
        with wx.SingleChoiceDialog(
            self.frame,
            "Locate one track, map all missing tracks under an original folder root, or cancel. "
            "No files will be moved or deleted.",
            "Relocate Missing Tracks",
            ["Locate one track", "Map a moved folder"],
        ) as mode:
            if self._show_modal_dialog(mode, "Relocate Missing Tracks") != wx.ID_OK:
                return None
            folder = mode.GetSelection() == 1
        if folder:
            old = item_path(items[selected])
            old_root = self._prompt_text(
                "Original Folder Root",
                "Old folder path (not scanned):",
                str(PureWindowsPath(old).parent if "\\" in old else Path(old).parent),
            )
            if not old_root:
                return None
            with wx.DirDialog(self.frame, "Choose the new folder root") as picker:
                if self._show_modal_dialog(picker, "Choose new folder root") != wx.ID_OK:
                    return None
                new_root = Path(picker.GetPath())
            return relocation.folder_plan(items, rows, old_root, new_root)
        with wx.SingleChoiceDialog(
            self.frame,
            "Choose a missing track to locate.",
            "Choose Missing Track",
            [f"{items[i][0]}: {item_path(items[i])}" for i in rows],
        ) as choice:
            choice.SetSelection(rows.index(selected))
            if self._show_modal_dialog(choice, "Choose Missing Track") != wx.ID_OK:
                return None
            index = choice.GetSelection()
            if not 0 <= index < len(rows):
                return None
            selected = rows[index]
        with wx.FileDialog(
            self.frame,
            "Locate the selected track",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if self._show_modal_dialog(picker, "Locate selected track") != wx.ID_OK:
                return None
            destination = Path(picker.GetPath())
        return (relocation.single_plan(items, selected, destination),)

    def _review_relocation(self, matches, *, library=False):
        import wx

        from quill.ui.dialog_contract import apply_modal_ids
        from quill.ui.dpi import dip_size

        matched = sum(m.matched for m in matches)
        title = "Review Track Relocation"
        with wx.Dialog(self.frame, title="Review Track Relocation") as dialog:
            root = wx.BoxSizer(wx.VERTICAL)
            intro = wx.StaticText(
                dialog,
                label=(
                    f"{matched} eligible, {len(matches) - matched} unmatched. "
                    "Review before applying."
                ),
            )
            root.Add(intro, 0, wx.ALL, 8)
            root.Add(wx.StaticText(dialog, label="Original and proposed &paths:"), 0, wx.ALL, 8)
            text = wx.TextCtrl(
                dialog,
                style=wx.TE_MULTILINE | wx.TE_READONLY,
                value="\n\n".join(
                    f"Track {m.row + 1}\nOld: {m.old}\n"
                    + (f"New: {m.new}" if m.matched else f"Not changed: {m.reason}")
                    for m in matches
                ),
                size=dip_size(dialog, 650, 260),
            )
            text.SetName("Original and proposed track paths")
            text.SetHelpText("Review old and new paths. Unmatched rows are kept unchanged.")
            root.Add(text, 1, wx.EXPAND | wx.ALL, 8)
            note = wx.StaticText(
                dialog,
                label=(
                    "Only verified content identities can update remembered media paths."
                    if library
                    else "The playlist changes in memory only; use Save Playlist to "
                    "save another file. "
                    "Unverified replacement rows begin at the start."
                ),
            )
            note.Wrap(dip_size(dialog, 620, 1).width)
            root.Add(note, 0, wx.ALL, 8)
            buttons = wx.BoxSizer(wx.HORIZONTAL)
            apply_button = wx.Button(dialog, wx.ID_OK, "Apply reviewed matches")
            apply_button.SetHelpText("Apply only the eligible matches shown above.")
            apply_button.Enable(bool(matched))
            cancel = wx.Button(dialog, wx.ID_CANCEL, "Cancel")
            cancel.SetHelpText("Keep all original references.")
            buttons.Add(apply_button, 0, wx.RIGHT, 8)
            buttons.Add(cancel, 0)
            root.Add(buttons, 0, wx.ALL, 8)
            apply_modal_ids(
                dialog,
                affirmative_id=wx.ID_OK,
                cancel_id=wx.ID_CANCEL,
                affirmative_label="Apply reviewed matches",
                cancel_label="Cancel",
            )
            dialog.SetSizerAndFit(root)
            dialog._quill_keep_initial_focus = True
            text.SetFocus()
            answer = self._show_modal_dialog(dialog, title)
            return bool(matched) and answer == wx.ID_OK

    def _on_relocate_tracks(self, _event: Any = None):
        if getattr(self, "_whole_book", False):
            self._announce("Open a moved multi-file book from its new folder to restore chapters.")
            return
        before = tuple(self._playlist)
        playing = self._playing_relocation_row()
        rows = self._missing_rows(before, playing=playing)
        selected = next(iter(self._selected_rows()), None)
        matches = self._choose_relocation_plan(before, rows, selected=selected)
        if matches is None or not self._review_relocation(matches):
            return
        new = relocation.apply_plan(
            before,
            self._playlist,
            matches,
            playing_row=self._playing_relocation_row(),
        )
        if new is None:
            self._announce("The playlist or files changed. Nothing relocated; try again.")
            return
        changed = [i for i, (a, b) in enumerate(zip(before, new, strict=True)) if a is not b]
        if not changed:
            return
        # Old path-keyed bookmarks are usable only if an existing content
        # identity proves the replacement is the same media. Do not migrate
        # path-based bookmark records or playhead data on a path guess.
        hints = local_paths.known_paths(app_data_dir())
        known = {path: media_id for media_id, path in hints.items()}
        origins = dict(getattr(self, "_relocation_origins", {}))
        for i in changed:
            old, new_path = item_path(before[i]), item_path(new[i])
            origins[new_path] = (old, known.get(old, ""))
        self._relocation_origins = origins
        self._playlist_undo.record(self._playlist, self._playlist_index, UNDO_LABEL)
        self._playlist_views = remap_views(
            self._playlist_views,
            {str(id(old)): str(id(new[i])) for i, old in enumerate(before)},
        )
        self._playlist = new
        self._relocation_states = {
            item_path(item): state
            for item in new
            if (state := relocation.availability(item_path(item)))
            in (relocation.MISSING, relocation.UNAVAILABLE)
        }
        self._refresh_playlist()
        self._select_playlist_rows(changed)
        self._announce(
            f"Relocated {len(changed)} playlist rows. {self._undo_key()} undoes this. "
            "Original playlist file unchanged."
        )

    def _on_relocate_remembered(self, _event: Any = None):
        from dataclasses import replace

        from quill.core.media.positions import media_identity

        data_dir = app_data_dir()
        hints = local_paths.known_paths(data_dir)
        ids = tuple(hints)
        items = [(Path(path).name, ("track", (path, 0))) for path in hints.values()]
        rows = self._missing_rows(items)
        matches = self._choose_relocation_plan(items, rows)
        if matches is None:
            return
        checked = tuple(
            m
            if not m.matched or media_identity(Path(m.new)) == ids[m.row]
            else replace(m, reason="Replacement content does not match remembered media identity")
            for m in matches
        )
        if not self._review_relocation(checked, library=True):
            return
        replacements = {ids[m.row]: m.new for m in checked if m.matched}
        if any(relocation.file_stamp(m.new) != m.stamp for m in checked if m.matched):
            self._announce("The files changed. No remembered paths updated.")
        elif local_paths.relocate_verified(data_dir, hints, replacements):
            self._announce(
                f"Updated {len(replacements)} remembered file paths. Positions retained."
            )
        else:
            self._announce("Remembered paths or media changed. Nothing relocated.")
