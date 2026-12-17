"""Insert Emoji and Insert Date/Time honour the Read-Only Guard (#3835 rows 4, 17).

Every other inserter asks ``_document_is_read_only()`` first. These two wrote
into a guarded document -- or a file from a read-only share -- and then said
"Inserted", so the listener was told an edit happened that should not have.
They now raise through ``_refuse_edit_if_read_only``, the house idiom: the
command registry turns the refusal into one sentence.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.read_only_guards import DocumentReadOnlyError
from quill.ui.main_frame_read_only import ReadOnlyGuardMixin


class _Editor:
    def __init__(self) -> None:
        self.written: list[str] = []

    def WriteText(self, text: str) -> None:  # noqa: N802 - wx naming
        self.written.append(text)

    def GetValue(self) -> str:  # noqa: N802 - wx naming
        return "".join(self.written)


def _host(read_only: bool) -> SimpleNamespace:
    host = SimpleNamespace(editor=_Editor(), statuses=[], announced=[])
    host._document_is_read_only = lambda: read_only
    host._set_status = host.statuses.append
    host._announce = lambda message, **_kw: host.announced.append(message)
    host._announce_result = host.announced.append
    host.document = SimpleNamespace(set_text=lambda _t: None)
    host._refuse_edit_if_read_only = lambda: ReadOnlyGuardMixin._refuse_edit_if_read_only(host)
    return host


def test_insert_date_time_refuses_a_read_only_document() -> None:
    from quill.ui.main_frame_power_tools import PowerToolsActionsMixin as PowerToolsMixin

    host = _host(read_only=True)
    with pytest.raises(DocumentReadOnlyError):
        PowerToolsMixin.insert_date_time(host)  # type: ignore[arg-type]

    assert host.editor.written == []
    assert host.announced == []


def test_insert_date_time_still_inserts_when_writable() -> None:
    from quill.ui.main_frame_power_tools import PowerToolsActionsMixin as PowerToolsMixin

    host = _host(read_only=False)
    PowerToolsMixin.insert_date_time(host)  # type: ignore[arg-type]

    assert len(host.editor.written) == 1
    assert host.announced and host.announced[0].startswith("Inserted")


def test_insert_emoji_refuses_before_opening_the_picker(monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.ui.main_frame_emoji_picker as picker

    opened: list[object] = []
    monkeypatch.setattr(picker, "EmojiPickerDialog", lambda *a, **k: opened.append(a))
    host = _host(read_only=True)
    with pytest.raises(DocumentReadOnlyError):
        picker.EmojiPickerMixin.insert_emoji(host)  # type: ignore[arg-type]

    assert opened == []
    assert host.editor.written == []
