"""Formatted conversation review retirement on actual Full/Lite owner scopes."""

from __future__ import annotations

import os
import sys

import pytest
import wx
from wx import html

from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_model import RecordKind
from quill.ui import agent_formatted_review as formatted
from quill.ui import ai_conversation_tools as tools
from quill.ui import preview_dialog as preview
from quill.ui.agent_views_host import unregister_live_agent_view
from tests.unit.ui.test_agent_direct_publication_privacy import transition
from tests.unit.ui.test_agent_terminal_history_privacy import FakeTimer, NativeWindow
from tests.unit.ui.test_bound_read_review_scope import Box, _native

PRIVATE = ChatMessage(1, 1, "AI", "Private **formatted** message.")


class Content:
    def __init__(self):
        self.enabled = self.shown = True
        self.focus = 0
        self.body = PRIVATE.text
        self.stopped = False

    def GetChildren(self):
        return []

    def Disable(self):
        self.enabled = False

    def Hide(self):
        self.shown = False

    def IsShown(self):
        return self.shown

    def SetFocus(self):
        self.focus += 1


class Text(Content):
    def ChangeValue(self, value):
        self.body = value


class Html(Content):
    def SetPage(self, value):
        self.body = value


class Browser(Content):
    def Stop(self):
        self.stopped = True


class Dialog(NativeWindow):
    def __init__(self, children):
        super().__init__(31)
        self.children = children
        self.enabled = True
        self.shown = False
        self.modal = False
        self.result = wx.ID_OK
        self.destroyed = False
        self.on_destroy = lambda: None

    def GetChildren(self):
        return self.children

    def Disable(self):
        self.enabled = False

    def Hide(self):
        self.shown = False

    def IsModal(self):
        return self.modal

    def EndModal(self, code):
        self.result = code
        self.Hide()
        self.modal = False

    def CentreOnParent(self):
        pass

    def Destroy(self):
        self.destroyed = True
        self.on_destroy()


@pytest.fixture(params=["quill", "lite"])
def opened(request, monkeypatch):
    window, view, _owner, service = _native(request.param, NativeWindow(10), frame=NativeWindow(11))
    view.model.start_turn("An instruction")
    view.model.append(RecordKind.ANSWER, PRIVATE.text, speaker="AI")
    monkeypatch.setattr(wx, "Dialog", Dialog)
    monkeypatch.setattr(wx, "TextCtrl", Text)
    monkeypatch.setattr(wx, "CallLater", lambda *_: FakeTimer())
    monkeypatch.setattr(html, "HtmlWindow", Html)
    try:
        from wx import html2
    except ImportError:
        # The Linux test wx build can omit WebView entirely. Headless tests
        # model its public native child interface; the native test below
        # does not substitute any actual browser or fallback controls.
        monkeypatch.setattr(wx, "html2", Box(WebView=Browser), raising=False)
    else:
        monkeypatch.setattr(html2, "WebView", Browser)
    dialogs, bodies, fallbacks = [], [], []

    def factory(_parent, _title, body, *_args, **_kwargs):
        bodies.append(body)
        dialog = Dialog([Text(), Html(), Browser()])
        dialogs.append(dialog)
        # Exercise the actual MarkdownPreviewDialog adapter, not a fake
        # show_for_review route or library-scheduled focus callback.
        return Box(dialog=dialog, show_modal=lambda: pytest.fail("unguarded library modal"))

    monkeypatch.setattr(preview, "AccessibleHtmlDialog", factory)
    monkeypatch.setattr(
        tools, "read_message_as_text", lambda _owner, message: fallbacks.append(message) or True
    )
    try:
        yield Box(
            window=window,
            view=view,
            service=service,
            dialogs=dialogs,
            bodies=bodies,
            fallbacks=fallbacks,
            factory=factory,
        )
    finally:
        unregister_live_agent_view(view)


def test_live_formatted_review_normal_append_and_retirement(opened, monkeypatch):
    def normal(dialog, _label):
        dialog.shown = dialog.modal = True
        event = Box(IsShown=lambda: True, Skip=lambda: None)
        dialog.handlers[-1](event)
        assert sum(control.focus for control in dialog.children) == 1
        opened.view.model.append(RecordKind.ANSWER, "New answer")
        assert dialog.shown and all(c.body == PRIVATE.text for c in dialog.children)
        dialog.EndModal(wx.ID_CANCEL)
        return wx.ID_CANCEL

    monkeypatch.setattr(formatted, "show_modal_dialog", normal)
    assert tools.view_message(opened.window, PRIVATE)
    assert opened.dialogs[-1].destroyed
    assert "formatted" in opened.bodies[-1]
    assert not opened.fallbacks

    def retire(dialog, _label):
        dialog.shown = dialog.modal = True
        show = dialog.handlers[-1]
        transition(opened.service)
        assert not dialog.shown and not dialog.enabled
        assert dialog.result == wx.ID_CANCEL
        text, html_body, browser = dialog.children
        assert text.body == ""
        assert "Message hidden" in html_body.body
        assert browser.stopped
        assert all(not c.shown and not c.enabled for c in dialog.children)
        # An already-copied show-event handler cannot revive a retired view.
        show(Box(IsShown=lambda: True, Skip=lambda: None))
        assert not any(c.focus for c in dialog.children)
        return dialog.result

    monkeypatch.setattr(formatted, "show_modal_dialog", retire)
    assert not tools.view_message(opened.window, PRIVATE)
    assert opened.dialogs[-1].destroyed
    assert not opened.fallbacks
    assert not opened.service._presentation_transitions._listeners


@pytest.mark.parametrize("stage", ["render", "constructor", "destroy", "failure"])
def test_original_owner_epoch_spans_render_construction_and_cleanup(opened, monkeypatch, stage):
    render = tools.message_view_html

    def render_body(message):
        body = render(message)
        if stage == "render":
            transition(opened.service)
        return body

    def factory(*args, **kwargs):
        wrapper = opened.factory(*args, **kwargs)
        if stage in ("constructor", "failure"):
            transition(opened.service)
        if stage == "failure":
            # Failure also cannot reopen the stale snapshot as plain text.
            wrapper.dialog.Destroy()
            raise RuntimeError("native constructor failed")
        if stage == "destroy":
            wrapper.dialog.on_destroy = lambda: transition(opened.service)
        return wrapper

    monkeypatch.setattr(tools, "message_view_html", render_body)
    monkeypatch.setattr(preview, "AccessibleHtmlDialog", factory)

    def show(dialog, _label):
        assert stage == "destroy"
        dialog.EndModal(wx.ID_CANCEL)
        return wx.ID_CANCEL

    monkeypatch.setattr(formatted, "show_modal_dialog", show)
    assert not tools.view_message(opened.window, PRIVATE)
    assert not opened.fallbacks
    if stage == "render":
        assert not opened.dialogs
    else:
        dialog = opened.dialogs[-1]
        assert dialog.destroyed
        if stage == "constructor":
            assert not dialog.enabled
            assert all(not c.shown for c in dialog.children)
    assert not opened.service._presentation_transitions._listeners


def test_unknown_native_preview_uses_existing_plain_read_only_view(opened, monkeypatch):
    dialog = Dialog([])
    monkeypatch.setattr(
        preview,
        "AccessibleHtmlDialog",
        lambda *_args, **_kwargs: Box(dialog=dialog, show_modal=lambda: pytest.fail("unknown")),
    )
    assert tools.view_message(opened.window, PRIVATE)
    assert dialog.destroyed and opened.fallbacks == [PRIVATE]
    assert not opened.service._presentation_transitions._listeners


@pytest.mark.parametrize("kind", ["document", "answer"])
def test_actual_reader_routes_never_restore_focus_after_formatted_retirement(
    opened, monkeypatch, kind
):
    from quill.ui.agent_answer_list_panel import AgentAnswerListPanel
    from quill.ui.agent_document_panel import AgentDocumentPanel

    focused, selected = [], []
    panel = Box(
        GetParent=lambda: opened.window,
        _model=opened.view.model,
        _message=lambda: PRIVATE,
        _announce=lambda _text: None,
        _reviewing=False,
        focus_messages=lambda: focused.append(True),
        text=Box(
            GetValue=lambda: PRIVATE.text,
            GetSelection=lambda: (1, 4),
            IsShownOnScreen=lambda: True,
            SetSelection=lambda *args: selected.append(args),
        ),
    )

    def show(dialog, _label):
        dialog.shown = dialog.modal = True
        transition(opened.service)
        assert not dialog.shown and dialog.result == wx.ID_CANCEL
        return dialog.result

    monkeypatch.setattr(formatted, "show_modal_dialog", show)
    if kind == "document":
        AgentDocumentPanel._show_view(panel, formatted=True)
    else:
        AgentAnswerListPanel.formatted_view(panel)
    assert not focused and not selected
    assert not opened.fallbacks
    assert not opened.service._presentation_transitions._listeners


def test_unrelated_markdown_preview_still_uses_library_modal(monkeypatch):
    shown = []
    monkeypatch.setattr(
        preview,
        "AccessibleHtmlDialog",
        lambda *_args, **_kwargs: Box(show_modal=lambda: shown.append(True)),
    )
    preview.MarkdownPreviewDialog(None, "Ordinary preview", "<p>Ordinary text</p>").show()
    assert shown == [True]


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native formatted review requires wx display",
)
@pytest.mark.parametrize("app", ["quill", "lite"])
def test_actual_native_formatted_preview_cancels_and_hides_on_owner_epoch(
    app, wx_session_app, monkeypatch
):
    window = wx.Frame(None)
    window, view, _owner, service = _native(app, window, frame=window)
    results = []

    def show(dialog, _label):
        controls = formatted._content_controls(dialog)
        assert controls

        def retire():
            transition(service)
            # On MSW IsModal remains true until the actual loop unwinds.
            results.append(
                not dialog.IsShown()
                and not dialog.IsEnabled()
                and dialog.GetReturnCode() == wx.ID_CANCEL
                and all(
                    not c.IsShown()
                    and not c.IsEnabled()
                    and (not isinstance(c, wx.TextCtrl) or c.GetValue() == "")
                    for c in controls
                )
            )

        wx.CallAfter(retire)
        code = dialog.ShowModal()
        assert code == wx.ID_CANCEL and not dialog.IsModal()
        return code

    monkeypatch.setattr(formatted, "show_modal_dialog", show)
    try:
        assert not tools.view_message(window, PRIVATE)
        assert results == [True]
        assert not service._presentation_transitions._listeners
    finally:
        unregister_live_agent_view(view)
        window.Destroy()
        wx_session_app.Yield()
