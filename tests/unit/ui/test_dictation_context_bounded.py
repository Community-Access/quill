"""#4706 row 18: locked dictation reads only the characters beside the caret,
in the positions the control counts (UTF-16 on Windows)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.main_frame_dictation_hotkeys import DictationHotkeysMixin


class _Utf16Editor:
    """A text control whose positions are UTF-16 units, as on Windows."""

    def __init__(self, text: str, caret_units: int) -> None:
        self._units = text.encode("utf-16-le")
        self._caret = caret_units
        self.reads: list[tuple[int, int]] = []

    def GetValue(self) -> str:  # the whole-document copy the fix removes
        raise AssertionError("locked dictation must not read the whole document")

    def GetSelection(self) -> tuple[int, int]:
        return self._caret, self._caret

    def GetInsertionPoint(self) -> int:
        return self._caret

    def GetLastPosition(self) -> int:
        return len(self._units) // 2

    def GetRange(self, start: int, end: int) -> str:
        self.reads.append((start, end))
        chunk = self._units[start * 2 : end * 2]
        return chunk.decode("utf-16-le", errors="replace")


def _host(editor: _Utf16Editor):
    class Host(DictationHotkeysMixin):
        pass

    host = Host.__new__(Host)
    host.editor = editor
    host.document = SimpleNamespace(path=None, revision=0)
    host._document_is_read_only = lambda: False  # type: ignore[method-assign]
    host._effective_markup_kind = lambda: "plain"  # type: ignore[method-assign]
    return host


def test_context_after_an_emoji_names_the_right_neighbours() -> None:
    text = "a\U0001f600 b"  # a, emoji (2 units), space, b  -> positions 0..5
    editor = _Utf16Editor(text, caret_units=3)  # just after the emoji
    context = _host(editor)._dictation_context()
    assert context.prefix_char == "\U0001f600"
    assert context.suffix_char == " "
    assert context.caret == 3


def test_context_reads_only_a_few_positions_of_a_huge_document() -> None:
    editor = _Utf16Editor("x" * 5_000_000, caret_units=2_500_000)
    context = _host(editor)._dictation_context()
    assert (context.prefix_char, context.suffix_char) == ("x", "x")
    assert all(end - start <= 2 for start, end in editor.reads)


def test_context_at_the_edges_of_the_document() -> None:
    start = _host(_Utf16Editor("hi", 0))._dictation_context()
    assert (start.prefix_char, start.suffix_char) == ("", "h")
    end = _host(_Utf16Editor("hi", 2))._dictation_context()
    assert (end.prefix_char, end.suffix_char) == ("i", "")
    empty = _host(_Utf16Editor("", 0))._dictation_context()
    assert (empty.prefix_char, empty.suffix_char) == ("", "")
