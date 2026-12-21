"""Station playlist and StreamSift import commands."""

from __future__ import annotations

from typing import Any


def import_stations_from_playlist(self: Any) -> None:
    """Station > Import Stations from Playlist...: read an M3U, PLS, XSPF
    or ASX file, pick (or create) a target folder at any depth, handle any
    duplicates against the current favorites, and add the rest."""
    from pathlib import Path

    from quill.core.radio import playlist_import as pi
    from quill.ui.radio.import_stations_dialog import prompt_import_target

    wx = self._wx
    with wx.FileDialog(
        self.frame,
        "Choose a playlist or StreamSift shared favorites file",
        wildcard=pi.IMPORT_WILDCARD,
        style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
    ) as file_dialog:
        if file_dialog.ShowModal() != wx.ID_OK:
            return
        source = Path(file_dialog.GetPath())
    if source.suffix.lower() == ".json":
        if self._radio_favorites.read_failed:
            self._announce("Could not read your QUILL favorites. Reopen QUILL before importing.")
            return
        try:
            count = pi.import_streamsift_shared_folder(source.parent, self._radio_favorites)
        except (OSError, pi.PlaylistFormatError) as exc:
            self._announce(f"Could not import StreamSift favorites ({exc}).")
            return
        if count:
            self._save_radio_favorites()
            self._reload_favorites_tree()
            self._announce(f"Added {count} StreamSift favorites, keeping named groups.")
        else:
            self._announce("No new StreamSift favorites to import.")
        return
    try:
        report = pi.read_playlist_with_report(source)
    except (OSError, pi.PlaylistFormatError) as exc:
        self._announce(f"Could not read the playlist ({exc}).")
        return
    stations = report.stations
    if report.ootunes_names:
        from quill.core import activity

        count = len(report.ootunes_names)
        summary = (
            f"{count} {'station needs' if count == 1 else 'stations need'} "
            "a replacement stream: Victor's ooTunes directory has no direct address. "
            "Open Activity with Shift+F9 to review their names, then search for each station."
        )
        activity.LOG.record(
            activity.ActionResult(
                action="Review playlist",
                object_name="",
                outcome=activity.PARTIAL,
                summary=summary,
                details="\n".join(report.ootunes_names),
            )
        )
        self._announce(summary)
    if not stations:
        self._show_message_box(
            "No stations with a direct stream address were found in that playlist."
            if report.ootunes_names
            else "No radio stations were found in that playlist.",
            "Import Stations",
            wx.OK | wx.ICON_INFORMATION,
        )
        return
    folder = prompt_import_target(self.frame, self._radio_favorites.folder_names(), len(stations))
    if folder is None:
        return
    existing = {favorite.key for favorite in self._radio_favorites.favorites}
    new, duplicates = pi.split_new_and_duplicates(stations, existing)
    to_import = stations
    if duplicates:
        labels = [
            f"Skip the {len(duplicates)} already in your favorites -- "
            f"import the {len(new)} new one(s)",
            f"Import everything, including the {len(duplicates)} duplicate(s)",
        ]
        with wx.SingleChoiceDialog(
            self.frame,
            f"{len(duplicates)} of the {len(stations)} stations are already in "
            "your favorites. How should I handle them?",
            "Import Stations -- Duplicates Found",
            labels,
        ) as dup_dialog:
            if dup_dialog.ShowModal() != wx.ID_OK:
                return
            to_import = stations if dup_dialog.GetSelection() == 1 else new
    if not to_import:
        self._announce("Nothing to import -- every station was already a favorite.")
        return
    for station in to_import:
        self._radio_favorites.add(station, folder=folder)
    self._save_radio_favorites()
    self._reload_favorites_tree()
    where = f'the "{folder}" folder' if folder else "your favorites"
    plural = "station" if len(to_import) == 1 else "stations"
    self._announce(f"Imported {len(to_import)} {plural} into {where}.")
