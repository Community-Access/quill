"""#3557 / #2852: dictation's corrections, spoken selection and navigation in
a document whose positions count UTF-16 units, as a Windows text control does.

An emoji (an astral character) is one Python character and two positions.
Before the fix, "delete previous paragraph", "replace X with Y" and "change
that to Y" removed or rewrote the wrong characters after one, and "select the
cat", "select the sentence" and "go to the end of the paragraph" landed one
position short for every emoji before them. Fakes only: a synthetic editor and
a fake recogniser; no microphone, no device, no cloud.

Correction operations and selection/navigation are tested separately, as the
tracker row asks.
"""

from __future__ import annotations

from quill.core.windows_dictation import (
    DictationController,
    DictationPreferences,
    RecognizedPhrase,
    words_from_text,
)
from quill.core.windows_dictation.ports import char_index, position_length

SMILE = "\U0001f600"  # one character, two UTF-16 positions
ROCKET = "\U0001f680"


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


class _Utf16Editor:
    """A Windows text control: every position counts UTF-16 units."""

    def __init__(self, text: str = "") -> None:
        self.units = text.encode("utf-16-le")
        self.caret = len(self.units) // 2
        self.anchor: int | None = None

    # -- helpers for the assertions -- #
    @property
    def text(self) -> str:
        return self.units.decode("utf-16-le")

    def selected(self) -> str:
        start, end = self.selection()
        return self.text_between(start, end)

    @staticmethod
    def position_length(text: str) -> int:
        return len(text.encode("utf-16-le")) // 2

    # -- the document port -- #
    def unavailable_reason(self, *, writing: bool) -> str:
        return ""

    def context(self) -> tuple[str, str]:
        return self.text_between(0, self.caret), self.text_between(self.caret, self.caret + 2)

    def selection(self) -> tuple[int, int]:
        anchor = self.caret if self.anchor is None else self.anchor
        return min(anchor, self.caret), max(anchor, self.caret)

    def select(self, start: int, end: int) -> None:
        self.anchor, self.caret = start, end

    def text_between(self, start: int, end: int) -> str:
        return self.units[max(0, start) * 2 : max(0, end) * 2].decode("utf-16-le")

    def remove(self, start: int, end: int) -> None:
        self.units = self.units[: start * 2] + self.units[end * 2 :]
        self.caret = start
        self.anchor = None

    def replace(self, start: int, end: int, text: str) -> tuple[int, int]:
        new = text.encode("utf-16-le")
        self.units = self.units[: start * 2] + new + self.units[end * 2 :]
        self.caret = start + len(new) // 2
        self.anchor = None
        return start, self.caret

    def insert(self, text: str) -> tuple[int, int]:
        start, end = self.selection()
        return self.replace(start, end, text)

    def line_bounds(self) -> tuple[int, int]:
        before = self.text_between(0, self.caret)
        start = self.position_length(before[: before.rfind("\n") + 1])
        return start, len(self.units) // 2

    def last_position(self) -> int:
        return len(self.units) // 2

    def undo(self) -> bool:
        return False


def _controller(editor: _Utf16Editor) -> tuple[DictationController, _Feedback]:
    feedback = _Feedback()
    controller = DictationController(
        recognizer=lambda _c, _p: _Recognizer(),
        document=editor,
        feedback=feedback,
        preferences=lambda: DictationPreferences(),
    )
    controller.start()
    return controller, feedback


def _say(controller: DictationController, text: str) -> None:
    controller.on_phrase(RecognizedPhrase(words_from_text(text)))


# -- the mapping helper ----------------------------------------------------------- #


def test_char_index_is_the_reverse_of_position_length() -> None:
    editor = _Utf16Editor()
    text = f"a{SMILE}b{ROCKET}c"
    for index in range(len(text) + 1):
        assert char_index(editor, text, position_length(editor, text[:index])) == index
    # Half an emoji counts as before it; past the end is clamped.
    assert char_index(editor, text, 2) == 1
    assert char_index(editor, text, 99) == len(text)


def test_without_a_counter_positions_are_characters() -> None:
    assert char_index(object(), "abc", 2) == 2
    assert char_index(object(), "abc", 9) == 3


# -- correction operations -------------------------------------------------------- #


def test_delete_previous_paragraph_after_an_emoji() -> None:
    editor = _Utf16Editor(f"Keep {SMILE} this.\n\nGone {ROCKET} too.")
    controller, _feedback = _controller(editor)
    _say(controller, "delete previous paragraph")
    assert editor.text == f"Keep {SMILE} this."


def test_replace_x_with_y_after_an_emoji() -> None:
    editor = _Utf16Editor(f"{SMILE} Meet on Tuesday. Bye.")
    controller, feedback = _controller(editor)
    _say(controller, "replace Tuesday with Wednesday")
    assert editor.text == f"{SMILE} Meet on Wednesday. Bye."
    # The cursor stays at the end, in positions.
    assert editor.caret == editor.last_position()
    assert feedback.said[-1] == "Replaced Tuesday with Wednesday."


def test_replace_inside_the_last_phrase_after_an_emoji_keeps_scratch_that() -> None:
    editor = _Utf16Editor(f"{SMILE} ")
    controller, _feedback = _controller(editor)
    _say(controller, "see you on Tuesday")
    _say(controller, "replace Tuesday with Wednesday")
    assert editor.text.lower() == f"{SMILE} see you on wednesday"
    _say(controller, "scratch that")
    assert editor.text == f"{SMILE} "


def test_change_that_when_the_last_phrase_holds_an_emoji() -> None:
    editor = _Utf16Editor()
    controller, _feedback = _controller(editor)
    _say(controller, "see you")
    # Put an emoji inside the phrase's own words, as a snippet or paste would.
    last = controller.history.peek()
    assert last is not None
    editor.select(last.end, last.end)
    from quill.core.windows_dictation.history import DictatedPhrase

    inserted = last.inserted + f" {SMILE} Tuesday"
    start, end = editor.replace(last.start, last.end, inserted)
    controller.history.replace_last(DictatedPhrase(inserted, start, end))
    _say(controller, f"change that to see you {SMILE} Friday")
    assert editor.text.endswith("Friday")
    assert "Tuesday" not in editor.text
    assert editor.text.count(SMILE) == 1


# -- spoken selection and navigation ---------------------------------------------- #


def test_select_words_after_an_emoji_selects_those_words() -> None:
    editor = _Utf16Editor(f"{SMILE}{ROCKET} the cat sat.")
    controller, feedback = _controller(editor)
    _say(controller, "select the cat")
    assert editor.selected().lower() == "the cat"
    assert feedback.said[-1].startswith("Selected: the cat")


def test_go_after_words_after_an_emoji_lands_after_them() -> None:
    editor = _Utf16Editor(f"{SMILE} the cat sat.")
    editor.select(0, 0)
    controller, _feedback = _controller(editor)
    _say(controller, "go after the cat")
    assert editor.text_between(0, editor.caret) == f"{SMILE} the cat"


def test_select_the_sentence_after_an_emoji() -> None:
    editor = _Utf16Editor(f"{SMILE} One here. Two {ROCKET} there.")
    controller, _feedback = _controller(editor)
    _say(controller, "select this sentence")
    assert editor.selected().strip() == f"Two {ROCKET} there."


def test_end_of_paragraph_after_an_emoji() -> None:
    editor = _Utf16Editor(f"{SMILE} One {ROCKET} two.\n\nNext.")
    editor.select(0, 0)
    controller, _feedback = _controller(editor)
    _say(controller, "go to end of paragraph")
    assert editor.text_between(0, editor.caret) == f"{SMILE} One {ROCKET} two."


def test_read_selection_reads_the_selected_emoji_text() -> None:
    editor = _Utf16Editor(f"{SMILE}{ROCKET} the cat sat.")
    controller, feedback = _controller(editor)
    _say(controller, "select the cat")
    _say(controller, "read selection")
    assert feedback.said[-1].lower() == "the cat"
