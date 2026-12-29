"""Review a replacement for a selected favorite without reimporting it."""

from __future__ import annotations

from typing import Any

from quill.core.radio.favorites import FavoriteStation
from quill.core.radio.followed_playlists import public_station_address
from quill.core.radio.portable_repair import apply_repair
from quill.ui import collection_surface as life


def repair(host: Any, favorite: FavoriteStation) -> None:
    if not life.alive(host):
        return
    generation = life.begin(host)
    if host._safe_mode:
        host._announce("Stream repair is off in Safe Mode.")
        return
    key = favorite.key
    old = favorite.station
    expected = old.stream_url
    host._announce("Looking for a replacement stream.")

    def _work(**_kwargs: Any) -> list[str]:
        if public_station_address(old.playlist_source_url):
            from quill.core.paths import app_data_dir
            from quill.core.radio.followed_playlists import refresh

            result = refresh(app_data_dir(), old.playlist_source_url)
            return [
                row.stream_url
                for row in result.stations
                if row.name.casefold() == old.name.casefold() and row.stream_url != expected
            ]
        from quill.core.radio.recovery import recover_stream

        result = recover_stream(old, allow_website=bool(host._radio_history.recover_from_website))
        urls = [row.url for row in result.candidates]
        if result.station is not None:
            urls.insert(0, result.station.stream_url)
        return list(
            dict.fromkeys(url for url in urls if public_station_address(url) and url != expected)
        )

    def _choose(candidates: list[str]) -> None:
        wx = host._wx
        if candidates:
            with wx.SingleChoiceDialog(
                host.frame,
                "Choose a proposed replacement to review. No playback has changed.",
                "Review Replacement Stream",
                candidates,
            ) as dlg:
                if life.modal(host, dlg, "Review Replacement Stream") != wx.ID_OK:
                    return
                index = dlg.GetSelection()
                if not 0 <= index < len(candidates):
                    return
                replacement = candidates[index]
        else:
            with wx.TextEntryDialog(
                host.frame,
                "No replacement was found. Enter a known public stream address "
                "or cancel to keep your favorite.",
                "Review Replacement Stream",
            ) as dlg:
                if life.modal(host, dlg, "Review Replacement Stream") != wx.ID_OK:
                    return
                replacement = dlg.GetValue().strip()
        if not life.current(host, generation):
            return
        if not public_station_address(replacement):
            host._announce("That replacement is not a portable public stream address.")
            return
        if (
            wx.MessageBox(  # MSGBOX-OK: parented confirmation of reviewed replacement
                f"Save {replacement} for {favorite.display_label}? "
                "Playback has not been verified. Your favorite's name and order will stay.",
                "Confirm Stream Replacement",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                host.frame,
            )
            != wx.YES
        ):
            return
        if not life.current(host, generation):
            return
        if not apply_repair(host._radio_favorites, key, expected, replacement):
            host._announce("Could not safely replace the stream. Your favorite is unchanged.")
            return
        host._save_radio_favorites()
        host._reload_favorites_tree(keep_key=key)
        host._announce("Saved the replacement stream address. Playback has not been verified.")

    def _ok(_op: str, result: list[str]) -> None:
        life.deliver(host, generation, _choose, result)

    def _failed(_op: str, _error: BaseException) -> None:
        life.deliver(host, generation, _choose, [])

    host._task_manager.submit("radio-portable-repair", _work, on_success=_ok, on_failure=_failed)
