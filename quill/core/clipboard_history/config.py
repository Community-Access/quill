"""What the clipboard history keeps, skips and answers to (parity.md section 6).

**Off until the person turns it on** (section 14, answer 2). A history of
everything copied is a file holding whatever was last taken out of a document,
and nobody should acquire one by installing an app.

The config holds no clipboard content, so it is saved as plain JSON beside the
history (whose content is encrypted, :mod:`.store`). Every field is coerced on
load: a hand-edited or damaged file gives the defaults for what it got wrong,
never an exception.

Pure and wx-free.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from quill.core.clip_library import COMBINE_SEPARATORS
from quill.core.clipboard_history.keys import normalise_chord
from quill.core.copy_tray import CopyTray
from quill.core.storage import read_json_or_default, write_json_atomic
from quill.core.windows_dictation.never_type import normalise_image_name

__all__ = [
    "CLIPMAN_CHOICES",
    "DEFAULT_MAX_ENTRIES",
    "DEFAULT_MAX_ITEM_CHARS",
    "DEFAULT_RECENT_KEYS",
    "MAX_ENTRIES_CEILING",
    "MIN_ENTRIES",
    "SLOT_COUNT",
    "ClipboardHistoryConfig",
    "config_path",
    "load_config",
    "save_config",
    "separator_label",
]

#: 1,000 entries, in line with Clipman and the habit people bring (Part 2, Limits).
DEFAULT_MAX_ENTRIES = 1000
MIN_ENTRIES = 10
MAX_ENTRIES_CEILING = 10_000

#: The per-item size limit, in characters. Larger copies are skipped, not cut:
#: half of a copy is not what anybody copied.
DEFAULT_MAX_ITEM_CHARS = 1_000_000
MAX_ITEM_CHARS_CEILING = 16_000_000

#: The most files one entry records; a larger selection is skipped.
MAX_FILES_PER_ENTRY = 1000

#: Paste recent: the 1st to 10th most recent entry.
#: Keys for the first eight only: Alt+Shift+9 and Alt+Shift+0 are QUILL's own
#: (AutoCorrect Entries, Recent Documents). The 9th and 10th can be chosen.
DEFAULT_RECENT_KEYS: tuple[str, ...] = (*(f"Alt+Shift+{digit}" for digit in range(1, 9)), "", "")

#: Clip slots are QUILL's Copy Tray (Part 2: "12 Clip slots are already QUILL's
#: Copy Tray"), so there are exactly as many as the tray has.
SLOT_COUNT = CopyTray.SLOT_COUNT

#: The keys people choose for the slots. **None until chosen** (2026-12-28):
#: twenty-two of the twenty-four Alt+Shift and Ctrl+Alt+Shift function keys are
#: QUILL's or QUILL Lite's own keys (Alt+Shift+F1 is Describe This Document,
#: Ctrl+Alt+Shift+F1 What Can I Do Here), and Inkwell's own AI menu has
#: Alt+Shift+F2 and Ctrl+Alt+Shift+F2. A system-wide key on any of them would
#: take it from the editor, so the clash check would refuse almost all of them
#: the moment the history was turned on. The same rule the family's other
#: system-wide keys have followed since 2026-10-05.
DEFAULT_SLOT_PASTE_KEYS: tuple[str, ...] = ("",) * SLOT_COUNT
DEFAULT_SLOT_STORE_KEYS: tuple[str, ...] = ("",) * SLOT_COUNT
DEFAULT_SLOT_SPEAK_KEYS: tuple[str, ...] = ("",) * SLOT_COUNT

#: The answer to "Clipman is keeping your clipboard history. Keep using
#: Clipman, or let Inkwell keep it too?": ``""`` not yet asked, ``"clipman"``
#: keep Clipman only (the default), ``"both"`` let Inkwell keep one too.
CLIPMAN_CHOICES = ("", "clipman", "both")

_CONFIG_FILENAME = "clipboard_history_settings.json"
_VERSION = 1


def _int_in(value: object, default: int, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return min(max(value, low), high)


def _keys(value: object, default: tuple[str, ...]) -> tuple[str, ...]:
    """A key list of exactly ``len(default)`` entries; ``""`` is "no key"."""
    if not isinstance(value, (list, tuple)) or len(value) != len(default):
        return default
    return tuple(normalise_chord(item) if isinstance(item, str) else "" for item in value)


def _key(value: object) -> str:
    return normalise_chord(value) if isinstance(value, str) else ""


def _separator(value: object, default: str) -> str:
    return value if isinstance(value, str) and value and len(value) <= 40 else default


def _programs(value: object) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    names: list[str] = []
    for item in value:
        name = normalise_image_name(item) if isinstance(item, str) else ""
        if name and name not in names:
            names.append(name)
    return tuple(names)


@dataclass(frozen=True, slots=True)
class ClipboardHistoryConfig:
    """Everything the person chooses about the clipboard tools."""

    enabled: bool = False
    max_entries: int = DEFAULT_MAX_ENTRIES
    max_item_chars: int = DEFAULT_MAX_ITEM_CHARS
    #: ``0`` keeps entries until the history is full; ``30`` is the plan's
    #: optional "keep for 30 days". Pinned entries never expire.
    keep_days: int = 0
    record_files: bool = True
    #: Keep pictures copied in any program (IW-CLIP-9), within the image limits
    #: in :mod:`.images`.
    record_images: bool = True
    #: Programs whose copies are never kept, on top of the password managers
    #: and sign-in windows that are always refused.
    exclude_programs: tuple[str, ...] = ()
    #: Optional content patterns to skip (ids from :data:`.privacy.SENSITIVE_PATTERNS`).
    sensitive_patterns: tuple[str, ...] = ()
    recent_keys: tuple[str, ...] = DEFAULT_RECENT_KEYS
    append_separator: str = "\n"
    combine_separator: str = "\n"
    clear_after_paste: bool = False
    speak_clipboard_key: str = ""
    clear_clipboard_key: str = ""
    append_mode_key: str = ""
    paste_next_marked_key: str = ""
    slot_paste_keys: tuple[str, ...] = DEFAULT_SLOT_PASTE_KEYS
    slot_store_keys: tuple[str, ...] = DEFAULT_SLOT_STORE_KEYS
    slot_speak_keys: tuple[str, ...] = DEFAULT_SLOT_SPEAK_KEYS
    clipman_choice: str = ""
    clipman_path: str = ""
    #: Ask Clipman to pause while Inkwell pastes into another program, so
    #: nothing Inkwell borrows the clipboard for is recorded there (IW-CLIP-5).
    pause_clipman: bool = False

    def with_changes(self, **changes: object) -> ClipboardHistoryConfig:
        """A copy with *changes*, coerced the same way a saved file is."""
        merged = {**self.to_mapping(), **changes}
        return ClipboardHistoryConfig.from_mapping(merged)

    def to_mapping(self) -> dict[str, object]:
        return {
            "version": _VERSION,
            "enabled": self.enabled,
            "max_entries": self.max_entries,
            "max_item_chars": self.max_item_chars,
            "keep_days": self.keep_days,
            "record_files": self.record_files,
            "record_images": self.record_images,
            "exclude_programs": list(self.exclude_programs),
            "sensitive_patterns": list(self.sensitive_patterns),
            "recent_keys": list(self.recent_keys),
            "append_separator": self.append_separator,
            "combine_separator": self.combine_separator,
            "clear_after_paste": self.clear_after_paste,
            "speak_clipboard_key": self.speak_clipboard_key,
            "clear_clipboard_key": self.clear_clipboard_key,
            "append_mode_key": self.append_mode_key,
            "paste_next_marked_key": self.paste_next_marked_key,
            "slot_paste_keys": list(self.slot_paste_keys),
            "slot_store_keys": list(self.slot_store_keys),
            "slot_speak_keys": list(self.slot_speak_keys),
            "clipman_choice": self.clipman_choice,
            "clipman_path": self.clipman_path,
            "pause_clipman": self.pause_clipman,
        }

    @classmethod
    def from_mapping(cls, raw: object) -> ClipboardHistoryConfig:
        """A config from its saved shape; anything wrong falls back to its default."""
        data = raw if isinstance(raw, dict) else {}
        base = cls()
        from quill.core.clipboard_history.privacy import SENSITIVE_PATTERNS

        patterns = data.get("sensitive_patterns", [])
        choice = data.get("clipman_choice", "")
        return replace(
            base,
            enabled=data.get("enabled") is True,
            max_entries=_int_in(
                data.get("max_entries"), DEFAULT_MAX_ENTRIES, MIN_ENTRIES, MAX_ENTRIES_CEILING
            ),
            max_item_chars=_int_in(
                data.get("max_item_chars"), DEFAULT_MAX_ITEM_CHARS, 1, MAX_ITEM_CHARS_CEILING
            ),
            keep_days=_int_in(data.get("keep_days"), 0, 0, 3650),
            record_files=data.get("record_files", True) is not False,
            record_images=data.get("record_images", True) is not False,
            exclude_programs=_programs(data.get("exclude_programs", [])),
            sensitive_patterns=tuple(
                item
                for item in (patterns if isinstance(patterns, list) else [])
                if isinstance(item, str) and item in SENSITIVE_PATTERNS
            ),
            recent_keys=_keys(data.get("recent_keys"), DEFAULT_RECENT_KEYS),
            append_separator=_separator(data.get("append_separator"), "\n"),
            combine_separator=_separator(data.get("combine_separator"), "\n"),
            clear_after_paste=data.get("clear_after_paste") is True,
            speak_clipboard_key=_key(data.get("speak_clipboard_key")),
            clear_clipboard_key=_key(data.get("clear_clipboard_key")),
            append_mode_key=_key(data.get("append_mode_key")),
            paste_next_marked_key=_key(data.get("paste_next_marked_key")),
            slot_paste_keys=_keys(data.get("slot_paste_keys"), DEFAULT_SLOT_PASTE_KEYS),
            slot_store_keys=_keys(data.get("slot_store_keys"), DEFAULT_SLOT_STORE_KEYS),
            slot_speak_keys=_keys(data.get("slot_speak_keys"), DEFAULT_SLOT_SPEAK_KEYS),
            clipman_choice=choice if choice in CLIPMAN_CHOICES else "",
            clipman_path=str(data.get("clipman_path", "") or "")[:1024],
            pause_clipman=data.get("pause_clipman") is True,
        )


def separator_label(separator: str) -> str:
    """The chooser's name for *separator* (the Clip Library's list), or "Custom"."""
    for label, value in COMBINE_SEPARATORS.items():
        if value == separator:
            return label
    return "Custom"


def config_path(data_dir: Path) -> Path:
    return data_dir / _CONFIG_FILENAME


def load_config(data_dir: Path) -> ClipboardHistoryConfig:
    """The saved config, or the defaults (history off) when there is none."""
    return ClipboardHistoryConfig.from_mapping(read_json_or_default(config_path(data_dir), {}))


def save_config(data_dir: Path, config: ClipboardHistoryConfig) -> None:
    write_json_atomic(config_path(data_dir), config.to_mapping())
