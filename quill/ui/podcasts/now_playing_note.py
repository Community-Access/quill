"""Keep the Now Playing editor attached to its draft across playback changes."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any


class NowPlayingNoteMixin:
    """A failed save holds only the note field, never the transport readouts."""

    if TYPE_CHECKING:
        frame: Any

        def refresh(self, *, full: bool = False) -> None: ...

    _host: Any
    _note: Any
    _note_caption: Any
    _loaded_key: tuple[str, str] | None
    _note_key: tuple[str, str] | None = None
    _note_original: str | None = ""
    _note_pending: tuple[object, str] | None = None
    _note_wait_label = False
    _note_failure: str | None = None
    _note_title: str = ""

    def _refresh_note(self, key: tuple[str, str] | None, episode: Any, *, full: bool) -> bool:
        if self._note_pending is not None:
            if key != self._note_key and not self._note_wait_label:
                title = self._note_title.replace("&", "&&") or "the previous episode"
                self._note_caption.SetLabel(f"&Your note for {title} (saving):")
                self._note_wait_label = True
            return False
        if self._note_failure is not None:
            if not full or not self._save_note():
                return False  # Retry on blur or reopen, never on each timer tick.
        elif self._note_key == key:
            if not full or self._note.GetValue().strip() != self._note_original:
                return True  # Reopening this window must not overwrite a draft.
        elif self._note_key is not None and self._note.GetValue().strip() != self._note_original:
            # The episode changed under an unsaved draft with no focus move. Save it to
            # the episode it was written for, on the bookkeeping worker (never a
            # blocking write here), and switch once that lands. Focus stays put.
            self._submit_note(self._note_key, self._note.GetValue().strip(), None)
            return False

        self._note_key = key
        self._note_title = str(getattr(episode, "title", "") or "")
        self._note_original = self._episode_note_text()
        if self._note.GetValue() != self._note_original:
            self._note.SetValue(self._note_original)
        self._note.Enable(key is not None)
        return True

    def _episode_note_text(self) -> str:
        if self._note_key is None:
            return ""
        from quill.core.podcasts.episode_notes import episode_level_note, load_episode_notes

        note = episode_level_note(load_episode_notes(), *self._note_key)
        return note.text if note is not None else ""

    def _on_note_blur(self, event: Any) -> None:
        event.Skip()
        key = self._note_key
        if key is None:
            return
        text = self._note.GetValue().strip()
        previous = self._note_pending
        if previous is None and text == self._note_original:
            if self._note_failure is not None:
                _note_result(self, text, False)
            if key != self._loaded_key:
                self.refresh()
            return
        if previous is not None and text == previous[1]:
            return
        self._submit_note(key, text, previous)

    def _submit_note(
        self, key: tuple[str, str], text: str, previous: tuple[object, str] | None
    ) -> None:
        from quill.core.podcasts.episode_notes import set_episode_level_note
        from quill.ui.podcasts import record_tasks

        # The ordered bookkeeping worker also drains on Cast shutdown.
        # Submit a revert even when it matches the last *completed* save.
        pending = (object(), text)
        self._note_pending = pending

        def done(changed: bool | None) -> None:
            if self._note_pending is not pending or not self.frame:
                return
            self._note_pending = None
            if changed is None and previous is not None:
                # An earlier queued edit may have committed before this failure.
                self._note_original = None
            if self._note_wait_label:
                self._note_wait_label = False
                self._note_caption.SetLabel("&Your note:")
                self._note_failure = None
            current = self._note.GetValue().strip() == text
            _note_result(self, text, changed, announce=current)
            if current and changed is not None and key != self._loaded_key:
                self.refresh()

        record_tasks.submit(
            self._host,
            "episode-note",
            lambda: set_episode_level_note(*key, text),
            on_success=done,
            on_failure=lambda: done(None),
        )

    def _save_note(self) -> bool:
        """A retry always targets the original episode, even after the player moves."""
        if self._note_key is None:
            return True
        from quill.core.podcasts.episode_notes import set_episode_level_note

        text = self._note.GetValue().strip()
        changed = False
        if text != getattr(self, "_note_original", None):
            try:
                changed = set_episode_level_note(*self._note_key, text)
            except Exception:  # noqa: BLE001 - keep the draft for a deliberate retry
                return _note_result(self, text, None)
        return _note_result(self, text, changed)


def _note_result(window: Any, text: str, changed: bool | None, *, announce: bool = True) -> bool:
    failed = getattr(window, "_note_failure", None)
    caption = getattr(window, "_note_caption", None)
    if changed is None:
        if failed != text:
            window._note_failure = text
            if caption is not None:
                title = window._note_title.replace("&", "&&") or "the previous episode"
                caption.SetLabel(f"&Your unsaved note for {title}. Leave the field to retry:")
            window._host._announce("Your note could not be saved.")
        return False
    if failed is not None and caption is not None:
        caption.SetLabel("&Your note:")
    window._note_failure = None
    window._note_original = text
    if changed and announce:
        window._host._announce("Note saved." if text else "Note removed.")
    return True
