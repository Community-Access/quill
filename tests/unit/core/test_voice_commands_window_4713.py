"""#4713 row 31: voice selection reads a bounded window around the caret.

"select sentence", "select the cat", "go to end of paragraph" and
"read last sentence" used to copy the whole document (``text_between(0, last)``)
and scan it on the UI thread for every phrase. They now read about
``VOICE_WINDOW_CHARS`` either side of the caret, widening (up to a hard cap) only
when the sentence, line or paragraph runs off the window or the words are not
inside it. Fakes only: a synthetic editor that records how much it was asked to
hand over, and a fake recogniser.
"""

from __future__ import annotations

import pytest

from quill.core.windows_dictation import (
    DictationController,
    DictationPreferences,
    RecognizedPhrase,
    words_from_text,
)
from quill.core.windows_dictation.targets import paragraph_bounds, unit_bounds
from quill.core.windows_dictation.voice_commands import (
    VOICE_WINDOW_CAP_CHARS,
    VOICE_WINDOW_CHARS,
)

SMILE = "\U0001f600"  # one character, two UTF-16 positions


class _Recognizer:
    def start(self, microphone: str) -> None:
        pass

    def stop(self) -> None:
        pass


class _Feedback:
    def __init__(self) -> None:
        self.said: list[str] = []

    def has_cue(self, moment: object) -> bool:
        return False

    def cue(self, moment: object) -> None:
        pass

    def say(self, text: str) -> None:
        self.said.append(text)

    def read_back(self, text: str) -> None:
        self.said.append(text)

    def show(self, text: str) -> None:
        pass

    def state_changed(self, state: object) -> None:
        pass

    def show_commands(self) -> None:
        pass


class _Editor:
    """A UTF-16 text control that remembers the biggest read it was asked for."""

    def __init__(self, text: str, caret: int | None = None) -> None:
        self.units = text.encode("utf-16-le")
        self.caret = len(self.units) // 2 if caret is None else caret
        self.anchor: int | None = None
        self.largest_read = 0
        self.total_read = 0

    @property
    def text(self) -> str:
        return self.units.decode("utf-16-le")

    def selected(self) -> str:
        start, end = self.selection()
        return self.units[start * 2 : end * 2].decode("utf-16-le")

    @staticmethod
    def position_length(text: str) -> int:
        return len(text.encode("utf-16-le")) // 2

    def unavailable_reason(self, *, writing: bool) -> str:
        return ""

    def context(self) -> tuple[str, str]:
        return "", ""

    def selection(self) -> tuple[int, int]:
        anchor = self.caret if self.anchor is None else self.anchor
        return min(anchor, self.caret), max(anchor, self.caret)

    def select(self, start: int, end: int) -> None:
        self.anchor, self.caret = start, end

    def text_between(self, start: int, end: int) -> str:
        size = max(0, end - max(0, start))
        self.largest_read = max(self.largest_read, size)
        self.total_read += size
        return self.units[max(0, start) * 2 : max(0, end) * 2].decode("utf-16-le")

    def remove(self, start: int, end: int) -> None:
        raise AssertionError("a selection command must not edit")

    def replace(self, start: int, end: int, text: str) -> tuple[int, int]:
        raise AssertionError("a selection command must not edit")

    def insert(self, text: str) -> tuple[int, int]:
        raise AssertionError("a selection command must not edit")

    def line_bounds(self) -> tuple[int, int]:
        return self.caret, self.caret

    def last_position(self) -> int:
        return len(self.units) // 2

    def undo(self) -> bool:
        return False


def _session(editor: _Editor):  # noqa: ANN202 - a test helper
    feedback = _Feedback()
    controller = DictationController(
        recognizer=lambda _c, _p: _Recognizer(),
        document=editor,
        feedback=feedback,
        preferences=lambda: DictationPreferences(),
    )
    controller.start()

    def say(spoken: str) -> list[str]:
        controller.on_phrase(RecognizedPhrase(words_from_text(spoken)))
        return feedback.said

    return say


def _run(editor: _Editor, spoken: str) -> list[str]:
    return _session(editor)(spoken)


def _big(sentences: int) -> str:
    paragraph = " ".join(f"Sentence number {n} is here." for n in range(4))
    return "\n\n".join(f"{paragraph} Block {i}." for i in range(sentences))


def test_the_window_is_a_named_bounded_constant() -> None:
    assert VOICE_WINDOW_CHARS == 2000
    assert VOICE_WINDOW_CAP_CHARS > VOICE_WINDOW_CHARS


@pytest.mark.parametrize("unit", ["sentence", "line", "paragraph"])
def test_select_unit_in_a_huge_document_reads_only_a_window(unit: str) -> None:
    text = _big(60_000)  # several megabytes
    assert len(text) > 5_000_000
    middle = text.index("Block 30000.")
    editor = _Editor(text, caret=middle + 3)
    said = _run(editor, f"select {unit}")
    start, end = unit_bounds(text, middle + 3, unit)
    assert editor.selected() == text[start:end]
    assert said and said[-1].startswith(f"Selected the {unit}")
    assert editor.largest_read <= 2 * VOICE_WINDOW_CHARS + 2
    assert editor.total_read <= 2 * VOICE_WINDOW_CHARS + 2


def test_paragraph_edges_in_a_huge_document_read_only_a_window() -> None:
    text = _big(60_000)
    middle = text.index("Block 20000.")
    editor = _Editor(text, caret=middle)
    start, end = paragraph_bounds(text, middle)
    _run(editor, "go to end of paragraph")
    assert editor.selection() == (end, end)
    _run(editor, "go to start of paragraph")
    assert editor.selection() == (start, start)
    assert editor.largest_read <= 2 * VOICE_WINDOW_CHARS + 2


def test_read_last_sentence_in_a_huge_document_reads_only_a_window() -> None:
    text = _big(60_000)
    editor = _Editor(text, caret=text.index("Block 40000.") + len("Block 40000."))
    said = _run(editor, "read last paragraph")
    assert said[-1].endswith("Block 40000 period")
    assert editor.largest_read <= 2 * VOICE_WINDOW_CHARS + 2


def test_select_the_words_nearest_the_caret_reads_only_a_window() -> None:
    text = _big(60_000)
    middle = text.index("Block 30000.")
    editor = _Editor(text, caret=middle + 5)
    said = _run(editor, "select block 30000")
    assert editor.selected() == "Block 30000"
    assert said[-1].startswith("Selected: Block 30000")
    assert editor.largest_read <= 2 * VOICE_WINDOW_CHARS + 2


def test_a_normal_document_is_read_whole_and_gives_the_same_result() -> None:
    text = "First one. Second one here.\nA new line.\n\nNext paragraph. Another."
    for caret in range(len(text) + 1):
        for unit in ("sentence", "line", "paragraph"):
            editor = _Editor(text, caret=caret)
            start, end = unit_bounds(text, caret, unit)
            said = _run(editor, f"select {unit}")
            if text[start:end].strip():
                assert editor.selection() == (start, end)
            else:
                assert said[-1] == f"There is no {unit} here."
            assert editor.largest_read <= len(text)


def test_a_line_longer_than_the_window_is_widened_to_its_real_edges() -> None:
    long_line = "word " * 3000  # 15,000 characters, no sentence mark, no newline
    text = "Before.\n" + long_line + "\nAfter."
    editor = _Editor(text, caret=8 + 7500)
    _run(editor, "select line")
    assert editor.selected() == long_line
    assert editor.largest_read > 2 * VOICE_WINDOW_CHARS  # it had to widen
    assert editor.largest_read <= 2 * VOICE_WINDOW_CAP_CHARS + 2


def test_a_paragraph_longer_than_the_cap_stops_at_the_cap() -> None:
    text = "x " * 200_000  # one 400,000-character paragraph
    editor = _Editor(text, caret=200_000)
    _run(editor, "select paragraph")
    assert editor.largest_read <= 2 * VOICE_WINDOW_CAP_CHARS + 2
    start, end = editor.selection()
    assert end - start <= 2 * VOICE_WINDOW_CAP_CHARS + 2


def test_words_outside_the_first_window_are_still_found_by_widening() -> None:
    text = "needle " + "filler " * 3000 + "\n"  # the match is 21,000 characters back
    editor = _Editor(text)
    _run(editor, "select needle")
    assert editor.selected() == "needle"
    assert editor.largest_read <= 2 * VOICE_WINDOW_CAP_CHARS + 2


def test_words_that_are_not_there_are_not_found_within_the_cap() -> None:
    text = "filler " * 100_000  # 700,000 characters
    editor = _Editor(text, caret=350_000)
    said = _run(editor, "select needle")
    assert "Not found, written as text." in said
    assert editor.largest_read <= 2 * VOICE_WINDOW_CAP_CHARS + 2


def test_select_next_steps_past_the_first_window() -> None:
    gap = "filler " * 1500  # 10,500 characters between the matches
    text = "needle " + gap + "needle " + gap
    editor = _Editor(text, caret=len(text))
    say = _session(editor)
    say("select needle")  # nearest before the caret: the second
    second = text.index("needle", 5)
    assert editor.selection() == (second, second + 6)
    say("select previous")
    assert editor.selection() == (0, 6)
    say("select next")
    assert editor.selection() == (second, second + 6)


def test_a_match_far_in_lines_is_reported_with_its_absolute_line() -> None:
    body = "\n".join(f"row {n}" for n in range(1, 3001))
    caret = body.index("row 2500")
    editor = _Editor(body, caret=caret)
    said = _run(editor, "select row 2490")
    assert editor.selected() == "row 2490"
    assert said[-1] == "Selected: row 2490, line 2490."


def test_positions_are_right_in_a_window_after_emoji() -> None:
    prefix = SMILE * 5000  # 10,000 positions of emoji before the sentences
    text = prefix + " First one. Second one. Third one."
    positions = len(prefix.encode("utf-16-le")) // 2
    editor = _Editor(text, caret=positions + 1 + len(" First one. Sec"))
    _run(editor, "select sentence")
    assert editor.selected() == "Second one."
