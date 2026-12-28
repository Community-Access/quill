"""Bounded clipboard borrowing for explicit external-text operations.

This module owns only operation-scoped clipboard state. It does not read a
clipboard manager's history and it does not require one to be running. A
sequence-number change between write and restore means another application may
own the clipboard, so restoration is refused rather than overwriting newer
content.

Two promises protect what the user had on the clipboard before the borrow
(#2417): the snapshot carries **every** format that can be copied as bytes
(a picture, copied files, rich text), and when the clipboard holds one that
cannot be carried the transaction refuses (``UNSUPPORTED``) before it touches
anything, rather than emptying the clipboard and putting back less. And the
borrowed text is written with the do-not-record markers (#2426), so Windows
clipboard history and the cloud clipboard never keep a private passage; the
restore write is the user's own content again and stays plain.

Windows-only, wx-free.
"""

from __future__ import annotations

import ctypes
import html as _html
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from quill.core.external_text import TargetSnapshot, TextCapability
from quill.core.private_clipboard import PRIVATE_MARKER_PAYLOADS

__all__ = [
    "CF_UNICODETEXT",
    "ClipboardItem",
    "ClipboardOutcome",
    "ClipboardPort",
    "ClipboardSnapshot",
    "ClipboardStatus",
    "ClipboardTransaction",
    "PasteWait",
    "WindowsClipboardPort",
]

CF_UNICODETEXT = 13
_DEFAULT_MAX_BYTES = 1024 * 1024
_DEFAULT_MAX_ATTEMPTS = 5
_DEFAULT_RETRY_DELAY_S = 0.02
_PASTE_POLL_S = 0.02

_CF_TEXT = 1
_CF_BITMAP = 2
_CF_METAFILEPICT = 3
_CF_OEMTEXT = 7
_CF_DIB = 8
_CF_PALETTE = 9
_CF_ENHMETAFILE = 14
_CF_DIBV5 = 17
_CF_OWNERDISPLAY = 0x0080
#: ``CF_DSPTEXT`` .. ``CF_DSPENHMETAFILE``: private display twins of the above.
_CF_DSP_RANGE = range(0x0081, 0x008F)
#: ``CF_GDIOBJFIRST`` .. ``CF_GDIOBJLAST``: GDI handles, not memory.
_CF_GDIOBJ_RANGE = range(0x0300, 0x0400)

#: Formats whose clipboard value is a handle to a GDI/metafile object rather
#: than a block of memory; they cannot be copied as bytes and put back.
_HANDLE_FORMATS = frozenset({_CF_METAFILEPICT, _CF_PALETTE, _CF_ENHMETAFILE, _CF_OWNERDISPLAY})


class ClipboardStatus(StrEnum):
    """Outcome of one bounded clipboard transaction step."""

    READY = "ready"
    UNAVAILABLE = "unavailable"
    #: The clipboard holds a format that cannot be carried and put back, so it
    #: was left completely alone (#2417).
    UNSUPPORTED = "unsupported"
    TOO_LARGE = "too_large"
    CHANGED = "changed"
    WRITTEN = "written"
    RESTORED = "restored"
    TIMEOUT = "timeout"
    FAILED = "failed"


class PasteWait(StrEnum):
    """How the wait for a target to take a paste ended (#4700 / #3467)."""

    #: The target was seen to take the paste: restoring now is safe.
    CONSUMED = "consumed"
    #: The clipboard no longer holds our payload: someone copied something.
    CLIPBOARD_CHANGED = "clipboard_changed"
    CANCELLED = "cancelled"
    #: The bounded settle time passed with no sign the target read it.
    UNCONFIRMED = "unconfirmed"


@dataclass(frozen=True, slots=True)
class ClipboardItem:
    """One clipboard format captured as bounded bytes."""

    format_id: int
    data: bytes


@dataclass(frozen=True, slots=True)
class ClipboardSnapshot:
    """Clipboard formats and ownership facts captured at one instant."""

    items: tuple[ClipboardItem, ...]
    sequence_number: int
    owner: int = 0
    #: False when the clipboard holds something the snapshot could not carry
    #: (a handle-only format, or more than the byte bound). Restoring such a
    #: snapshot would lose data, so the transaction refuses to start.
    complete: bool = True

    def item(self, format_id: int) -> ClipboardItem | None:
        """Return the captured item for *format_id*, if present."""
        return next((item for item in self.items if item.format_id == format_id), None)


@dataclass(frozen=True, slots=True)
class ClipboardOutcome:
    """Document-safe status for one clipboard transaction."""

    status: ClipboardStatus
    paste_completed: bool = False


class ClipboardPort(Protocol):
    """Small clipboard boundary used by the transaction and its tests."""

    def capture(self, format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        """Capture requested formats, or return None when unavailable.

        An empty *format_ids* means every copyable format on the clipboard; the
        snapshot says ``complete=False`` when one could not be carried.
        """
        ...

    def current_sequence(self) -> int:
        """Return the current OS clipboard sequence number."""
        ...

    def current_owner(self) -> int:
        """Return the current clipboard owner handle, when available."""
        ...

    def write(self, items: Sequence[ClipboardItem]) -> bool:
        """Replace clipboard contents with the supplied formats.

        A port may also offer ``write_private(items)``: the same write, marked
        do-not-record for clipboard history and the cloud clipboard. The
        transaction uses it for the borrowed text when it is there.
        """
        ...


class ClipboardTransaction:
    """Borrow the clipboard for one explicit paste and restore it safely."""

    def __init__(
        self,
        clipboard: ClipboardPort,
        *,
        format_ids: Sequence[int] = (),
        max_bytes: int = _DEFAULT_MAX_BYTES,
        timeout_s: float = 1.0,
        max_attempts: int = _DEFAULT_MAX_ATTEMPTS,
        retry_delay_s: float = _DEFAULT_RETRY_DELAY_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._clipboard = clipboard
        self._format_ids = tuple(int(format_id) for format_id in format_ids)
        self._max_bytes = max(0, int(max_bytes))
        self._timeout_s = max(0.0, float(timeout_s))
        self._max_attempts = max(1, int(max_attempts))
        self._retry_delay_s = max(0.0, float(retry_delay_s))
        self._clock = clock
        self._before: ClipboardSnapshot | None = None
        self._written_sequence: int | None = None
        self._written_owner: int | None = None
        self._started_at = 0.0

    @property
    def snapshot(self) -> ClipboardSnapshot | None:
        """The pre-operation snapshot, when capture succeeded."""
        return self._before

    @property
    def has_written(self) -> bool:
        """Whether this transaction may have replaced clipboard contents."""
        return self._written_sequence is not None

    def capture(self) -> ClipboardOutcome:
        """Capture the current clipboard before changing it."""
        self._started_at = self._clock()
        for attempt in range(self._max_attempts):
            snapshot = self._clipboard.capture(self._format_ids, max_bytes=self._max_bytes)
            if snapshot is not None:
                if not snapshot.complete:
                    return ClipboardOutcome(ClipboardStatus.UNSUPPORTED)
                if self._expired():
                    return ClipboardOutcome(ClipboardStatus.TIMEOUT)
                self._before = snapshot
                self._written_sequence = None
                self._written_owner = None
                return ClipboardOutcome(ClipboardStatus.READY)
            if self._expired():
                return ClipboardOutcome(ClipboardStatus.TIMEOUT)
            if attempt + 1 < self._max_attempts:
                self._retry_sleep()
        return ClipboardOutcome(ClipboardStatus.UNAVAILABLE)

    def write_text(self, text: str, *, html: bytes = b"") -> ClipboardOutcome:
        """Write bounded Unicode text after checking the captured sequence.

        *html* is an ``HTML Format`` payload (:func:`quill.io.picture_clipboard.cf_html`)
        written beside the text, for a target that pastes formatting; a program
        that does not read HTML still pastes the plain text.
        """
        if self._before is None:
            captured = self.capture()
            if captured.status is not ClipboardStatus.READY:
                return captured
        if self._expired():
            return ClipboardOutcome(ClipboardStatus.TIMEOUT)
        encoded = _encode_unicode_text(text)
        if len(encoded) + len(html) > self._max_bytes:
            return ClipboardOutcome(ClipboardStatus.TOO_LARGE)
        items = [ClipboardItem(CF_UNICODETEXT, encoded)]
        html_format = html_format_id() if html else 0
        if html_format:
            items.append(ClipboardItem(html_format, html))
        before = self._before
        if not self._sequence_matches(before):
            return ClipboardOutcome(ClipboardStatus.CHANGED)
        write = getattr(self._clipboard, "write_private", None) or self._clipboard.write
        for attempt in range(self._max_attempts):
            if not write(tuple(items)):
                sequence = self._clipboard.current_sequence()
                if sequence > 0 and sequence != before.sequence_number:
                    self._written_sequence = sequence
                    self._written_owner = self._clipboard.current_owner()
                    return ClipboardOutcome(ClipboardStatus.FAILED)
                if self._expired():
                    return ClipboardOutcome(ClipboardStatus.TIMEOUT)
                if attempt + 1 < self._max_attempts:
                    self._retry_sleep()
                    continue
                return ClipboardOutcome(ClipboardStatus.FAILED)
            sequence = self._clipboard.current_sequence()
            if sequence <= 0:
                return ClipboardOutcome(ClipboardStatus.FAILED)
            self._written_sequence = sequence
            self._written_owner = self._clipboard.current_owner()
            return ClipboardOutcome(ClipboardStatus.WRITTEN)
        return ClipboardOutcome(ClipboardStatus.FAILED)

    def paste_and_restore(self, text: str, paste: Callable[[], bool]) -> ClipboardOutcome:
        """Write *text*, invoke one paste action, and safely restore state."""
        written = self.write_text(text)
        if written.status is not ClipboardStatus.WRITTEN:
            if self.has_written:
                restored = self.restore()
                if restored.status is not ClipboardStatus.RESTORED:
                    return restored
            return written
        try:
            paste_completed = bool(paste())
        except Exception:  # noqa: BLE001
            paste_completed = False
        timed_out = self._expired()
        restored = self.restore()
        if restored.status is not ClipboardStatus.RESTORED:
            return ClipboardOutcome(restored.status, paste_completed)
        if timed_out:
            return ClipboardOutcome(ClipboardStatus.TIMEOUT, paste_completed)
        if not paste_completed:
            return ClipboardOutcome(ClipboardStatus.FAILED)
        return ClipboardOutcome(ClipboardStatus.RESTORED, True)

    def still_owns_payload(self) -> bool:
        """Whether our borrowed payload still owns the clipboard."""
        return self.has_written and self._written_state_matches()

    def restore(self) -> ClipboardOutcome:
        """Restore the original formats only if the transaction still owns it.

        Written marked do-not-record when the port can (IW-CLIP-4): the old text
        coming back is not a new copy, so neither Windows' clipboard history,
        Clipman nor Inkwell's own history records it again and moves it to the top.
        """
        if self._before is None or self._written_sequence is None:
            return ClipboardOutcome(ClipboardStatus.UNAVAILABLE)
        if not self._written_state_matches():
            return ClipboardOutcome(ClipboardStatus.CHANGED)
        write = getattr(self._clipboard, "write_private", None) or self._clipboard.write
        for attempt in range(self._max_attempts):
            if write(self._before.items):
                return ClipboardOutcome(ClipboardStatus.RESTORED)
            if not self._written_state_matches():
                return ClipboardOutcome(ClipboardStatus.CHANGED)
            if attempt + 1 < self._max_attempts:
                self._retry_sleep()
        return ClipboardOutcome(ClipboardStatus.FAILED)

    def wait_for_paste(
        self,
        consumed: Callable[[], bool] | None,
        cancelled: Callable[[], bool] | None,
        settle_s: float,
        sleep: Callable[[float], None],
    ) -> PasteWait:
        """Wait, bounded, until the target has taken the paste, and say how it ended.

        Ctrl+V is only a request: the target reads the clipboard when its message
        loop reaches it, so restoring straight after sending hands it the person's
        old clipboard instead. Ends early when ``consumed`` sees the target take
        the paste, when the clipboard no longer holds our payload (the person
        copied something; :meth:`restore` then leaves it alone), or on
        cancellation. Otherwise it ends ``UNCONFIRMED`` once *settle_s* has
        passed -- which the caller must report as unconfirmed, never as success.
        A landed paste is checked first, so it is never reported as cancelled.
        """
        deadline = self._clock() + max(0.0, settle_s)
        while True:
            if consumed is not None:
                try:
                    if consumed():
                        return PasteWait.CONSUMED
                except Exception:  # noqa: BLE001 - a broken probe is "cannot tell"
                    pass
            if cancelled is not None and cancelled():
                return PasteWait.CANCELLED
            if not self.payload_still_current():
                return PasteWait.CLIPBOARD_CHANGED
            if self._clock() >= deadline:
                return PasteWait.UNCONFIRMED
            sleep(_PASTE_POLL_S)

    def payload_still_current(self) -> bool:
        """Whether the payload we wrote is still what the clipboard holds.

        False once the person (or another program) copied something since: that
        content is theirs and :meth:`restore` will leave it alone.
        """
        return self.has_written and self._written_state_matches()

    def _sequence_matches(self, snapshot: ClipboardSnapshot | None) -> bool:
        if snapshot is None:
            return False
        current = self._clipboard.current_sequence()
        if current <= 0 or current != snapshot.sequence_number:
            return False
        if snapshot.owner:
            return self._clipboard.current_owner() == snapshot.owner
        return True

    def _written_state_matches(self) -> bool:
        current = self._clipboard.current_sequence()
        if current <= 0 or current != self._written_sequence:
            return False
        if self._written_owner:
            return self._clipboard.current_owner() == self._written_owner
        return True

    def _expired(self) -> bool:
        return self._clock() - self._started_at > self._timeout_s

    def _retry_sleep(self) -> None:
        if self._retry_delay_s > 0:
            time.sleep(self._retry_delay_s)


class WindowsClipboardPort:
    """Best-effort pywin32 clipboard port with bounded reads."""

    def capture(self, format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        try:
            import win32clipboard  # noqa: PLC0415 - optional Windows dependency
        except ImportError:
            return None

        start_sequence = _clipboard_sequence()
        owner = _clipboard_owner()
        items: list[ClipboardItem] = []
        total = 0
        complete = True
        try:
            win32clipboard.OpenClipboard()
            try:
                if not format_ids:
                    items, complete = _capture_every_format(win32clipboard, max_bytes)
                for format_id in format_ids:
                    if not win32clipboard.IsClipboardFormatAvailable(int(format_id)):
                        continue
                    value = win32clipboard.GetClipboardData(int(format_id))
                    data = _clipboard_value_bytes(int(format_id), value)
                    if data is None or len(data) > max_bytes - total:
                        return None
                    items.append(ClipboardItem(int(format_id), data))
                    total += len(data)
            finally:
                win32clipboard.CloseClipboard()
        except Exception:  # noqa: BLE001
            return None
        end_sequence = _clipboard_sequence()
        if start_sequence <= 0 or end_sequence <= 0 or start_sequence != end_sequence:
            return None
        return ClipboardSnapshot(tuple(items), end_sequence, owner, complete)

    def current_sequence(self) -> int:
        return _clipboard_sequence()

    def current_owner(self) -> int:
        return _clipboard_owner()

    def write(self, items: Sequence[ClipboardItem]) -> bool:
        return self._write(items, private=False)

    def write_private(self, items: Sequence[ClipboardItem]) -> bool:
        """Write *items* marked do-not-record (history, cloud, monitors) (#2426)."""
        return self._write(items, private=True)

    def _write(self, items: Sequence[ClipboardItem], *, private: bool) -> bool:
        try:
            import win32clipboard  # noqa: PLC0415 - optional Windows dependency
        except ImportError:
            return False
        try:
            win32clipboard.OpenClipboard()
            try:
                win32clipboard.EmptyClipboard()
                for item in items:
                    value = _clipboard_value_for_write(item)
                    win32clipboard.SetClipboardData(item.format_id, value)
                if private:
                    for name, payload in PRIVATE_MARKER_PAYLOADS:
                        try:
                            marker = win32clipboard.RegisterClipboardFormat(name)
                            win32clipboard.SetClipboardData(marker, payload)
                        except Exception:  # noqa: BLE001 - a missing marker must not fail the paste
                            continue
            finally:
                win32clipboard.CloseClipboard()
            return True
        except Exception:  # noqa: BLE001
            return False


def _capture_every_format(
    win32clipboard: object, max_bytes: int
) -> tuple[list[ClipboardItem], bool]:
    """Every copyable format on the open clipboard, and whether none was left out.

    Formats Windows synthesizes from another (plain text from Unicode text, a
    bitmap from a DIB) are skipped: they come back by themselves when the real
    one is set. A handle-only format, or more bytes than *max_bytes*, makes the
    snapshot incomplete -- the caller then refuses rather than restore less.
    """
    api = win32clipboard
    available: list[int] = []
    format_id = 0
    while True:
        format_id = int(api.EnumClipboardFormats(format_id))  # type: ignore[attr-defined]
        if not format_id:
            break
        available.append(format_id)
    present = set(available)
    items: list[ClipboardItem] = []
    total = 0
    for format_id in available:
        if format_id in (_CF_TEXT, _CF_OEMTEXT) and CF_UNICODETEXT in present:
            continue
        if format_id == _CF_BITMAP and present & {_CF_DIB, _CF_DIBV5}:
            continue
        if (
            format_id in _HANDLE_FORMATS
            or format_id in _CF_DSP_RANGE
            or format_id in _CF_GDIOBJ_RANGE
            or format_id == _CF_BITMAP
        ):
            return items, False
        try:
            if format_id == CF_UNICODETEXT:
                data = _clipboard_value_bytes(
                    format_id,
                    api.GetClipboardData(format_id),  # type: ignore[attr-defined]
                )
            else:
                data = _read_global_bytes(
                    int(api.GetClipboardDataHandle(format_id)),  # type: ignore[attr-defined]
                    max_bytes - total,
                )
        except Exception:  # noqa: BLE001
            return items, False
        if data is None or len(data) > max_bytes - total:
            return items, False
        items.append(ClipboardItem(format_id, data))
        total += len(data)
    return items, True


def _read_global_bytes(handle: int, limit: int) -> bytes | None:
    """Copy the memory block behind a clipboard *handle*; None past *limit*."""
    if not handle:
        return None
    kernel32 = ctypes.windll.kernel32
    kernel32.GlobalSize.restype = ctypes.c_size_t
    kernel32.GlobalSize.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    size = int(kernel32.GlobalSize(handle))
    if size > limit:
        return None
    pointer = kernel32.GlobalLock(handle)
    if not pointer:
        return None
    try:
        return ctypes.string_at(pointer, size)
    finally:
        kernel32.GlobalUnlock(handle)


def _clipboard_sequence() -> int:
    try:
        return int(ctypes.windll.user32.GetClipboardSequenceNumber())
    except Exception:  # noqa: BLE001
        return 0


def _clipboard_owner() -> int:
    try:
        return int(ctypes.windll.user32.GetClipboardOwner() or 0)
    except Exception:  # noqa: BLE001
        return 0


def rich_payload(target: TargetSnapshot, html: str, trailing_text: str = "") -> bytes:
    """The ``HTML Format`` bytes to paste beside the text, or ``b""`` for plain text.

    Only a target that says it takes formatted text (``RICH_TEXT``) gets HTML;
    everywhere else the plain-text fallback goes in on its own, as typed.
    """
    if not html or not target.supports(TextCapability.RICH_TEXT):
        return b""
    from quill.io.picture_clipboard import cf_html

    return cf_html(html + _html.escape(trailing_text))


def html_format_id() -> int:
    """The registered ``HTML Format`` clipboard format, or 0 when it cannot be had."""
    try:
        import win32clipboard  # noqa: PLC0415 - optional Windows dependency

        return int(win32clipboard.RegisterClipboardFormat("HTML Format"))
    except Exception:  # noqa: BLE001 - no HTML: the plain text still pastes
        return 0


def _encode_unicode_text(text: str) -> bytes:
    return text.encode("utf-16-le") + b"\x00\x00"


def _clipboard_value_bytes(format_id: int, value: object) -> bytes | None:
    if format_id == CF_UNICODETEXT and isinstance(value, str):
        return _encode_unicode_text(value)
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, memoryview):
        return value.tobytes()
    return None


def _clipboard_value_for_write(item: ClipboardItem) -> str | bytes:
    if item.format_id == CF_UNICODETEXT:
        return item.data.decode("utf-16-le").rstrip("\x00")
    return item.data
