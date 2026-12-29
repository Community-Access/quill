"""Follow a changing station list from the native Radio Station menu."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.radio import followed_playlists as lists
from quill.core.radio import guarded_favorites
from quill.core.radio.favorites import FavoriteStation, place_node_id
from quill.ui import collection_surface as life

# Explicit native playback uses the integrated pinned audio/compatible-HLS controller.
# Never route HLS or other nested playlists via generic playback.
PUBLIC_COLLECTION_PLAY_ENABLED = True


def add_playlist_items(host: Any, menu: Any, wx: Any) -> Any:
    import_id = wx.NewIdRef()
    menu.Append(import_id, "Im&port Stations from Playlist...\tCtrl+I")
    host.frame.Bind(wx.EVT_MENU, lambda _event: host.import_stations_from_playlist(), id=import_id)
    add_menu_item(host, menu, wx)
    return import_id


def add_menu_item(host: Any, menu: Any, wx: Any) -> None:
    item = wx.NewIdRef()
    host._keep_menu_ids(item)
    menu.Append(item, "Follow Online &Playlist...\tAlt+Shift+Y")
    host.frame.Bind(wx.EVT_MENU, lambda _event: follow(host), id=item)


def follow(host: Any, *, source: str = "") -> None:
    if not life.alive(host):
        return
    wx = host._wx
    with wx.TextEntryDialog(
        host.frame, "Public playlist address:", "Follow Online Playlist", value=source
    ) as dlg:
        if life.modal(host, dlg, "Follow Online Playlist") != wx.ID_OK:
            return
        url = dlg.GetValue().strip()
    with wx.TextEntryDialog(host.frame, "Name of this playlist:", "Playlist Name") as dlg:
        if life.modal(host, dlg, "Playlist Name") != wx.ID_OK:
            return
        name = dlg.GetValue().strip()
    try:
        station = lists.favorite(url, name)
    except lists.FollowError as error:
        host._announce(str(error))
        return

    def _save(snapshot: lists.Snapshot) -> None:
        if not life.alive(host):
            return
        if host._radio_favorites.read_failed:
            host._announce("Could not read favorites. Reopen Radio before saving.")
            return
        if host._radio_favorites.add(station, custom=True):
            host._save_radio_favorites()
            host._reload_favorites_tree()
            host._announce(f"Following {name}. {snapshot.status.rstrip('.')}.")
        else:
            host._announce(f"Already following {name}.")

    _load(host, url, _save)


def _load(host: Any, url: str, arrived: Any) -> None:
    generation = life.begin(host)
    if not life.current(host, generation):
        return
    host._announce("Opening followed playlist.")

    def _work(**_kwargs: Any) -> lists.Snapshot:
        return lists.refresh(app_data_dir(), url, safe_mode=host._safe_mode)

    def _ok(_op: str, snapshot: lists.Snapshot) -> None:
        life.deliver(host, generation, arrived, snapshot)

    def _failed(_op: str, error: BaseException) -> None:
        message = (
            str(error) if isinstance(error, lists.FollowError) else "Could not load the playlist."
        )
        life.deliver(host, generation, host._announce, message)

    host._task_manager.submit("radio-followed-playlist", _work, on_success=_ok, on_failure=_failed)


def open_if_followed(host: Any, favorite: FavoriteStation) -> bool:
    if place_node_id(favorite.station).startswith(f"{guarded_favorites.KIND}:"):
        station = guarded_favorites.playable(favorite.station, label=favorite.display_label)
        if not life.alive(host) or host._radio_favorites.find(favorite.key) is not favorite:
            return True
        if station is None or not PUBLIC_COLLECTION_PLAY_ENABLED or host._safe_mode:
            host._announce("Guarded playlist playback is unavailable right now.")
            return True
        host._radio_controller.play_station(station)
        return True
    url = lists.source_url(favorite.station)
    if not url:
        return False

    def _arrived(snapshot: lists.Snapshot) -> None:
        if host._radio_favorites.find(favorite.key) is not favorite:
            return
        _show(host, favorite, snapshot)

    _load(host, url, _arrived)
    return True


def _show(host: Any, favorite: FavoriteStation, snapshot: lists.Snapshot) -> None:
    wx = host._wx
    generation = getattr(host, "_media_collection_generation", 0)

    def valid() -> bool:
        return (
            life.current(host, generation) and host._radio_favorites.find(favorite.key) is favorite
        )

    host._announce(snapshot.status)
    rows = snapshot.stations
    labels = [row.display_name for row in rows]
    with wx.SingleChoiceDialog(
        host.frame,
        f"{snapshot.status} {favorite.display_label}.",
        "Followed Playlist Stations",
        labels,
    ) as dialog:
        if life.modal(host, dialog, "Followed Playlist Stations") != wx.ID_OK or not valid():
            return
        index = dialog.GetSelection()
        if not 0 <= index < len(rows):
            return
        station = rows[index]
    # The guarded worker fetches every supported HLS resource. Never give
    # a remote manifest directly to mpv or save an ordinary favorite that
    # bypasses this transport.
    actions = [
        ("save", "Save station to Favorites (guarded)"),
        ("info", "Station Information"),
        ("copy_station", "Copy station address"),
        ("export", "Export playlist snapshot"),
        ("copy_playlist", "Copy playlist address"),
    ]
    if PUBLIC_COLLECTION_PLAY_ENABLED:
        actions.insert(0, ("play", "Play guarded MP3/AAC or audio-only HLS"))
    with wx.SingleChoiceDialog(
        host.frame,
        f"{station.display_name}. "
        + (
            "Compatible unencrypted audio-only HLS or MP3/AAC; "
            "saved stations retain guarded playback."
            if PUBLIC_COLLECTION_PLAY_ENABLED
            else "Guarded station playback is unavailable right now."
        ),
        "Playlist Action",
        [label for _, label in actions],
    ) as dialog:
        if life.modal(host, dialog, "Playlist Action") != wx.ID_OK or not valid():
            return
        index = dialog.GetSelection()
        if not 0 <= index < len(actions):
            return
        choice = actions[index][0]
    if choice == "play":
        host._radio_controller.play_station(station)
    elif choice == "save":
        if host._radio_favorites.read_failed:
            host._announce("Could not read favorites. Reopen Radio before saving.")
        elif guarded_favorites.save(host._radio_favorites, station, folder=favorite.folder):
            host._save_radio_favorites()
            host._reload_favorites_tree()
            host._announce(
                f"Saved {station.display_name}. Guarded playback is checked when opened."
            )
        else:
            host._announce(
                "Station already saved or not eligible. Existing favorites are unchanged."
            )
    elif choice == "info":
        information(host, station)
    elif choice == "copy_station":
        if host._copy_to_clipboard(station.stream_url):
            host._announce("Copied the public station address. Playback is not verified.")
    elif choice == "export":
        _export(host, favorite, snapshot)
    elif choice == "copy_playlist":
        if host._copy_to_clipboard(lists.source_url(favorite.station)):
            host._announce("Copied the playlist address.")


def information(host: Any, station: Any) -> None:
    source = lists.public_station_address(station.playlist_source_url)
    if not source:
        return
    wx = host._wx
    already = any(
        lists.source_url(fav.station) == source for fav in host._radio_favorites.favorites
    )
    actions = ["Close" if not already else "Close (Playlist already in Favorites)"]
    if not already:
        actions.append("Add Playlist to Favorites")
    with wx.SingleChoiceDialog(
        host.frame, station.details_text, "Playlist Station Information", actions
    ) as dlg:
        if (
            life.modal(host, dlg, "Playlist Station Information") != wx.ID_OK
            or not life.alive(host)
            or dlg.GetSelection() != 1
        ):
            return
    if not already and not any(
        lists.source_url(fav.station) == source for fav in host._radio_favorites.favorites
    ):
        follow(host, source=source)


def _export(host: Any, favorite: FavoriteStation, snapshot: lists.Snapshot) -> None:
    from quill.core.radio.playlist_export import export_m3u, export_xspf
    from quill.core.storage import write_text_atomic

    wx = host._wx
    with wx.FileDialog(
        host.frame,
        "Export Playlist Snapshot",
        defaultFile="stations.m3u8",
        wildcard="M3U8 (*.m3u8)|*.m3u8|XSPF (*.xspf)|*.xspf",
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    ) as dialog:
        if life.modal(host, dialog, "Export Playlist Snapshot") != wx.ID_OK:
            return
        if not life.alive(host) or host._radio_favorites.find(favorite.key) is not favorite:
            return
        path = Path(dialog.GetPath())
        rows = [FavoriteStation(row) for row in snapshot.stations]
        text = (
            export_xspf(rows, title=favorite.display_label)
            if dialog.GetFilterIndex() == 1
            else export_m3u(rows)
        )
    try:
        write_text_atomic(path, text)
    except OSError:
        host._announce("Could not export the playlist.")
        return
    host._announce(f"Exported {len(rows)} stations. Playback is not verified.")


def play_manager_selection(self: Any) -> None:
    favorite = self._selected_favorite()
    if favorite is None:
        return
    if self._host is not None and open_if_followed(self._host, favorite):
        return
    # One button, honest label: while this station plays it reads Stop.
    if self._is_favorite_playing(favorite):
        self._controller.stop()
        self._announce("Radio stopped.")
    else:
        self._controller.play_station(favorite.station)
        self._announce(f"Playing {favorite.display_label}.")
    self._on_selection_changed()
