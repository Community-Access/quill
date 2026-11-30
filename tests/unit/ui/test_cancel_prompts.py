"""Cancel, Escape and the close box are never an answer (family #3851).

The helpers are tested against a real ``wx`` dialog that is never shown: the
test stands in for the modal runner and says what the person did. Every call
site converted in the same change has a test here or beside its own feature
that fails on the old code, where cancel carried on.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.github.explore_models import ExploreRow  # noqa: E402
from quill.ui import cancel_prompts  # noqa: E402
from quill.ui.cancel_prompts import ask_text, ask_yes_no_cancel, confirm_discard  # noqa: E402
from quill.ui.github_workbench_community import GitHubWorkbenchCommunityMixin  # noqa: E402
from quill.ui.github_workbench_project_admin import GitHubWorkbenchProjectAdminMixin  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    from quill.ui.app_context_help import ensure_help_provider

    app = shared_wx_app()
    ensure_help_provider(wx)
    yield app


# -- ask_text ---------------------------------------------------------------------


def test_ask_text_returns_none_on_cancel_never_an_empty_string(wx_app) -> None:
    assert ask_text(None, "Title", "Prompt:", show_modal=lambda _d, _t: wx.ID_CANCEL) is None


def test_ask_text_returns_none_for_the_close_box_too(wx_app) -> None:
    # Escape and the close box end the modal with something other than OK.
    assert ask_text(None, "Title", "Prompt:", show_modal=lambda _d, _t: wx.ID_CLOSE) is None


def test_ask_text_returns_the_trimmed_text_on_ok_and_empty_is_a_real_answer(wx_app) -> None:
    def typed(dialog: Any, _title: str) -> int:
        dialog.SetValue("  hello  ")
        return wx.ID_OK

    assert ask_text(None, "T", "P:", show_modal=typed) == "hello"
    assert ask_text(None, "T", "P:", show_modal=lambda _d, _t: wx.ID_OK) == ""


# -- ask_yes_no_cancel ------------------------------------------------------------


@pytest.mark.parametrize(
    ("pressed", "expected"),
    [("ID_YES", True), ("ID_NO", False), ("ID_CANCEL", None), ("ID_CLOSE", None)],
)
def test_yes_no_cancel_maps_escape_and_close_to_none(wx_app, pressed, expected) -> None:
    answer = ask_yes_no_cancel(None, "T", "Draft?", show_modal=lambda _d, _t: getattr(wx, pressed))
    assert answer is expected


# -- confirm_discard --------------------------------------------------------------


def test_confirm_discard_does_not_ask_when_nothing_would_be_lost(monkeypatch) -> None:
    def boom(*_a: Any, **_k: Any) -> int:
        raise AssertionError("asked about nothing")

    monkeypatch.setattr(cancel_prompts, "show_message_box", boom)
    assert confirm_discard(None, "this comment", has_input=False) is True


def test_confirm_discard_defaults_to_no_and_only_yes_discards(monkeypatch) -> None:
    seen: list[int] = []

    def answer_with(code: int):
        def fake(_message: str, _caption: str, style: int, _parent: Any = None) -> int:
            seen.append(style)
            return code

        return fake

    monkeypatch.setattr(cancel_prompts, "show_message_box", answer_with(wx.NO))
    assert confirm_discard(None, "this comment") is False
    assert seen[-1] & wx.NO_DEFAULT
    monkeypatch.setattr(cancel_prompts, "show_message_box", answer_with(wx.CANCEL))
    assert confirm_discard(None, "this comment") is False  # Escape keeps the words
    monkeypatch.setattr(cancel_prompts, "show_message_box", answer_with(wx.YES))
    assert confirm_discard(None, "this comment") is True


# -- Workbench: Edit Label (#3764) and Copy Project (#3775) -----------------------


class _LabelWindow(GitHubWorkbenchCommunityMixin):
    def __init__(self, answers: list[str | None]) -> None:
        self.answers = answers
        self.edits: list[tuple[Any, ...]] = []
        self.said: list[str] = []
        self.frame = SimpleNamespace(reload=lambda: None)
        self._explore_client = lambda: SimpleNamespace(
            edit_label=lambda *args: self.edits.append(args)
        )

    def _ask_text_or_none(self, _title: str, _prompt: str, **_kw: Any) -> str | None:
        return self.answers.pop(0)

    def _background(self, _name: str, work: Any, done: Any) -> None:
        done(work())

    def _say(self, text: str) -> None:
        self.said.append(text)


_LABEL = ExploreRow(
    label="bug", detail="x\nColor: #ff0000\nBroken things", repo="o/r", kind="label", key="bug"
)


@pytest.mark.parametrize("answers", [["bug", "ff0000", None], ["bug", None], [None]])
def test_cancel_at_any_label_prompt_changes_nothing(answers: list[str | None]) -> None:
    window = _LabelWindow(list(answers))
    window._do_edit_label(SimpleNamespace(instance="o/r"), _LABEL)
    assert window.edits == [] and window.said == []


def test_an_ok_on_an_empty_description_does_clear_it() -> None:
    window = _LabelWindow(["bug", "ff0000", ""])
    window._do_edit_label(SimpleNamespace(instance="o/r"), _LABEL)
    assert window.edits == [("o/r", "bug", "bug", "ff0000", "")]


class _CopyWindow(GitHubWorkbenchProjectAdminMixin):
    def __init__(self, drafts: bool | None) -> None:
        self.drafts = drafts
        self.worked: list[str] = []
        self.asked = 0

    def _ask_text(self, _title: str, _prompt: str, **kw: Any) -> str:
        return kw.get("value", "x") or "x"

    def _confirm_or_cancel(self, _title: str, _question: str) -> bool | None:
        self.asked += 1
        return self.drafts

    def _token(self) -> str:
        return "t"

    def _background(self, name: str, _work: Any, _done: Any) -> None:
        self.worked.append(name)  # the copy itself is never run here


_PROJECT = ExploreRow(
    label="Plan", detail="", repo="o/r", kind="project", key="PVT_1", title="Plan"
)


def test_escape_at_the_copy_drafts_question_copies_nothing() -> None:
    window = _CopyWindow(None)
    window._do_project_copy(None, _PROJECT)
    assert window.asked == 1 and window.worked == []


@pytest.mark.parametrize("drafts", [True, False])
def test_an_explicit_answer_still_copies(drafts: bool) -> None:
    window = _CopyWindow(drafts)
    window._do_project_copy(None, _PROJECT)
    assert window.worked == ["copy the project"]


# -- Search in Files: a blank Search text keeps the form (#3694) ------------------


def test_blank_search_text_keeps_the_dialog_open_and_says_why(wx_app, tmp_path) -> None:
    from quill.ui.file_search_prompt import prompt_file_search

    messages: list[str] = []
    ended: list[int] = []

    def show_modal(dialog: Any, _label: str) -> int:
        dialog.EndModal = lambda code: ended.append(code)
        event = wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_OK)
        ok = dialog.FindWindowById(wx.ID_OK)
        event.SetEventObject(ok)
        ok.GetEventHandler().ProcessEvent(event)
        return wx.ID_CANCEL

    result = prompt_file_search(
        parent=None,
        default_root=tmp_path,
        replace=True,
        show_modal=show_modal,
        show_message=lambda text, _title, _style: messages.append(text),
    )
    assert result is None
    assert ended == [], "OK with blank Search text must not end the dialog"
    assert messages == ["Search text cannot be blank."]


# -- Comment composer (#3712) -----------------------------------------------------


def _composer(text: str = ""):
    from quill.ui.github_comment_composer import CommentComposer

    return CommentComposer(
        None,
        title="Comment",
        api=None,
        repository="o/r",
        people=(),
        text=text,
        background=lambda _n, _w, _d: None,
        show_modal=lambda _d, _l: wx.ID_CANCEL,
        say=lambda _t: None,
    )


def test_composer_cancel_with_new_words_asks_and_no_keeps_the_dialog(wx_app, monkeypatch) -> None:
    from quill.ui import github_comment_composer as module

    dialog = _composer()
    try:
        dialog.box.SetValue("a long review comment")
        ended: list[int] = []
        dialog.EndModal = lambda code: ended.append(code)
        asked: list[bool] = []

        def decline(*_a: Any, has_input: bool, **_k: Any) -> bool:
            asked.append(has_input)
            return False

        monkeypatch.setattr(module, "confirm_discard", decline)
        assert dialog.leave() is False
        assert asked == [True] and ended == []
        monkeypatch.setattr(module, "confirm_discard", lambda *_a, **_k: True)
        assert dialog.leave() is True and ended == [wx.ID_CANCEL]
    finally:
        dialog.Destroy()


def test_composer_cancel_with_nothing_typed_just_closes(wx_app, monkeypatch) -> None:
    from quill.ui import github_comment_composer as module

    dialog = _composer("opening text")
    try:
        ended: list[int] = []
        dialog.EndModal = lambda code: ended.append(code)
        seen: list[bool] = []

        def fake(*_a: Any, has_input: bool, **_k: Any) -> bool:
            seen.append(has_input)
            return True

        monkeypatch.setattr(module, "confirm_discard", fake)
        dialog.leave()
        assert seen == [False] and ended == [wx.ID_CANCEL]
    finally:
        dialog.Destroy()
