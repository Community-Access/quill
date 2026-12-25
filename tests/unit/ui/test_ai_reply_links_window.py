"""Links and Files (#2533): the window that acts on paths and links in a reply.

What each thing is and what may be done with it is decided in
quill/core/ai/reply_links.py (tests/unit/core/ai/test_reply_links.py). This
checks the window: nothing opens without the question being answered yes, the
target is checked again after the answer, a refusal is spoken with its reason,
and nothing is ever handed to Windows to start.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.ai import reply_links as links  # noqa: E402
from quill.core.ai.reply_links import ReplyTarget  # noqa: E402

pytestmark = pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows paths")


@pytest.fixture(scope="module")
def wx_app():
    from quill.ui.app_context_help import ensure_help_provider

    app = shared_wx_app()
    ensure_help_provider()
    yield app


class _Acts:
    """Every way of opening something, recorded instead of done."""

    def __init__(self, *, answer: bool = True) -> None:
        self.answer = answer
        self.asked: list[str] = []
        self.documents: list[Path] = []
        self.urls: list[str] = []
        self.revealed: list[str] = []
        self.folders: list[str] = []
        self.copied: list[str] = []
        self.rechecks = 0
        self.becomes: dict[str, str] = {}

    def _ask(self, _parent: Any, question: str) -> bool:
        self.asked.append(question)
        return self.answer

    def _recheck(self, target: ReplyTarget) -> ReplyTarget:
        from dataclasses import replace

        self.rechecks += 1
        kind = self.becomes.get(target.path or target.url)
        return replace(target, kind=kind, changed=True) if kind else target

    def actions(self, *, editor: bool = True) -> Any:
        from quill.ui.hosted_ai_reply_links import LinkActions

        return LinkActions(
            product="QUILL",
            open_document=self.documents.append if editor else None,
            open_url=lambda url: self.urls.append(url) or True,
            reveal=self.revealed.append,
            show_folder=self.folders.append,
            copy=lambda text: self.copied.append(text) or True,
            ask=self._ask,
            recheck=self._recheck,
        )


DOC = ReplyTarget(r"C:\work\notes.md", links.DOCUMENT, path=r"C:\work\notes.md")
EXE = ReplyTarget(r"C:\dl\setup.exe", links.PROGRAM, path=r"C:\dl\setup.exe")
BAT = ReplyTarget(r"C:\dl\run.bat", links.SCRIPT, path=r"C:\dl\run.bat")
LNK = ReplyTarget(r"C:\dl\Word.lnk", links.SHORTCUT, path=r"C:\dl\Word.lnk")
DIR = ReplyTarget(r"C:\work", links.FOLDER, path=r"C:\work")
WEB = ReplyTarget("https://example.com/a", links.WEB, url="https://example.com/a")
LOCAL = ReplyTarget("http://localhost/x", links.WEB_REFUSED, url="http://localhost/x")
GONE = ReplyTarget(r"C:\work\gone.md", links.MISSING, path=r"C:\work\gone.md")


def _dialog(targets: list[ReplyTarget], acts: _Acts, said: list[str], **kw: Any) -> Any:
    from quill.ui.hosted_ai_reply_links import ReplyLinksDialog

    return ReplyLinksDialog(None, targets, acts.actions(**kw), said.append)


def test_rows_say_what_each_thing_is(wx_app) -> None:
    acts, said = _Acts(), []
    dialog = _dialog([DOC, EXE, WEB], acts, said)
    try:
        rows = [dialog.list.GetString(n) for n in range(dialog.list.GetCount())]
        assert rows == [
            r"notes.md, document, in C:\work",
            r"setup.exe, program, in C:\dl",
            "https://example.com/a, web link",
        ]
        assert "never opened" in dialog.list.GetHelpText()
        assert dialog._open.GetHelpText() and dialog._folder.GetHelpText()
        assert dialog._copy.GetHelpText()
    finally:
        dialog.Destroy()


def test_open_asks_first_and_no_opens_nothing(wx_app) -> None:
    acts, said = _Acts(answer=False), []
    dialog = _dialog([DOC], acts, said)
    try:
        dialog.open_current()
        assert len(acts.asked) == 1 and r"C:\work\notes.md" in acts.asked[0]
        assert dialog.document_to_open is None and acts.documents == []
        assert said == []  # nothing happened, so nothing is said (GATE-13)
    finally:
        dialog.Destroy()


@pytest.mark.parametrize("target", [EXE, BAT, LNK])
def test_a_program_script_or_shortcut_is_refused_aloud_and_never_asked_about(
    wx_app, target
) -> None:
    acts, said = _Acts(), []
    dialog = _dialog([target], acts, said)
    try:
        dialog.open_current()
        assert acts.asked == [] and dialog.document_to_open is None
        assert acts.documents == [] and acts.urls == [] and acts.folders == []
        assert target.name in said[0] and "Open Folder" in said[0]
    finally:
        dialog.Destroy()


def test_a_program_can_still_be_shown_in_its_folder_and_copied(wx_app) -> None:
    acts, said = _Acts(), []
    dialog = _dialog([EXE], acts, said)
    try:
        dialog.reveal_current()
        dialog.copy_current()
        assert acts.revealed == [r"C:\dl\setup.exe"]
        assert acts.copied == [r"C:\dl\setup.exe"] and said == ["Copied."]
    finally:
        dialog.Destroy()


def test_a_file_swapped_for_a_program_after_yes_is_refused(wx_app) -> None:
    """The check comes after the answer: yes to a document is not yes to
    whatever is at that path a moment later."""
    acts, said = _Acts(), []
    acts.becomes[DOC.path] = links.PROGRAM
    dialog = _dialog([DOC], acts, said)
    try:
        dialog.open_current()
        assert len(acts.asked) == 1 and acts.rechecks == 1
        assert dialog.document_to_open is None and acts.documents == []
        assert said[0].startswith("It has changed since it was listed.")
        assert "program" in dialog.list.GetString(0)  # the row now says what it is
    finally:
        dialog.Destroy()


def test_a_check_that_fails_is_a_refusal(wx_app) -> None:
    from quill.ui.hosted_ai_reply_links import LinkActions, ReplyLinksDialog

    def broken(_target: ReplyTarget) -> ReplyTarget:
        raise OSError("disk went away")

    said: list[str] = []
    opened: list[Path] = []
    actions = LinkActions(open_document=opened.append, ask=lambda *_a: True, recheck=broken)
    dialog = ReplyLinksDialog(None, [DOC], actions, said.append)
    try:
        dialog.open_current()
        assert opened == [] and dialog.document_to_open is None
        assert said == ["notes.md could not be checked, so nothing was opened."]
    finally:
        dialog.Destroy()


def test_a_web_link_opens_in_the_browser_only_after_yes(wx_app) -> None:
    acts, said = _Acts(), []
    dialog = _dialog([WEB], acts, said)
    try:
        dialog.open_current()
        assert "https://example.com/a" in acts.asked[0] and "example.com" in acts.asked[0]
        assert acts.urls == ["https://example.com/a"] and said == []
    finally:
        dialog.Destroy()


def test_a_link_into_this_computer_is_refused_aloud(wx_app) -> None:
    acts, said = _Acts(), []
    dialog = _dialog([LOCAL], acts, said)
    try:
        dialog.open_current()
        assert acts.asked == [] and acts.urls == []
        assert "private network" in said[0]
    finally:
        dialog.Destroy()


def test_a_link_found_private_at_the_moment_of_use_is_refused(wx_app) -> None:
    acts, said = _Acts(), []
    acts.becomes[WEB.url] = links.WEB_REFUSED
    dialog = _dialog([WEB], acts, said)
    try:
        dialog.open_current()
        assert acts.urls == [] and "private network" in said[0]
    finally:
        dialog.Destroy()


def test_a_folder_opens_in_file_explorer(wx_app) -> None:
    acts, said = _Acts(), []
    dialog = _dialog([DIR], acts, said)
    try:
        dialog.open_current()
        assert acts.folders == [r"C:\work"] and acts.documents == []
    finally:
        dialog.Destroy()


def test_a_missing_file_offers_only_copy(wx_app) -> None:
    acts, said = _Acts(), []
    dialog = _dialog([GONE], acts, said)
    try:
        dialog.open_current()
        dialog.reveal_current()
        assert acts.asked == [] and acts.revealed == []
        assert "was not found" in said[0] and "cannot be shown in a folder" in said[1]
    finally:
        dialog.Destroy()


def test_with_no_editor_a_document_is_not_opened_and_the_reason_is_said(wx_app) -> None:
    acts, said = _Acts(), []
    dialog = _dialog([DOC], acts, said, editor=False)
    try:
        dialog.open_current()
        assert dialog.document_to_open is None
        assert "has no editor" in said[0]
    finally:
        dialog.Destroy()


def test_the_document_is_opened_by_the_editor_after_the_list_closes(wx_app, monkeypatch) -> None:
    from quill.ui import hosted_ai_reply_links as module

    acts, said = _Acts(), []

    def modal(dialog: Any, _title: str) -> int:
        dialog.open_current = module.ReplyLinksDialog.open_current.__get__(dialog)
        dialog.EndModal = lambda _code: None  # not shown modally in a test
        dialog.open_current()
        return wx.ID_OK

    monkeypatch.setattr(module, "show_modal_dialog", modal)
    monkeypatch.setattr(
        module.links, "find_in_messages", lambda replies, base=None: [DOC] if replies else []
    )
    module.show_reply_links(None, ["see it"], acts.actions(), said.append)

    assert acts.documents == [Path(r"C:\work\notes.md")]
    assert acts.rechecks == 2  # after the answer, and again beside the act
    assert said == []


def test_a_document_swapped_while_the_list_closed_is_not_opened(wx_app, monkeypatch) -> None:
    from quill.ui import hosted_ai_reply_links as module

    acts, said = _Acts(), []

    def modal(dialog: Any, _title: str) -> int:
        dialog.document_to_open = DOC  # chosen and checked...
        acts.becomes[DOC.path] = links.SCRIPT  # ...then replaced
        return wx.ID_OK

    monkeypatch.setattr(module, "show_modal_dialog", modal)
    monkeypatch.setattr(module.links, "find_in_messages", lambda replies, base=None: [DOC])
    module.show_reply_links(None, ["see it"], acts.actions(), said.append)

    assert acts.documents == [] and "is a script" in said[0]


def test_a_conversation_that_named_nothing_says_so_and_opens_no_window(wx_app) -> None:
    from quill.ui.hosted_ai_reply_links import NO_LINKS, show_reply_links

    acts, said = _Acts(), []
    show_reply_links(None, ["Just words."], acts.actions(), said.append)
    assert said == [NO_LINKS]


def test_a_folder_is_handed_to_explorer_with_a_trailing_backslash(monkeypatch) -> None:
    """So Explorer can never be handed a file to start."""
    from quill.stability import safe_subprocess
    from quill.ui import hosted_ai_reply_links as module

    ran: list[list[str]] = []
    monkeypatch.setattr(
        safe_subprocess, "run_subprocess_safely", lambda argv, **_kw: ran.append(argv)
    )
    module._show_folder(r"C:\work")
    assert ran == [["explorer", "C:\\work\\"]]


# -- the conversation window ---------------------------------------------------- #


def test_the_conversation_window_lists_only_what_the_ai_wrote(wx_app, monkeypatch) -> None:
    from types import SimpleNamespace

    from quill.core.ai.gateway_client import GatewayLimits
    from quill.ui import hosted_ai_reply_links as module
    from quill.ui.hosted_ai_chat import AiChatFrame
    from quill.ui.hosted_ai_chat_more import ChatTools

    class _Service:
        own_key_active = False
        limits = GatewayLimits(max_input_tokens=3000)

        def unavailable_reason(self, _feature: str = "") -> str:
            return ""

        def converse(self, prompt, chunks, history, *, on_done, on_error, **_kw) -> None:  # noqa: ANN001
            on_done("See https://example.com/reply", SimpleNamespace(monthly_cap=1, daily_cap=1), 0)

    shown: dict[str, Any] = {}

    def show(parent, replies, actions, announce, *, base=None) -> None:  # noqa: ANN001
        shown.update(replies=list(replies), actions=actions, base=base)

    monkeypatch.setattr(module, "show_reply_links", show)
    opened: list[Path] = []
    tools = ChatTools(
        product="QUILL Lite", open_file=opened.append, base_folder=lambda: Path(r"C:\proj")
    )
    frame = AiChatFrame(None, _Service(), announce=lambda _s: None, tools=tools)
    try:
        labels = [
            c.GetLabel() for c in frame.GetChildren()[0].GetChildren() if isinstance(c, wx.Button)
        ]
        assert "Lin&ks and Files..." in labels
        frame._message.SetValue(r"Mine is C:\mine\typed.txt")
        frame._send()
        frame._links_and_files()
        assert shown["replies"] == ["See https://example.com/reply"]
        assert shown["base"] == Path(r"C:\proj")
        assert shown["actions"].product == "QUILL Lite"
        assert shown["actions"].open_document == opened.append
    finally:
        frame.Destroy()


def test_an_apps_ask_window_has_the_list_but_no_editor(wx_app, monkeypatch) -> None:
    from quill.core.ai.gateway_client import GatewayLimits
    from quill.ui import hosted_ai_reply_links as module
    from quill.ui.hosted_ai_chat import AiChatFrame

    service = type(
        "S", (), {"own_key_active": False, "limits": GatewayLimits(max_input_tokens=3000)}
    )()
    shown: dict[str, Any] = {}
    monkeypatch.setattr(
        module, "show_reply_links", lambda p, r, actions, a, *, base=None: shown.update(a=actions)
    )
    frame = AiChatFrame(None, service, announce=lambda _s: None)
    try:
        frame._links_and_files()
        assert shown["a"].open_document is None
    finally:
        frame.Destroy()
