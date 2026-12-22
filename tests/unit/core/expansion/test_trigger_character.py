"""The trigger character is swallowed and retyped, never raced.

When the hook finds a match, the character that ended the word has not reached
the application yet -- the hook runs before delivery. Letting it through while
backspaces are on their way is the classic way an expander corrupts the very
word it is replacing, and the corruption is timing-dependent, so it shows up on
a loaded machine and nowhere else.

The rule: the hook swallows the trigger key, the worker types it back after the
expansion.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion.matcher import match_buffer
from quill.core.expansion.ring_buffer import RingBuffer

_ROOT = Path(__file__).resolve().parents[4]


def _typed(text: str) -> RingBuffer:
    buffer = RingBuffer()
    for char in text:
        buffer.push(char)
    return buffer


def _library(**fields: object) -> AbbreviationLibrary:
    return AbbreviationLibrary(
        version=2,
        abbreviations=[
            Abbreviation(id="a", abbreviation="btw", expansion="by the way", **fields)  # type: ignore[arg-type]
        ],
    )


def test_the_match_carries_the_trigger_character() -> None:
    match = match_buffer(_typed("btw "), _library())
    assert match is not None
    assert match.trigger_char == " "


def test_punctuation_is_carried_too() -> None:
    match = match_buffer(_typed("btw."), _library())
    assert match is not None
    assert match.trigger_char == "."


def test_only_the_abbreviation_is_erased() -> None:
    # The trigger never reached the application, so it must not be backspaced.
    match = match_buffer(_typed("btw,"), _library())
    assert match is not None
    assert match.backspace_count == len("btw")


def test_the_hook_swallows_the_key_when_it_expands() -> None:
    source = (_ROOT / "quill" / "platform" / "windows" / "expansion_hook.py").read_text(
        encoding="utf-8"
    )
    # Returning 1 from a low-level hook procedure suppresses the keystroke.
    assert "return 1" in source
    assert "def _handle_key(self, vk: int) -> bool:" in source
    assert "def _queue_match(self, match: GlobalMatch) -> bool:" in source


def test_the_injector_types_the_trigger_back_after_the_expansion() -> None:
    # The live path: the expansion mixin hands the trigger (and any space) to
    # the transaction as trailing text, which is typed after the expansion.
    expansion = (_ROOT / "quill" / "ui" / "inkwell_expansion.py").read_text(encoding="utf-8")
    assert 'return match.trigger_char + (" " if match.trailing_space else "")' in expansion
    transaction = (_ROOT / "quill" / "platform" / "windows" / "text_transaction.py").read_text(
        encoding="utf-8"
    )
    assert "payload = text + trailing_text" in transaction


def test_automatic_expansion_uses_the_target_bound_runtime() -> None:
    source = (_ROOT / "quill" / "ui" / "inkwell_expansion.py").read_text(encoding="utf-8")
    assert "self._text_runtime().replace_typed_text(" in source
    assert "expected_window=match.target_window" in source


def test_the_caret_offset_accounts_for_what_follows_the_expansion() -> None:
    # Behavioural rather than a source grep: the caret walks back over the
    # retyped trigger too, on the keyboard path and the clipboard path alike.
    from quill.core.external_text import TargetSnapshot, TargetState, TextCapability
    from quill.platform.windows.clipboard_transaction import (
        CF_UNICODETEXT,
        ClipboardItem,
        ClipboardSnapshot,
    )
    from quill.platform.windows.text_injector import InjectionResult
    from quill.platform.windows.text_transaction import TextTransaction

    class _Clipboard:
        sequence = 7
        items = (ClipboardItem(CF_UNICODETEXT, b"x\x00\x00"),)

        def capture(self, format_ids: object, *, max_bytes: int) -> ClipboardSnapshot:
            del format_ids, max_bytes
            return ClipboardSnapshot(self.items, self.sequence)

        def current_sequence(self) -> int:
            return self.sequence

        def current_owner(self) -> int:
            return 0

        def write(self, items: object) -> bool:
            self.sequence += 1
            return True

    target = TargetSnapshot(
        target_id="t",
        state=TargetState.SUPPORTED,
        privilege_match=True,
        capabilities=frozenset({TextCapability.INSERT_TEXT}),
    )
    for use_clipboard in (False, True):
        moves: list[int] = []
        transaction = TextTransaction(
            lambda: target,
            clipboard=_Clipboard(),
            send_backspaces=lambda _count: InjectionResult(2, 2),
            send_text=lambda _text: InjectionResult(2, 2),
            send_paste=lambda: InjectionResult(4, 4),
            move_caret=lambda steps, moves=moves: moves.append(steps) or InjectionResult(2, 2),
            paste_consumed=lambda: True,
        )
        transaction.replace_typed_text(
            "expansion",
            backspace_count=2,
            trailing_text=". ",
            caret_from_end=3,
            use_clipboard=use_clipboard,
        )
        assert moves == [3 + len(". ")]
