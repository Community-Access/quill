"""Which copies the clipboard history never keeps (parity.md section 6, Part 2).

:func:`screen` is the one decision, made for every copy before anything is
stored. In order:

1. **History off, or paused.** Nothing is read into the store at all.
2. **Inkwell's own writes** -- paste recent putting an entry back, append mode
   writing the joined text, a slot being pasted. Recording those would move
   old text to the top and count it twice.
3. **Privacy markers** the copying program put on the data:
   ``ExcludeClipboardContentFromMonitorProcessing``, ``Clipboard Viewer
   Ignore``, ``CanIncludeInClipboardHistory = 0`` and
   ``CanUploadToCloudClipboard = 0`` (:mod:`quill.core.private_clipboard`, the
   same rule QUILL's collector and Clipman honour).
4. **Password managers and sign-in windows** -- the list Inkwell's expansion
   already refuses (:func:`quill.core.expansion.targets.is_denied_target`),
   checked against both the program that put the data on the clipboard and the
   window in front. Not removable: it is the same promise expansion makes.
5. **A password field in front.** Only a field Windows itself marks as one
   (UI Automation's ``IsPassword``); an unknown answer is not a password field,
   and nothing here claims to detect one otherwise.
6. **The person's own exclude list** of program file names.
7. **Size**: an empty copy, text over the size limit, a picture over
   :data:`~quill.core.clipboard_history.images.MAX_IMAGE_BYTES`, or more files
   than one entry records. Too large is skipped, never cut. Pictures can be
   left out altogether (``record_images``).
8. **Optional patterns** (card numbers, one-time codes, long keys), off unless
   chosen -- borrowed from the kinds Clipman offers.

Pure and wx-free. Nothing here logs or returns copied text.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from quill.core.clipboard_history.config import MAX_FILES_PER_ENTRY, ClipboardHistoryConfig
from quill.core.clipboard_history.images import MAX_IMAGE_BYTES, dib_dimensions
from quill.core.expansion.targets import is_denied_target
from quill.core.windows_dictation.never_type import is_listed, normalise_image_name

__all__ = [
    "SENSITIVE_PATTERNS",
    "CaptureContext",
    "ClipboardCapture",
    "SkipReason",
    "screen",
    "sensitive_match",
]


class SkipReason(StrEnum):
    """Why a copy was not kept."""

    DISABLED = "disabled"
    PAUSED = "paused"
    OWN_WRITE = "own_write"
    PRIVATE_MARKER = "private_marker"
    PASSWORD_MANAGER = "password_manager"
    PASSWORD_FIELD = "password_field"
    EXCLUDED_PROGRAM = "excluded_program"
    EMPTY = "empty"
    TOO_LARGE = "too_large"
    TOO_MANY_FILES = "too_many_files"
    FILES_OFF = "files_off"
    IMAGES_OFF = "images_off"
    SENSITIVE = "sensitive"


@dataclass(frozen=True, slots=True)
class ClipboardCapture:
    """What was on the clipboard after one change: text, a list of files, or a picture.

    *sequence* is Windows' clipboard sequence number for the change, which is
    how Inkwell recognises its own writes. *text_chars* is the length of the
    text as found, kept even when the text itself was not read because it was
    too large, so the size rule can still be said. *image* is a picture as a
    device-independent bitmap, and *image_bytes* its size as found, kept the
    same way when it was too large to read.
    """

    text: str = ""
    files: tuple[str, ...] = ()
    sequence: int = 0
    text_chars: int = 0
    image: bytes = b""
    image_bytes: int = 0

    def __repr__(self) -> str:  # never the content
        return (
            f"ClipboardCapture(<{len(self.text)} characters>, files={len(self.files)}, "
            f"image=<{max(self.image_bytes, len(self.image))} bytes>, sequence={self.sequence})"
        )


@dataclass(frozen=True, slots=True)
class CaptureContext:
    """Where a copy came from, as far as Windows will say.

    *owner_process* is the program that put the data on the clipboard;
    *foreground_* describe the window in front at that moment.
    *password_field* is True only when Windows marks the focused field as a
    password field, None when it could not tell. *marked_private* is the
    result of :func:`quill.core.private_clipboard.is_private_clipboard`.
    """

    owner_process: str = ""
    foreground_process: str = ""
    foreground_title: str = ""
    foreground_class: str = ""
    password_field: bool | None = None
    marked_private: bool = False
    own_write: bool = False


def _luhn(digits: str) -> bool:
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char)
        if index % 2 == 1:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


_CARD = re.compile(r"(?<![A-Za-z0-9])(?:\d[ -]?){12,18}\d(?![A-Za-z0-9])")
_ONE_TIME_CODE = re.compile(r"\d{4,8}")
_LONG_KEY = re.compile(r"(?<![A-Za-z0-9_\-])[A-Za-z0-9_\-]{32,}(?![A-Za-z0-9_\-])")
_URL = re.compile(r"^https?://\S+$", re.IGNORECASE)


def _card_number(text: str) -> bool:
    for match in _CARD.finditer(text):
        digits = "".join(ch for ch in match.group(0) if ch.isdigit())
        if 13 <= len(digits) <= 19 and _luhn(digits):
            return True
    return False


def _one_time_code(text: str) -> bool:
    """A copy that is *only* a short number: what a sign-in code looks like."""
    return bool(_ONE_TIME_CODE.fullmatch(text.strip()))


def _long_key(text: str) -> bool:
    stripped = text.strip()
    if _URL.match(stripped):
        return False
    for match in _LONG_KEY.finditer(stripped):
        token = match.group(0)
        # A run of one character or of letters only is a word or a rule, not a key.
        if any(ch.isdigit() for ch in token) and any(ch.isalpha() for ch in token):
            return True
    return False


#: Optional content patterns: id -> (what it is called, its test).
SENSITIVE_PATTERNS: dict[str, tuple[str, Callable[[str], bool]]] = {
    "card_number": ("Card numbers", _card_number),
    "one_time_code": ("One-time codes", _one_time_code),
    "long_key": ("Long keys and tokens", _long_key),
}


def sensitive_match(text: str, pattern_ids: tuple[str, ...]) -> str:
    """The name of the first chosen pattern *text* matches, or ``""``."""
    for pattern_id in pattern_ids:
        pattern = SENSITIVE_PATTERNS.get(pattern_id)
        if pattern is not None and pattern[1](text):
            return pattern[0]
    return ""


def _denied(process: str, title: str, window_class: str) -> bool:
    return is_denied_target(process, title, window_class)


def screen(
    capture: ClipboardCapture,
    context: CaptureContext,
    config: ClipboardHistoryConfig,
    *,
    paused: bool = False,
    ignore_switch: bool = False,
) -> SkipReason | None:
    """Why *capture* must not be kept, or None when it may be.

    With *ignore_switch*, the on/off switch and the pause are not consulted:
    that is how append mode, which works with the history off, asks whether a
    copy is safe to join at all.
    """
    if not ignore_switch:
        if not config.enabled:
            return SkipReason.DISABLED
        if paused:
            return SkipReason.PAUSED
    if context.own_write:
        return SkipReason.OWN_WRITE
    if context.marked_private:
        return SkipReason.PRIVATE_MARKER
    owner = normalise_image_name(context.owner_process)
    front = normalise_image_name(context.foreground_process)
    if (owner and _denied(owner, "", "")) or _denied(
        front, context.foreground_title, context.foreground_class
    ):
        return SkipReason.PASSWORD_MANAGER
    if context.password_field is True:
        return SkipReason.PASSWORD_FIELD
    for program in (owner, front):
        if program and is_listed(program, config.exclude_programs):
            return SkipReason.EXCLUDED_PROGRAM
    if capture.files:
        if not config.record_files:
            return SkipReason.FILES_OFF
        if len(capture.files) > MAX_FILES_PER_ENTRY:
            return SkipReason.TOO_MANY_FILES
        return None
    if capture.image or capture.image_bytes:
        if not config.record_images:
            return SkipReason.IMAGES_OFF
        if max(capture.image_bytes, len(capture.image)) > MAX_IMAGE_BYTES:
            return SkipReason.TOO_LARGE
        if dib_dimensions(capture.image) is None:
            return SkipReason.EMPTY
        return None
    if max(capture.text_chars, len(capture.text)) > config.max_item_chars:
        return SkipReason.TOO_LARGE
    if not capture.text.strip():
        return SkipReason.EMPTY
    if sensitive_match(capture.text, config.sensitive_patterns):
        return SkipReason.SENSITIVE
    return None
