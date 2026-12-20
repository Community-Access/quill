"""Copy buttons say whether the text really reached the clipboard (#4698 rows 14, 28).

Each of these opened the clipboard and, when Open failed, said nothing -- or,
in Dictation's case, said "Copied" anyway. All four now report a refusal with
the shared CLIPBOARD_FAILED sentence, and Copy stays there to try again.
"""

from __future__ import annotations

import pytest

pytest.importorskip("wx")

from quill.ui import outcome_announce  # noqa: E402


@pytest.fixture
def refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(outcome_announce, "write_clipboard_text", lambda _wx, _text: False)


@pytest.fixture
def accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(outcome_announce, "write_clipboard_text", lambda _wx, _text: True)


def _said() -> tuple[list[str], object]:
    said: list[str] = []
    return said, said.append


def test_ai_result_copy_reports_a_refused_clipboard(refused: None) -> None:
    from quill.ui.hosted_ai_result import AiResultFrame

    window = AiResultFrame.__new__(AiResultFrame)
    said, window._announce = _said()  # type: ignore[method-assign]
    window._text = "an answer"
    window._on_copy(None)  # type: ignore[arg-type]
    assert said == [outcome_announce.CLIPBOARD_FAILED]


def test_ai_result_copy_says_copied_when_it_was(accepted: None) -> None:
    from quill.ui.hosted_ai_result import AiResultFrame

    window = AiResultFrame.__new__(AiResultFrame)
    said, window._announce = _said()  # type: ignore[method-assign]
    window._text = "an answer"
    window._on_copy(None)  # type: ignore[arg-type]
    assert said == ["Copied."]


def test_sign_in_code_copy_reports_a_refused_clipboard(refused: None) -> None:
    from quill.ui.hosted_ai_dialogs import AiSignInFrame

    dialog = AiSignInFrame.__new__(AiSignInFrame)
    said, dialog._announce = _said()
    dialog._copy("ABCD-1234")
    assert said == [outcome_announce.CLIPBOARD_FAILED]


def test_dictation_copy_never_says_copied_when_it_was_not(refused: None) -> None:
    from quill.ui.windows_dictation_tools import copy_phrase

    said, say = _said()
    copy_phrase("a phrase", say)
    assert said == [outcome_announce.CLIPBOARD_FAILED]


def test_word_answer_copy_reports_a_refused_clipboard(refused: None) -> None:
    from quill.ui.word_tools_window import WordAnswerFrame

    window = WordAnswerFrame.__new__(WordAnswerFrame)
    said, window._announce = _said()
    window._copy("serendipity")
    assert said == [outcome_announce.CLIPBOARD_FAILED]
