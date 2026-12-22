"""Cast episode list row-cell preparation and independent spoken row order."""

from __future__ import annotations

from typing import Any


class CastEpisodeListSpeechMixin:
    """Values used by the report list and its optional native speech adapter."""

    def _row_values(self, row: int) -> dict[str, str]:
        values = self._list_cell_cache.get(row)
        if values is None:
            if self._list_kind == "episodes":
                episode = self._current_episodes[row]
                show = self._show_for_selected_episode(row)
                values = (
                    self._episode_row_values(episode, show)  # type: ignore[attr-defined]
                    if self._list_rows[row][0] == "episode"
                    else {"title": episode.title}
                )
                if self._list_rows[row][0] == "episode":
                    from quill.core.podcasts.place_views import PlaceView, row_format

                    values = row_format(
                        getattr(self, "_cast_view_preferences", PlaceView()), values, episode
                    )
            elif self._list_kind == "podcasts":
                from quill.ui.podcasts.favorite_lists import cells

                values = cells(self, row)
            elif self._list_kind == "playlists":
                playlist = self._list_items[row]
                counts = getattr(self, "_cast_playlist_counts", {})
                if playlist.id in counts:
                    count: Any = counts[playlist.id]
                elif self._podcast_library_is_large():  # type: ignore[attr-defined]
                    count = "Checking..."
                else:
                    from quill.core.podcasts.playlists import resolve_playlist

                    count = len(resolve_playlist(self._library, playlist))
                values = {
                    "title": playlist.name,
                    "kind": "Smart" if playlist.kind == "smart" else "By hand",
                    "count": str(count),
                }
            else:
                from quill.ui.notification_center import _ago

                notice = self._list_items[row]
                title = str(getattr(notice, "title", "") or "")
                body = str(getattr(notice, "body", "") or "")
                values = {
                    "title": f"{title} -- {body}" if body else title,
                    "when": _ago(str(getattr(notice, "timestamp", "") or "")),
                    "state": "New" if not getattr(notice, "read", True) else "",
                }
            if ":".join(self._list_rows[row]) in getattr(self, "_list_pins", ()):
                first = self._list_columns[0].id
                values = {**values, first: f"{values.get(first, '')}, pinned"}
            self._list_cell_cache[row] = values
        return values

    def _spoken_episode(self, row: int) -> str | None:
        if not 0 <= row < len(getattr(self, "_list_rows", ())):
            return None
        if self._list_kind != "episodes" or self._list_rows[row][0] != "episode":
            return None
        layout = getattr(self, "_cast_speech_layout", None)
        if layout is None:
            return None
        from quill.core.podcasts.place_views import spoken_row

        values = self._row_values(row)
        sentence = spoken_row(layout, values)
        if (
            ":".join(self._list_rows[row]) in getattr(self, "_list_pins", ())
            and "pinned" not in sentence
        ):
            sentence += ", pinned"
        return sentence or None
