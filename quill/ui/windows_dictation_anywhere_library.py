"""Your snippets, abbreviations and clips, by voice, in any program (D-8 slice).

"insert snippet sign off", "insert abbreviation addr" and "paste clip three"
work in the editors through their own libraries
(:mod:`quill.ui.windows_dictation_library`). In another program -- QUILL
Transcribe, and Quill Inkwell's Dictate Anywhere -- they work too, because they
only *insert*: nothing in the other program is read. This is the library they
reach there, read from the family's own files, the same ones QUILL uses:

* **snippets** -- QUILL's snippet library (``snippets.json``);
* **abbreviations** -- the shared abbreviation library QUILL and Inkwell use,
  your own entries first and then each subscribed library, as Inkwell orders
  them (insert by voice, IW-TXT-4: :mod:`quill.core.windows_dictation.insert_by_voice`);
* **clips** -- the twelve clip slots (QUILL's Copy Tray, Inkwell's clip
  slots), by number or by the name you gave a slot.

**Insert by voice reads a snapshot.** QUILL Transcribe hands in *voice*, the
snapshot it keeps fresh on a worker thread
(:mod:`quill.core.windows_dictation.voice_library`), so a command said while
dictating never waits on a synced or network folder. Without one (tests, an
older host) the files are read when asked. *off_sentence* set means the
person switched insert by voice off: every insert command says it, types
nothing, and the words said are not typed either.

The controller types the text through the shared external document as one
phrase (``voice_commands._insert_text``), so "scratch that" takes all of it
back, and every target check a dictated phrase gets applies.

A snippet's blanks are asked for by voice (D-8, ``snippet_fill.py``) through
:meth:`AnywhereLibrary.snippet_body`; :meth:`AnywhereLibrary.snippet_text`, with
each blank written "[its name]", is only the fallback. A ``${cursor}`` mark is
dropped: the cursor cannot be moved back inside another program's text without
reading it, so it is left at the end.

The commands that read or show something -- "copy that", "copy all", "show
clips", "show snippets" -- stay QUILL's own (``anywhere.EXTERNAL_COMMANDS``).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

__all__ = ["NOT_READY", "AnywhereLibrary"]

#: Said when the snapshot has not been read yet (the moments after start-up).
NOT_READY = "Your abbreviations and clips are still being read. Say it again in a moment."


def _read_now() -> Any:
    from quill.core import paths
    from quill.core.windows_dictation.voice_library import load_voice_library

    return load_voice_library(paths.app_data_dir())


class AnywhereLibrary:
    """The insert-only half of the editors' library, from the family's files."""

    def __init__(
        self,
        voice: Callable[[], Any] | None = None,
        *,
        off_sentence: str = "",
        program: Callable[[], str] | None = None,
        clipboard: Callable[[], str] | None = None,
    ) -> None:
        self._voice = voice or _read_now
        #: Non-empty when insert by voice is switched off (voice_commands.py says it).
        self.off_sentence = off_sentence
        self._program = program or _program_name
        self._clipboard = clipboard or _clipboard_text

    # -- insert by voice (IW-TXT-4) ------------------------------------------ #

    def insert_abbreviation(self, words: Sequence[str]) -> Any:
        """ "insert abbreviation" and *words*: a :class:`VoiceInsert`."""
        from quill.core.windows_dictation.insert_by_voice import VoiceInsert, abbreviation_insert

        voice = self._voice()
        if voice is None:
            return VoiceInsert(refusal=NOT_READY)
        return abbreviation_insert(voice, words, program=self._program(), clipboard=self._clipboard)

    def insert_clip(self, words: Sequence[str], *, pasting: bool = False) -> Any:
        """ "insert clip" (or "paste clip") and a number or a slot's name."""
        from quill.core.windows_dictation.insert_by_voice import VoiceInsert, clip_insert

        voice = self._voice()
        if voice is None:
            return VoiceInsert(refusal=NOT_READY)
        return clip_insert(voice.slots, words, pasting=pasting)

    def slot_text(self, number: int) -> str | None:
        """Clip *number*'s text, ``""`` when empty, ``None`` when there is no slot."""
        voice = self._voice()
        slots = voice.slots if voice is not None else ()
        slot = next((one for one in slots if one.number == number), None)
        return None if slot is None else slot.text

    def _snippets(self) -> list[Any]:
        from quill.core.snippets import load_snippet_library

        try:
            library = load_snippet_library()
        except Exception:  # noqa: BLE001 - an unreadable library has no snippets
            return []
        return [one for one in library.snippets if one.enabled and one.name]

    def snippet_names(self) -> list[str]:
        return [snippet.name for snippet in self._snippets()]

    def snippet_body(self, name: str) -> str | None:
        """The snippet's own text, blanks and all, for the spoken prompts (D-8)."""
        return next((one.body for one in self._snippets() if one.name == name), None)

    def snippet_text(self, name: str) -> tuple[str, int] | None:
        from quill.ui.windows_dictation_library import snippet_with_blanks

        for snippet in self._snippets():
            if snippet.name == name:
                try:
                    text, _back = snippet_with_blanks(snippet.body)
                except ValueError:
                    return None
                return text, 0  # ${cursor} is dropped outside the editors
        return None

    def _abbreviations(self) -> list[Any]:
        voice = self._voice()
        return list(voice.library.enabled_only()) if voice is not None else []

    def abbreviation_names(self) -> list[str]:
        return [entry.abbreviation for entry in self._abbreviations()]

    def abbreviation_text(self, name: str) -> tuple[str, int] | None:
        from quill.core.abbreviations import resolve_expansion

        entry = next((one for one in self._abbreviations() if one.abbreviation == name), None)
        if entry is None:
            return None
        clipboard = self._clipboard() if "${clipboard}" in entry.expansion else ""
        text, _cursor, _has_cursor = resolve_expansion(entry.expansion, clipboard)
        return text, 0  # ${cursor} is dropped outside the editors

    # Not reachable in another program (anywhere.EXTERNAL_COMMANDS), and safe if asked.
    def copy_all(self) -> None:
        pass

    def copy_text(self, text: str) -> bool:
        del text
        return False

    def show_clips(self) -> None:
        pass

    def show_snippets(self) -> None:
        pass


def _program_name() -> str:
    """The program in front, as an entry's program list names it ("outlook")."""
    try:
        from quill.platform.windows.foreground import foreground_window_info

        name = str(foreground_window_info().process_name or "")
    except Exception:  # noqa: BLE001 - not Windows: an entry for every program still fits
        return ""
    name = name.rsplit("\\", 1)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


def _clipboard_text() -> str:
    """For an abbreviation that writes the clipboard (its ``${clipboard}``)."""
    try:
        import wx

        if not wx.TheClipboard.Open():
            return ""
        try:
            data = wx.TextDataObject()
            return str(data.GetText()) if wx.TheClipboard.GetData(data) else ""
        finally:
            wx.TheClipboard.Close()
    except Exception:  # noqa: BLE001 - no clipboard is an empty one
        return ""
