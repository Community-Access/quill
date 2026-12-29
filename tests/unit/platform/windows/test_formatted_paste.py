"""A formatted expansion pastes HTML where the target takes it, plain text elsewhere."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

import pytest

from quill.core.external_text import (
    OperationStatus,
    TargetSnapshot,
    TargetState,
    TextCapability,
)
from quill.platform.windows import clipboard_transaction
from quill.platform.windows.clipboard_transaction import (
    CF_UNICODETEXT,
    ClipboardItem,
    ClipboardSnapshot,
    rich_payload,
)
from quill.platform.windows.text_injector import InjectionResult
from quill.platform.windows.text_transaction import TextTransaction

_HTML_FORMAT = 0xC0DE


class _Clipboard:
    def __init__(self) -> None:
        self.sequence = 7
        self.items: tuple[ClipboardItem, ...] = (ClipboardItem(CF_UNICODETEXT, b"old\x00\x00"),)
        self.writes: list[tuple[ClipboardItem, ...]] = []

    def capture(self, format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        del format_ids, max_bytes
        return ClipboardSnapshot(self.items, self.sequence, 41)

    def current_sequence(self) -> int:
        return self.sequence

    def current_owner(self) -> int:
        return 41

    def write(self, items: Sequence[ClipboardItem]) -> bool:
        self.items = tuple(items)
        self.writes.append(self.items)
        self.sequence += 1
        return True


def _target(*extra: TextCapability) -> TargetSnapshot:
    return TargetSnapshot(
        target_id="target",
        window_handle=11,
        process_id=22,
        control_id="class:_wwg",
        state=TargetState.SUPPORTED,
        privilege_match=True,
        capabilities=frozenset({TextCapability.INSERT_TEXT, *extra}),
    )


@pytest.fixture(autouse=True)
def _html_format(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clipboard_transaction, "html_format_id", lambda: _HTML_FORMAT)


def _transaction(target: TargetSnapshot, clipboard: _Clipboard, events: list[str]):  # type: ignore[no-untyped-def]
    return TextTransaction(
        lambda: target,
        clipboard=clipboard,
        send_backspaces=lambda _count: events.append("erase") or InjectionResult(6, 6),
        send_text=lambda text: events.append(f"type:{text}") or InjectionResult(2, 2),
        send_paste=lambda: events.append("paste") or InjectionResult(4, 4),
        paste_consumed=lambda: True,
    )


def test_a_target_that_takes_formatting_is_pasted_html_beside_the_text() -> None:
    clipboard = _Clipboard()
    events: list[str] = []
    transaction = _transaction(_target(TextCapability.RICH_TEXT), clipboard, events)

    result = transaction.replace_typed_text(
        "Note: closed",
        backspace_count=3,
        trailing_text=" ",
        html="<b>Note:</b> closed",
    )

    assert result.status is OperationStatus.APPLIED
    assert events == ["erase", "paste"]  # pasted, not typed
    borrowed = clipboard.writes[0]
    assert [item.format_id for item in borrowed] == [CF_UNICODETEXT, _HTML_FORMAT]
    assert borrowed[0].data == "Note: closed ".encode("utf-16-le") + b"\x00\x00"
    assert b"<b>Note:</b> closed " in borrowed[1].data
    assert b"StartFragment:" in borrowed[1].data
    assert clipboard.items == (ClipboardItem(CF_UNICODETEXT, b"old\x00\x00"),)  # restored


def test_a_plain_target_is_typed_the_plain_fallback() -> None:
    clipboard = _Clipboard()
    events: list[str] = []
    transaction = _transaction(_target(), clipboard, events)

    result = transaction.replace_typed_text(
        "Note: closed", backspace_count=3, html="<b>Note:</b> closed"
    )

    assert result.status is OperationStatus.APPLIED
    assert events == ["erase", "type:Note: closed"]
    assert clipboard.writes == []  # the clipboard was never touched


def test_rich_payload_needs_both_html_and_a_rich_target() -> None:
    rich = _target(TextCapability.RICH_TEXT)
    assert rich_payload(rich, "") == b""
    assert rich_payload(_target(), "<b>x</b>") == b""
    payload = rich_payload(rich, "<b>x</b>", "<")
    assert b"<b>x</b>&lt;" in payload  # the trailing character is text, escaped
    read_only = replace(rich, state=TargetState.READ_ONLY)
    assert rich_payload(read_only, "<b>x</b>") == b""


# -- which targets take formatting ---------------------------------------------- #


_EDIT, _DOCUMENT = 50004, 50030


def _facts(control_class: str, **element: object) -> set[TextCapability]:
    from quill.platform.windows.external_target import UIAElementSnapshot, _capability_facts

    snapshot = UIAElementSnapshot(is_keyboard_focusable=True, **element)  # type: ignore[arg-type]
    capabilities, _evidence, _patterns = _capability_facts(snapshot, control_class)
    return capabilities


def test_word_and_outlook_take_formatting() -> None:
    assert TextCapability.RICH_TEXT in _facts("_WwG", control_type=_DOCUMENT, has_text_pattern=True)


def test_a_web_rich_editor_takes_formatting() -> None:
    # contenteditable: read through TextPattern, no ValuePattern.
    facts = _facts("Chrome_RenderWidgetHostHWND", control_type=_EDIT, has_text_pattern=True)
    assert TextCapability.RICH_TEXT in facts


@pytest.mark.parametrize(
    ("control_class", "element"),
    [
        ("Chrome_RenderWidgetHostHWND", {"control_type": _EDIT, "has_value_pattern": True}),
        ("Edit", {"control_type": _EDIT, "has_text_pattern": True}),
        ("RichEdit50W", {"control_type": _DOCUMENT, "has_text_pattern": True}),
        (
            "_WwG",
            {"control_type": _DOCUMENT, "has_text_pattern": True, "value_is_read_only": True},
        ),
    ],
)
def test_plain_and_read_only_controls_do_not(control_class: str, element: dict) -> None:
    assert TextCapability.RICH_TEXT not in _facts(control_class, **element)


# -- the read-back after a formatted paste (IW-TPL-21) -------------------------- #


class _Field:
    """A rich field whose text reads back through UI Automation as plain text."""

    def __init__(self, text: str = "x ") -> None:
        self.text = text

    def read_around(self, _target: TargetSnapshot, before: int, _after: int) -> tuple[str, str]:
        return (self.text[-before:] if before else ""), ""


def _read_back_transaction(
    target: TargetSnapshot, clipboard: _Clipboard, field: _Field, lands: str
):  # type: ignore[no-untyped-def]
    clock = iter(float(n) * 0.05 for n in range(10_000))
    return TextTransaction(
        lambda: target,
        clipboard=clipboard,
        send_backspaces=lambda count: InjectionResult(2 * count, 2 * count),
        send_text=lambda _text: InjectionResult(2, 2),
        send_paste=lambda: setattr(field, "text", field.text + lands) or InjectionResult(4, 4),
        read_around=field.read_around,
        clock=lambda: next(clock),
        sleep=lambda _s: None,
    )


def test_a_formatted_paste_is_confirmed_by_reading_the_field_back() -> None:
    from quill.core.external_text import ExternalTextReason

    field = _Field()
    transaction = _read_back_transaction(
        _target(TextCapability.RICH_TEXT), _Clipboard(), field, "Note: closed "
    )
    result = transaction.replace_typed_text(
        "Note: closed", backspace_count=0, trailing_text=" ", html="<b>Note:</b> closed"
    )
    assert result.status is OperationStatus.APPLIED
    assert result.reason is ExternalTextReason.APPLIED


def test_a_formatted_paste_that_never_reads_back_is_reported_not_claimed() -> None:
    from quill.core.external_text import ExternalTextReason

    field = _Field()
    transaction = _read_back_transaction(
        _target(TextCapability.RICH_TEXT),
        _Clipboard(),
        field,
        "",  # the paste went nowhere
    )
    result = transaction.replace_typed_text(
        "Note: closed", backspace_count=0, trailing_text=" ", html="<b>Note:</b> closed"
    )
    assert result.status is OperationStatus.NEEDS_REVIEW
    assert result.reason is ExternalTextReason.PASTE_UNCONFIRMED
