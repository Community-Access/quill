"""The clipboard history service: the one object Inkwell's UI talks to.

It owns the config, the encrypted store, the marks, paste in order, append
mode and the clip slots, and answers every command with the text to paste
(if any) and **one sentence** for the UI to announce. It never speaks, never
pastes keystrokes and never opens a window: the UI routes the sentence through
the announcement service (so it is brailled too) and delivers text with
:mod:`quill.platform.windows.text_transaction`, telling the service about the
clipboard write so the history does not record it (:meth:`note_own_write`).

**Off until turned on.** Turning it off forgets everything, on disk and in
memory (:meth:`set_enabled`), because "off" that keeps a file of everything
once copied is not off.

The clipboard itself is a :class:`ClipboardPort` the caller supplies
(:class:`quill.platform.windows.clipboard_history_windows.WindowsHistoryClipboard`
on Windows), so every rule here is testable without touching the machine's
clipboard.

Pure and wx-free. Thread-safe: :meth:`on_clipboard_change` is called from the
listener thread.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from quill.core.clip_library import combine_texts
from quill.core.clipboard_history import commands
from quill.core.clipboard_history.append import AppendMode, cleared_sentence, speak_sentence
from quill.core.clipboard_history.clipman import ClipmanEntry
from quill.core.clipboard_history.config import (
    ClipboardHistoryConfig,
    load_config,
    save_config,
)
from quill.core.clipboard_history.images import dib_dimensions
from quill.core.clipboard_history.keys import KeyClash, find_key_clashes
from quill.core.clipboard_history.model import EntryKind, HistoryEntry, spoken_summary
from quill.core.clipboard_history.privacy import (
    CaptureContext,
    ClipboardCapture,
    SkipReason,
    screen,
)
from quill.core.clipboard_history.sequence import MarkList, SequenceStep, SequentialPaste
from quill.core.clipboard_history.slots import (
    ClipSlots,
    SlotPaste,
    TrayLike,
    empty_recent_sentence,
    recent_sentence,
)
from quill.core.clipboard_history.store import HISTORY_FILENAME, HistoryStore, Protector

__all__ = [
    "CLIPMAN_QUESTION",
    "CaptureOutcome",
    "ClipboardHistoryService",
    "ClipboardPort",
    "PasteOffer",
]

#: Asked once when the history is turned on while Clipman is running (Part 1).
CLIPMAN_QUESTION = (
    "Clipman is keeping your clipboard history. Keep using Clipman, or let Inkwell keep it too?"
)

#: How many own writes are remembered: enough for a burst of pastes.
_OWN_WRITES_KEPT = 32


class ClipboardPort(Protocol):
    """The machine's clipboard, as the service needs it."""

    def read_text(self) -> str | None:
        """The clipboard's text; ``""`` when it holds none, None when it cannot be opened."""
        ...

    def write_text(self, text: str) -> int:
        """Put *text* on the clipboard; the sequence number after, or 0 on failure."""
        ...

    def clear(self) -> bool: ...


class ImageClipboardPort(Protocol):
    """A clipboard that can also take a picture back (Windows' does; a test's may not)."""

    def write_image(self, dib: bytes) -> int:
        """Put a device-independent bitmap on the clipboard; the sequence after, or 0."""
        ...


_NOT_COPIED = "Could not copy. Another program is using the clipboard; try again."


@dataclass(frozen=True, slots=True)
class CaptureOutcome:
    """What one clipboard change did."""

    recorded: bool
    reason: SkipReason | None = None
    entry: HistoryEntry | None = None
    #: True when append mode wrote the joined text back to the clipboard.
    appended: bool = False


@dataclass(frozen=True, slots=True)
class PasteOffer:
    """Text for the UI to paste (``""`` for nothing) and the sentence to announce."""

    text: str
    sentence: str
    entry_id: str = ""
    #: True when the entry is a picture, already put on the clipboard, so the
    #: UI pastes it with Ctrl+V rather than as text.
    image: bool = False

    def __repr__(self) -> str:
        return f"PasteOffer(<{len(self.text)} characters>, entry={self.entry_id!r})"


class ClipboardHistoryService:
    """Clipboard history, paste recent, paste in order, append mode and clip slots."""

    def __init__(
        self,
        data_dir: Path,
        *,
        protector: Protector | None,
        clipboard: ClipboardPort | None = None,
        tray: TrayLike | None = None,
        config: ClipboardHistoryConfig | None = None,
        clock: Callable[[], int] | None = None,
    ) -> None:
        self._data_dir = data_dir
        self._config = config if config is not None else load_config(data_dir)
        self._clipboard = clipboard
        self._slots = ClipSlots(tray) if tray is not None else None
        self._lock = threading.RLock()
        self._store = HistoryStore(
            data_dir / HISTORY_FILENAME,
            protector,
            max_entries=self._config.max_entries,
            keep_days=self._config.keep_days,
            clock=clock,
        )
        if not self._config.enabled and len(self._store):
            # A history file left by a build that crashed while turning off.
            self._store.wipe()
        self._marks = MarkList()
        self._sequence = SequentialPaste()
        self._append = AppendMode()
        self._own_writes: list[int] = []
        self._paused = False

    # -- state --

    @property
    def config(self) -> ClipboardHistoryConfig:
        return self._config

    @property
    def store(self) -> HistoryStore:
        return self._store

    @property
    def marks(self) -> MarkList:
        return self._marks

    @property
    def append_mode_on(self) -> bool:
        return self._append.on

    @property
    def paste_in_order_active(self) -> bool:
        return self._sequence.active

    @property
    def paused(self) -> bool:
        return self._paused

    def update_config(self, config: ClipboardHistoryConfig) -> None:
        """Apply and save *config*; turning the history off wipes it."""
        with self._lock:
            was_on = self._config.enabled
            self._config = config
            save_config(self._data_dir, config)
            self._store.set_limits(max_entries=config.max_entries, keep_days=config.keep_days)
            if was_on and not config.enabled:
                self._forget_everything()

    def set_enabled(self, on: bool) -> str:
        """Turn the history on or off; the sentence says what that means."""
        self.update_config(self._config.with_changes(enabled=on))
        if on:
            where = "" if self._store.persistent else " It is kept until Inkwell closes."
            return "Clipboard history on. What you copy is kept from now on." + where
        return "Clipboard history off. Everything it kept has been deleted."

    def _forget_everything(self) -> None:
        self._store.wipe()
        self._marks.clear()
        self._sequence.stop()
        self._append.turn_off()

    def pause(self) -> None:
        """Stop recording for a while (dictation, expansion) without forgetting."""
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    def needs_clipman_question(self, clipman_running: bool) -> bool:
        """Whether turning history on must first ask :data:`CLIPMAN_QUESTION`."""
        return clipman_running and self._config.clipman_choice == ""

    def answer_clipman_question(self, keep_inkwell_too: bool) -> str:
        """Record the answer. The default, keeping Clipman only, leaves history off."""
        if keep_inkwell_too:
            self.update_config(self._config.with_changes(clipman_choice="both"))
            return self.set_enabled(True)
        self.update_config(self._config.with_changes(clipman_choice="clipman", enabled=False))
        return "Clipman keeps your clipboard history. Inkwell's history stays off."

    # -- own writes --

    def note_own_write(self, sequence: int) -> None:
        """Remember that clipboard change *sequence* was Inkwell's own write."""
        if sequence <= 0:
            return
        with self._lock:
            self._own_writes.append(sequence)
            del self._own_writes[:-_OWN_WRITES_KEPT]

    def note_own_writes(self, before: int, after: int) -> None:
        """Every clipboard change from just after *before* up to *after* was Inkwell's.

        A paste through :mod:`quill.platform.windows.text_transaction` borrows
        the clipboard and puts the old content back: two changes the history
        must not record. The caller reads the sequence number before and after.
        """
        if before <= 0 or after <= before:
            return
        for sequence in range(max(before + 1, after - _OWN_WRITES_KEPT + 1), after + 1):
            self.note_own_write(sequence)

    def copy_text(self, text: str, what: str = "") -> str:
        """Put *text* on the clipboard as Inkwell's own write; the sentence says so."""
        if not text:
            return "There is nothing to copy."
        if not self._write(text):
            return "Could not copy. Another program is using the clipboard; try again."
        return f"Copied {what}." if what else "Copied."

    def is_own_write(self, sequence: int) -> bool:
        with self._lock:
            return sequence > 0 and sequence in self._own_writes

    def _write(self, text: str) -> bool:
        if self._clipboard is None:
            return False
        sequence = self._clipboard.write_text(text)
        self.note_own_write(sequence)
        return sequence > 0

    # -- recording --

    def on_clipboard_change(
        self, capture: ClipboardCapture, context: CaptureContext
    ) -> CaptureOutcome:
        """Decide about one clipboard change, keep it if allowed, and append if on."""
        with self._lock:
            own = context.own_write or self.is_own_write(capture.sequence)
            if own and not context.own_write:
                context = CaptureContext(
                    owner_process=context.owner_process,
                    foreground_process=context.foreground_process,
                    foreground_title=context.foreground_title,
                    foreground_class=context.foreground_class,
                    password_field=context.password_field,
                    marked_private=context.marked_private,
                    own_write=True,
                )
            appended = False
            if (
                self._append.on
                and not own
                and capture.text
                and not capture.files
                and screen(capture, context, self._config, ignore_switch=True) is None
            ):
                # Only a copy the history could keep is joined: a password
                # manager's copy must not be carried along into the next paste.
                joined = self._append.join(capture.text, self._config.append_separator)
                appended = joined != capture.text and self._write(joined)
            reason = screen(capture, context, self._config, paused=self._paused)
            if reason is not None:
                return CaptureOutcome(recorded=False, reason=reason, appended=appended)
            source = context.owner_process or context.foreground_process
            if capture.image:
                width, height = dib_dimensions(capture.image) or (0, 0)
                added = self._store.add_image(
                    capture.image, width=width, height=height, source_program=source
                )
                if added is None:
                    return CaptureOutcome(recorded=False, appended=appended)
                return CaptureOutcome(recorded=True, entry=added.entry, appended=appended)
            if capture.files:
                result = self._store.add(
                    "\n".join(capture.files),
                    kind=EntryKind.FILES,
                    files=capture.files,
                    source_program=source,
                )
            else:
                result = self._store.add(capture.text, source_program=source)
            return CaptureOutcome(recorded=True, entry=result.entry, appended=appended)

    # -- paste recent --

    def paste_recent(self, position: int) -> PasteOffer:
        """The *position*-th most recent entry (1 = newest) and what to say."""
        if not self._config.enabled:
            return PasteOffer("", empty_recent_sentence(position, 0, enabled=False))
        entry = self._store.recent(position)
        if entry is None:
            return PasteOffer("", empty_recent_sentence(position, len(self._store), enabled=True))
        self._store.touch(entry.entry_id)
        if entry.kind is EntryKind.IMAGE:
            copied, sentence = self.copy_image(entry.entry_id)
            said = recent_sentence(position, entry) if copied else sentence
            return PasteOffer("", said, entry.entry_id, image=copied)
        return PasteOffer(entry.text, recent_sentence(position, entry), entry.entry_id)

    def entry_text(self, entry_id: str) -> PasteOffer:
        """An entry from the history list, for Paste or Copy."""
        entry = self._store.get(entry_id)
        if entry is None:
            return PasteOffer("", "That entry is no longer in the history.")
        self._store.touch(entry_id)
        return PasteOffer(entry.text, spoken_summary(entry), entry_id)

    def copy_image(self, entry_id: str) -> tuple[bool, str]:
        """Put a picture entry back on the clipboard; whether it went, and what to say."""
        entry = self._store.get(entry_id)
        data = self._store.image_data(entry_id)
        if entry is None or data is None:
            return False, "That picture is no longer in the history."
        write = getattr(self._clipboard, "write_image", None)
        if write is None:
            return False, "Pictures cannot be put on the clipboard here."
        sequence = int(write(data))
        self.note_own_write(sequence)
        if sequence <= 0:
            return False, _NOT_COPIED
        self._store.touch(entry_id)
        return True, f"Copied: {spoken_summary(entry)}"

    def copy_back(self, entry_id: str) -> str:
        """Put an entry back on the clipboard (as Inkwell's own write)."""
        entry = self._store.get(entry_id)
        if entry is not None and entry.kind is EntryKind.IMAGE:
            return self.copy_image(entry_id)[1]
        offer = self.entry_text(entry_id)
        if not offer.text:
            return offer.sentence
        if not self._write(offer.text):
            return "Could not copy. Another program is using the clipboard; try again."
        return f"Copied: {offer.sentence}"

    # -- the history list --

    def set_pinned(self, entry_id: str, pinned: bool) -> str:
        if not self._store.set_pinned(entry_id, pinned):
            return "That entry is no longer in the history."
        return "Pinned. It is kept until you unpin it." if pinned else "Unpinned."

    def rename(self, entry_id: str, name: str) -> str:
        if not self._store.rename(entry_id, name):
            return "That entry is no longer in the history."
        return f"Named {name.strip()}." if name.strip() else "Name removed."

    def delete(self, entry_id: str) -> str:
        if not self._store.delete(entry_id):
            return "That entry is no longer in the history."
        self._marks.forget([entry_id])
        return "Deleted."

    def clear_all(self, *, keep_pinned: bool = False) -> str:
        removed = self._store.clear(keep_pinned=keep_pinned)
        if not keep_pinned:
            self._marks.clear()
        else:
            live = {entry.entry_id for entry in self._store.entries()}
            self._marks.forget([i for i in self._marks.ids() if i not in live])
        if removed == 0:
            return "The clipboard history was already empty."
        noun = "entry" if removed == 1 else "entries"
        kept = " Pinned entries were kept." if keep_pinned else ""
        return f"Cleared {removed} {noun}.{kept}"

    def search(self, query: str) -> list[HistoryEntry]:
        return self._store.search(query)

    # -- marks and paste in order --

    def mark(self, entry_id: str) -> str:
        entry = self._store.get(entry_id)
        if entry is None:
            return "That entry is no longer in the history."
        if entry.kind is EntryKind.IMAGE:
            return "A picture cannot be marked: Paste in Order and Combine work on text."
        return self._marks.mark(entry_id)

    def unmark(self, entry_id: str) -> str:
        return self._marks.unmark(entry_id)

    def clear_marks(self) -> str:
        return self._marks.clear()

    def _marked_texts(self) -> list[str]:
        texts = []
        for entry_id in self._marks.ids():
            entry = self._store.get(entry_id)
            if entry is not None:
                texts.append(entry.text)
        return texts

    def start_paste_in_order(self) -> str:
        """Begin pasting the marked entries one per paste; the start sentence."""
        return self._sequence.start(self._marked_texts())

    def paste_next_marked(self) -> SequenceStep | None:
        """The next marked text and its "2 of 5", or None when the run is over."""
        return self._sequence.next()

    def stop_paste_in_order(self) -> str:
        return self._sequence.stop()

    def combine_marked(self, separator: str | None = None) -> str:
        """The marked entries joined into one text, in the order they were marked."""
        chosen = self._config.combine_separator if separator is None else separator
        return combine_texts(self._marked_texts(), chosen)

    # -- append, speak, clear --

    def toggle_append_mode(self) -> str:
        if self._append.on:
            return self._append.turn_off()
        current = ""
        if self._clipboard is not None:
            current = self._clipboard.read_text() or ""
        return self._append.turn_on(current, self._config.append_separator)

    def after_paste(self) -> str:
        """Called by the UI after an Inkwell paste: clears the clipboard if chosen."""
        if not self._config.clear_after_paste:
            return ""
        self._append.reset()
        if self._clipboard is not None and self._clipboard.clear():
            return "Clipboard cleared after pasting."
        return ""

    def speak_clipboard(self) -> str:
        if self._clipboard is None:
            return "The clipboard cannot be read here."
        text = self._clipboard.read_text()
        if text is None:
            return "Could not read the clipboard. Another program is using it; try again."
        return speak_sentence(text)

    def clear_clipboard(self) -> str:
        ok = self._clipboard is not None and self._clipboard.clear()
        if ok:
            self._append.reset()
        return cleared_sentence(ok)

    # -- clip slots --

    def _slots_or_none(self) -> ClipSlots | None:
        return self._slots

    def store_slot(self, number: int, text: str | None = None) -> str:
        """Store *text* (the clipboard's text when None) in clip slot *number*."""
        slots = self._slots_or_none()
        if slots is None:
            return "Clip slots are not available here."
        if text is None:
            text = (self._clipboard.read_text() if self._clipboard is not None else "") or ""
        return slots.store(number, text)

    def paste_slot(self, number: int) -> SlotPaste:
        slots = self._slots_or_none()
        if slots is None:
            return SlotPaste("", "Clip slots are not available here.")
        return slots.paste(number)

    def speak_slot(self, number: int) -> str:
        slots = self._slots_or_none()
        return slots.speak(number) if slots is not None else "Clip slots are not available here."

    # -- keys --

    def key_bindings(self) -> dict[str, str]:
        """Command id -> chord for every live key (for RegisterHotKey)."""
        return commands.key_bindings(self._config)

    def command_for_key(self, chord: str) -> str:
        return commands.command_for_key(self._config, chord)

    def key_clashes(
        self,
        config: ClipboardHistoryConfig | None = None,
        *,
        taken_elsewhere: Callable[[str], bool | None] | None = None,
        held_by_us: Iterable[str] = (),
        reserved: Mapping[str, str] | None = None,
    ) -> list[KeyClash]:
        """Problems with *config*'s keys (the current config when None)."""
        chosen = config if config is not None else self._config
        return find_key_clashes(
            commands.key_bindings(chosen, live_only=False),
            labels=commands.COMMAND_LABELS,
            reserved=reserved,
            taken_elsewhere=taken_elsewhere,
            held_by_us=held_by_us,
        )

    # -- Clipman --

    def import_clipman(self, entries: Sequence[ClipmanEntry]) -> str:
        """Bring Clipman entries into the history, names, groups and pins kept."""
        if not self._config.enabled:
            return "Turn on clipboard history first; it is off, so nothing was imported."
        added = 0
        for entry in reversed(list(entries)):  # oldest first, so the newest ends on top
            result = self._store.add(
                entry.text,
                name=entry.name,
                origin="clipman",
                group=entry.group,
                pinned=entry.pinned,
                source_program="clipman.exe",
            )
            added += int(result.added)
        if not entries:
            return "Clipman had no entries to import."
        noun = "entry" if added == 1 else "entries"
        repeats = len(entries) - added
        verb = "was" if repeats == 1 else "were"
        extra = f" {repeats} {verb} already in the history." if repeats else ""
        return f"Imported {added} Clipman {noun}.{extra}"

    @staticmethod
    def clipman_view(entries: Sequence[ClipmanEntry]) -> list[HistoryEntry]:
        """Clipman's entries as history rows for the live view; nothing is stored."""
        return [
            HistoryEntry(
                entry_id=f"clipman:{entry.entry_id or index}",
                kind=EntryKind.TEXT,
                text=entry.text,
                created_ms=entry.created_ms,
                last_used_ms=entry.last_used_ms,
                name=entry.name,
                pinned=entry.pinned,
                origin="clipman",
                group=entry.group,
            )
            for index, entry in enumerate(entries)
        ]
