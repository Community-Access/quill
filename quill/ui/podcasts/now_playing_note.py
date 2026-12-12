"""Keep the Now Playing editor attached to its draft across playback changes."""

from __future__ import annotations

from typing import Any


class NowPlayingNoteMixin:
    """A failed save holds only the note field, never the transport readouts."""

    _host: Any
    _note: Any
    _note_caption: Any
    _loaded_key: tuple[str, str] | None
    _note_key: tuple[str, str] | None = None
    _note_original: str = ""
    _note_failure: str | None = None
    _note_title: str = ""

    def _refresh_note(self, key: tuple[str, str] | None, episode: Any, *, full: bool) -> bool:
        if self._note_failure is not None:
            if not full or not self._save_note():
                return False  # Retry on blur or reopen, never on each timer tick.
        elif self._note_key == key:
            if not full or self._note.GetValue().strip() != self._note_original:
                return True  # Reopening this window must not overwrite a draft.
        elif not self._save_note():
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
        if self._save_note() and self._note_key != self._loaded_key:
            self.refresh()

    def _save_note(self) -> bool:
        """A retry always targets the original episode, even after the player moves."""
        if self._note_key is None:
            return True
        from quill.core.podcasts.episode_notes import set_episode_level_note

        text = self._note.GetValue().strip()
        failed = getattr(self, "_note_failure", None)
        caption = getattr(self, "_note_caption", None)
        changed = False
        if text != getattr(self, "_note_original", None):
            try:
                changed = set_episode_level_note(*self._note_key, text)
            except Exception:  # noqa: BLE001 - keep the draft for a deliberate retry
                if failed != text:
                    self._note_failure = text
                    if caption is not None:
                        title = self._note_title.replace("&", "&&") or "the previous episode"
                        caption.SetLabel(
                            f"&Your unsaved note for {title}. Leave the field to retry:"
                        )
                    self._host._announce("Your note could not be saved.")
                return False
        if failed is not None and caption is not None:
            caption.SetLabel("&Your note:")
        self._note_failure = None
        self._note_original = text
        if changed:
            self._host._announce("Note saved." if text else "Note removed.")
        return True
