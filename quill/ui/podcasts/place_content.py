"""Fill Cast's content pane, yielding the opening of a large-library place."""

from __future__ import annotations

import logging
from collections.abc import Generator
from typing import Any

from quill.core.podcasts import places as places_model

logger = logging.getLogger(__name__)


class CastPlaceContentMixin:
    def _fill_place(self, place_id: str, *, keep: Any = None, focus: bool = False) -> bool:
        """Return whether an asynchronous preparation owns the remaining opening."""
        from quill.core.podcasts import saved_places
        from quill.core.podcasts.archive_arrange import projection
        from quill.core.podcasts.virtual_views import virtual_view_pairs
        from quill.ui.podcasts import favorite_lists

        library = projection(self._podcast_library, place_id)  # type: ignore[attr-defined]
        pane = self._content  # type: ignore[attr-defined]
        entry = places_model.place(place_id, self._podcast_library)
        if entry is None:
            return False
        kind = entry.kind
        from quill.ui.podcasts import inbox_browse_ui

        inbox_browse_ui.show_filter(self, place_id == "inbox")
        from quill.ui.podcasts.main_queue_controls import queue_pairs, show_controls

        show_controls(self, place_id == "queue")
        target = saved_places.get(library, place_id)
        if target and favorite_lists.open_saved(self, target, focus=focus):
            return True
        if place_id == "queue":
            queue_controls = getattr(self, "_queue_controls", None)
            pane.show(pane.LIST)
            query = queue_controls.filter.GetValue() if queue_controls is not None else ""
            self._fill_episodes_from_pairs(queue_pairs(library, query), prepared=True)  # type: ignore[attr-defined]
            self._select_list_key(keep) or self._select_list_row(0)  # type: ignore[attr-defined]
            pane.set_heading(self._place_heading(place_id))
            self._refresh_place_counts()  # type: ignore[attr-defined]
            self._refresh_selection_buttons()  # type: ignore[attr-defined]
            self._refresh_notes_pane()  # type: ignore[attr-defined]
            return False
        if self._podcast_library_is_large():  # type: ignore[attr-defined]
            initial_focus = self._wx.Window.FindFocus() if focus else None  # type: ignore[attr-defined]
            self._request_cast_view_preparation(  # type: ignore[attr-defined]
                place_id,
                keep=keep,
                initialize=lambda: self._loading_place_chunks(
                    place_id, focus=focus, initial_focus=initial_focus
                ),
            )
            return True
        if kind == places_model.KIND_TREE:
            pane.show(pane.TREE)
            self._reload_library_tree(keep_key=keep)  # type: ignore[attr-defined]
        elif kind == places_model.KIND_PODCASTS:
            pane.show(pane.LIST)
            favorite_lists.fill(self, place_id)
            self._select_list_key(keep) or self._select_list_row(0)  # type: ignore[attr-defined]
        elif target:
            pane.show(pane.LIST)
            favorite_lists.fill_episodes(self, target)
            self._select_list_key(keep) or self._select_list_row(0)
        elif kind == places_model.KIND_PLAYLISTS:
            pane.show(pane.LIST)
            self._fill_playlist_rows()  # type: ignore[attr-defined]
            self._select_list_key(keep) or self._select_list_row(0)  # type: ignore[attr-defined]
        elif kind == places_model.KIND_NOTICES:
            pane.show(pane.LIST)
            from quill.core.notifications import load_notifications, newest_first

            try:
                notices = newest_first(load_notifications())
            except Exception:
                logger.exception("Could not read Cast notifications")
                notices = []
            self._fill_notice_rows(notices)  # type: ignore[attr-defined]
            self._select_list_key(keep) or self._select_list_row(0)  # type: ignore[attr-defined]
        else:
            pane.show(pane.LIST)
            if place_id == "downloads":
                pairs = [
                    (show, ep)
                    for show in library.shows
                    for ep in show.episodes
                    if ep.downloaded_path
                ]
            elif place_id == "personal_audio":
                pairs = [
                    (show, ep) for show in library.shows if show.is_local for ep in show.episodes
                ]
            else:
                pairs = list(virtual_view_pairs(library, place_id))
            if place_id == "inbox":
                inbox_browse_ui.fill(self, pairs, keep=keep)
            else:
                self._fill_episodes_from_pairs(pairs)  # type: ignore[attr-defined]
            self._select_list_key(keep) or self._select_list_row(0)  # type: ignore[attr-defined]
        pane.set_heading(self._place_heading(place_id))
        self._refresh_place_counts()  # type: ignore[attr-defined]
        self._refresh_selection_buttons()  # type: ignore[attr-defined]
        self._refresh_notes_pane()  # type: ignore[attr-defined]
        return False

    def _place_heading(self, place_id: str) -> str:
        return self._place_label(place_id)  # type: ignore[attr-defined]

    def _loading_place_chunks(
        self, place_id: str, *, focus: bool, initial_focus: Any
    ) -> Generator[None]:
        entry = places_model.place(place_id, self._podcast_library)
        if entry is None or self._current_place != place_id:  # type: ignore[attr-defined]
            return
        pane = self._content  # type: ignore[attr-defined]
        from quill.ui.podcasts.inbox_browse_ui import has_folder_view

        tree = entry.kind == places_model.KIND_TREE or (
            place_id == "inbox" and has_folder_view(self._podcast_library)
        )
        pane.show(pane.TREE if tree else pane.LIST)
        yield
        if self._current_place != place_id:  # type: ignore[attr-defined]
            return
        pane.set_heading(
            f"{places_model.label(self._podcast_library, place_id)} (loading...)"  # type: ignore[attr-defined]
        )
        yield
        if (
            focus
            and self._current_place == place_id  # type: ignore[attr-defined]
            and self._wx.Window.FindFocus() is initial_focus  # type: ignore[attr-defined]
        ):
            pane.focus()
        yield
