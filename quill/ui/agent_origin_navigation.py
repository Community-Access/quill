"""Explicit idle-only navigation between a task and its originating editor.

No provider, broker or document mutation is performed. A return is a weak,
one-use receipt from the exact task that requested the editor, never a guess
based on an active task, matching filename or window title.
"""

from __future__ import annotations

import hashlib
import weakref
from dataclasses import dataclass
from typing import Any

import wx

from quill.core.ai.activity_stream import PendingQueue
from quill.core.ai.conversation_model import ConversationModel
from quill.ui.agent_views_host import ViewPosition

_TOKEN = "_agent_origin_return"
_IDLE_STATES = {"Idle", "Done", "Stopped"}


def _modal_open() -> bool:
    return bool(
        wx.GetApp()
        and any(
            isinstance(window, wx.Dialog) and window.IsModal() for window in wx.GetTopLevelWindows()
        )
    )


def _blocked(views: Any) -> bool:
    window = views.window
    model = views.model
    policy = getattr(window, "_presentation_policy", None) or getattr(model, "policy", None)
    waiting = getattr(window, "_plan_review_waiting", None)
    broker_waiting = getattr(getattr(window, "pending", None), "waiting", None)
    return bool(
        not window
        or getattr(views, "_closed", False)
        or getattr(window, "_closing", False)
        or getattr(window, "_running", False)
        or getattr(window, "_busy", False)
        or getattr(window, "_held", "")
        or getattr(policy, "enabled", False)
        or (callable(waiting) and waiting())
        or (callable(broker_waiting) and broker_waiting())
        or model.session.state not in _IDLE_STATES
        or any(record.state == "pending" for record in model.records)
        or _modal_open()
    )


def _digest(text: str) -> bytes:
    return hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).digest()


@dataclass(frozen=True)
class ReturnToken:
    origin: weakref.ReferenceType[EditorOrigin]
    views: weakref.ReferenceType[Any]
    model: weakref.ReferenceType[Any]
    model_id: str
    look: str
    position: ViewPosition
    draft_digest: bytes | None
    draft_selection: tuple[int, int]

    def matches(self, views: Any) -> bool:
        return (
            not _blocked(views)
            and views.model is self.model()
            and views.model.session.id == self.model_id
            and views.look.look == self.look == "workbench"
        )


@dataclass(frozen=True)
class OriginStatusBinding:
    views: weakref.ReferenceType[Any]
    model: weakref.ReferenceType[ConversationModel]
    session_id: str

    def current(self, window: Any) -> ConversationModel | None:
        views, model = self.views(), self.model()
        if (
            views is None
            or model is None
            or not window
            or getattr(views, "_closed", False)
            or getattr(views, "window", None) is not window
            or getattr(window, "_views", None) is not views
            or getattr(views, "model", None) is not model
            or getattr(window, "_model", None) is not model
            or model.session.id != self.session_id
        ):
            return None
        return model


class EditorOrigin:
    """The exact existing Full tab or Lite MDI child at task invocation."""

    def __init__(self, owner: Any, control: Any, parent: Any, tab: Any = None) -> None:
        self.owner = weakref.ref(owner)
        self.control = weakref.ref(control)
        self.parent = weakref.ref(parent)
        self.tab = tab
        self.document = tab.document if tab is not None else None
        self.path = getattr(owner, "path", None)
        self.generation = getattr(owner, "_agent_document_generation", None)
        self.closed = False
        self._destroy_handler = None
        self._status_binding: OriginStatusBinding | None = None

    def bind_status(self, views: Any) -> None:
        """Capture a single original native model, not a later replacement."""
        model = views.model
        if self._status_binding is None and isinstance(model, ConversationModel):
            self._status_binding = OriginStatusBinding(
                weakref.ref(views), weakref.ref(model), model.session.id
            )

    def status_model(self, window: Any, owner: Any) -> ConversationModel | None:
        if self.owner() is not owner or not self.current() or self._status_binding is None:
            return None
        return self._status_binding.current(window)

    def bind_source(self) -> None:
        control = self.control()
        if isinstance(control, wx.Window) and self._destroy_handler is None:
            reference = weakref.ref(self)

            def destroyed(event: Any) -> None:
                origin = reference()
                if origin is not None and event.GetEventObject() is origin.control():
                    origin.close()
                event.Skip()

            self._destroy_handler = destroyed
            control.Bind(wx.EVT_WINDOW_DESTROY, destroyed)

    @classmethod
    def capture(cls, owner: Any) -> EditorOrigin | None:
        try:
            parent, control = owner._ai_parent(), owner._ai_control()
            if not parent or not control or not isinstance(control, wx.Window):
                return None
            if parent is owner and getattr(owner, "control", None) is control:
                app = getattr(owner, "app", None)
                if any(child is owner for child in getattr(app, "frames", ())):
                    return cls(owner, control, parent)
            elif parent is getattr(owner, "frame", None):
                for tab in getattr(owner, "_document_tabs", ()):
                    if tab.editor is control and tab.document is owner.document:
                        return cls(owner, control, parent, tab)
        except (AttributeError, RuntimeError, TypeError):
            pass
        return None

    def valid(self) -> bool:
        if self.closed:
            return False
        owner, control, parent = self.owner(), self.control(), self.parent()
        try:
            if owner is None or not control or not parent:
                return False
            if owner._ai_parent() is not parent:
                return False
            if self.tab is not None:
                return any(
                    tab is self.tab and tab.editor is control and tab.document is self.document
                    for tab in owner._document_tabs
                )
            return (
                parent is owner
                and any(child is owner for child in owner.app.frames)
                and owner.control is control
                and owner.path == self.path
                and getattr(owner, "_agent_document_generation", None) is self.generation
                and not owner._loading
            )
        except (AttributeError, RuntimeError):
            return False

    def current(self) -> bool:
        if not self.valid():
            return False
        owner, control = self.owner(), self.control()
        return bool(
            owner._ai_control() is control
            and (
                owner.document is self.document
                if self.tab is not None
                else owner.app.active_frame is owner
            )
        )

    def activate(self) -> bool:
        if not self.valid():
            return False
        owner, control, parent = self.owner(), self.control(), self.parent()
        try:
            if self.tab is not None:
                index = next(i for i, tab in enumerate(owner._document_tabs) if tab is self.tab)
                owner._select_tab(index)
                if not self.current():
                    return False
                if parent.IsIconized():
                    parent.Iconize(False)
                parent.Show()
                parent.Raise()
                control.SetFocus()
            else:
                owner.app.focus_frame(owner)
            return self.current()
        except (AttributeError, RuntimeError, StopIteration):
            return False

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        owner, control = self.owner(), self.control()
        token = getattr(owner, _TOKEN, None)
        if isinstance(token, ReturnToken) and token.origin() is self:
            setattr(owner, _TOKEN, None)
        if control and self._destroy_handler is not None:
            try:
                control.Unbind(wx.EVT_WINDOW_DESTROY, handler=self._destroy_handler)
            except RuntimeError:
                pass
        self.tab = self.document = self._destroy_handler = None
        self._status_binding = None

    def go(self, views: Any) -> bool:
        if views.look.look != "workbench" or _blocked(views) or not self.valid():
            views._announce(
                "The originating editor is unavailable. Finish or dismiss pending work first."
            )
            return False
        focus = wx.Window.FindFocus()
        active = views.active_panel
        composer = views._composer()
        position = active.capture(focus) if active is not None else ViewPosition()
        draft = _digest(composer.GetValue()) if focus is composer and composer else None
        selection = composer.GetSelection() if draft is not None else (0, 0)
        token = ReturnToken(
            weakref.ref(self),
            weakref.ref(views),
            weakref.ref(views.model),
            views.model.session.id,
            views.look.look,
            position,
            draft,
            selection,
        )
        if not self.activate():
            views._announce("The originating editor is no longer available.")
            return False
        owner = self.owner()
        setattr(owner, _TOKEN, token)
        views._announce("Return to Agent in the editor's AI menu goes back to this task.")
        return True


def return_to_agent(owner: Any) -> bool:
    token = getattr(owner, _TOKEN, None)
    if not isinstance(token, ReturnToken):
        owner._announce("There is no agent waiting to return to this document.")
        return False
    origin, views = token.origin(), token.views()
    if origin is None or views is None or not origin.valid() or not token.matches(views):
        setattr(owner, _TOKEN, None)
        owner._announce("That agent return is no longer available.")
        return False
    if origin.owner() is not owner or not origin.current():
        owner._announce("Switch to the originating document before returning to its agent.")
        return False
    # Consume before changing focus: repeating the command cannot navigate
    # through an old receipt, and no draft text is ever assigned or resent.
    setattr(owner, _TOKEN, None)
    window = views.window
    try:
        if window.IsIconized():
            window.Iconize(False)
        window.Show()
        window.Raise()
        window.SetFocus()
        composer = views._composer()
        if token.draft_digest is not None and composer:
            composer.SetFocus()
            if _digest(composer.GetValue()) == token.draft_digest:
                composer.SetSelection(*token.draft_selection)
        elif token.position.pane and views.active_panel is not None:
            views.active_panel.restore(token.position)
            if token.position.pane == "review" and hasattr(views.active_panel, "review"):
                from quill.ui.agent_look_position import restore_text_range

                restore_text_range(
                    views.active_panel.review, token.position.caret, token.position.selection
                )
        elif views.active_panel is not None:
            views.active_panel.focus_messages()
        else:
            return False
    except RuntimeError:
        return False
    return True


def _is_presenting(*sources: Any) -> bool:
    return any(
        getattr(getattr(source, "_presentation_policy", None), "enabled", False)
        or getattr(getattr(source, "policy", None), "enabled", False)
        for source in sources
    )


def originating_agent_status(owner: Any) -> bool:
    """Read status for exactly the current document's live originating task.

    This is not the app-wide running-first Turn Status route, not a mini bar,
    and does not attach or move the task's composer into the editor.
    """
    if _modal_open():
        owner._announce("Close the open dialog before checking the originating agent.")
        return False
    host_for = getattr(owner, "_ai_host", None)
    host = host_for() if callable(host_for) else None
    if _is_presenting(owner, owner._ai_parent(), host):
        owner._announce("Exit Presenting before checking the originating agent.")
        return False
    current_windows = getattr(owner, "_ai_task_windows", None)
    windows = current_windows() if callable(current_windows) else ()
    candidates: list[tuple[Any, ConversationModel]] = []
    for window in windows:
        if not window or any(window is found for found, _model in candidates):
            continue
        origin = getattr(getattr(window, "_hooks", None), "editor_origin", None)
        if not isinstance(origin, EditorOrigin):
            continue
        model = origin.status_model(window, owner)
        if model is not None:
            candidates.append((window, model))
    if len(candidates) != 1:
        owner._announce(
            "More than one agent originated here. Check a specific task window."
            if candidates
            else "No current originating agent is available for this document."
        )
        return False
    window, model = candidates[0]
    if _is_presenting(owner, owner._ai_parent(), host, window, model):
        owner._announce("Exit Presenting before checking the originating agent.")
        return False
    queue = getattr(window, "pending", None)
    if not isinstance(queue, PendingQueue):
        owner._announce("The originating agent's waiting requests are unavailable.")
        return False
    count = len(queue.waiting())
    noun = "request" if count == 1 else "requests"
    # Only the typed model state and actual owned broker count. No title,
    # instruction, step summary, question content, or external call.
    owner._announce(f"Originating agent: {model.session.state.value}. {count} waiting {noun}.")
    return True


class AgentOriginNavigationMixin:
    def cmd_ai_return_to_agent(self) -> None:
        return_to_agent(self)

    def cmd_ai_originating_agent_status(self) -> None:
        originating_agent_status(self)


def install_origin_navigation(views: Any, origin: EditorOrigin | None) -> None:
    """Append one local menu action after the task's real View menu is built."""

    if origin is None or not origin.current():
        if origin is not None:
            origin.close()
        return
    window = views.window
    bar = window.GetMenuBar()
    index = bar.FindMenu("View") if bar else wx.NOT_FOUND
    if index == wx.NOT_FOUND:
        origin.close()
        return
    menu = bar.GetMenu(index)
    origin.bind_source()
    origin.bind_status(views)
    from quill.core.ai.agent_window_menu import GO_TO_ORIGIN

    item = menu.Append(wx.ID_ANY, GO_TO_ORIGIN)
    window.Bind(wx.EVT_MENU, lambda _event: origin.go(views), item)

    def refresh(event: Any) -> None:
        if event.GetMenu() is menu:
            item.Enable(views.look.look == "workbench" and origin.valid() and not _blocked(views))
        event.Skip()

    def destroyed(event: Any) -> None:
        if event.GetEventObject() is window:
            origin.close()
        event.Skip()

    def update(event: Any) -> None:
        event.Enable(views.look.look == "workbench" and origin.valid() and not _blocked(views))

    item.Enable(views.look.look == "workbench" and origin.valid() and not _blocked(views))
    window.Bind(wx.EVT_UPDATE_UI, update, id=item.GetId())
    window.Bind(wx.EVT_MENU_OPEN, refresh)
    window.Bind(wx.EVT_WINDOW_DESTROY, destroyed)
