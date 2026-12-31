"""Explicit read-only search of exact same-app live agent tasks.

Not saved-chat search and not a new palette command per result: query/results
are ephemeral, and only the one selected native record may be navigated.
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass
from typing import Any

import wx

from quill.core.ai.activity_stream import PendingQueue
from quill.core.ai.conversation_model import ConversationModel, RecordState, SessionState
from quill.core.ai.live_task_search import (
    MAX_FINGERPRINT_TEXT,
    MAX_PER_TASK,
    MAX_QUERY,
    MAX_RECORDS,
    MAX_RESULTS,
    MAX_TASKS,
    RecordMatch,
    query_text,
    record_fingerprint,
    search_model,
)
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_views_host import LIVE_AGENT_VIEWS, ViewPosition, agent_window_is_live
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.text_entry_field import text_entry_field


@dataclass(frozen=True, slots=True)
class TaskHit:
    view: weakref.ReferenceType[Any]
    model: weakref.ReferenceType[ConversationModel]
    record: RecordMatch


def _scope(owner: Any) -> Any:
    host = getattr(owner, "_ai_host", None)
    return host() if callable(host) else None


def _modal_open() -> bool:
    return bool(
        wx.GetApp()
        and any(
            isinstance(window, wx.Dialog) and window.IsModal() for window in wx.GetTopLevelWindows()
        )
    )


def _eligible(view: Any, scope: Any) -> ConversationModel | None:
    from quill.ui.agent_insight_commands import TaskInsight

    if view is None or scope is None:
        return None
    window = view.window
    if not agent_window_is_live(window, view) or not window.IsShown():
        return None
    model = view.model
    insight = getattr(getattr(window, "_hooks", None), "insight", None)
    if (
        not isinstance(model, ConversationModel)
        or getattr(window, "_model", None) is not model
        or getattr(window, "_views", None) is not view
        or LIVE_AGENT_VIEWS.get(model.session.id) is not view
        or not isinstance(insight, TaskInsight)
        or not insight.belongs_to_app(scope)
        or presenting(window)
    ):
        return None
    return model


def search_open_tasks(
    owner: Any, query: str, *, expected_scope: Any = None
) -> tuple[tuple[TaskHit, ...], bool]:
    """Snapshot the current weak registry, never the saved-chat or disk history routes."""
    scope = _scope(owner)
    if (
        not 2 <= len(query_text(query)) <= MAX_QUERY
        or scope is None
        or (expected_scope is not None and scope is not expected_scope)
    ):
        return (), False
    if _modal_open() or presenting(owner) or presenting(scope) or presenting(owner._ai_parent()):
        return (), False
    results: list[TaskHit] = []
    scanned = 0
    task_number = 0
    limited = False
    for view in tuple(LIVE_AGENT_VIEWS.values()):
        model = _eligible(view, scope)
        if model is None:
            continue
        if task_number >= MAX_TASKS or scanned >= MAX_RECORDS or len(results) >= MAX_RESULTS:
            limited = True
            break
        task_number += 1
        matches = search_model(
            model,
            query,
            task_number=task_number,
            record_limit=min(MAX_PER_TASK, MAX_RECORDS - scanned),
            result_limit=MAX_RESULTS - len(results),
        )
        scanned += matches.scanned
        limited = limited or matches.limited
        results.extend(
            TaskHit(weakref.ref(view), weakref.ref(model), hit) for hit in matches.matches
        )
    return tuple(results), limited


def _navigation_action(view: Any, model: ConversationModel, hit: RecordMatch) -> Any:
    """Choose an existing precise record navigation operation for the current look."""
    look = view.look.look
    panel = view.active_panel
    identity = hit.record_id
    position = ViewPosition(identity, "messages")
    if look == "classic":
        from quill.core.ai.classic_view_position import spans
        from quill.ui.agent_look_position import classic_capture, classic_restore

        control = view.classic
        text = control.GetValue().replace("\r\n", "\n")
        if not any(span.record_id == identity for span in spans(model, text)):
            return None

        def show_classic() -> bool:
            classic_restore(model, control, position)
            return classic_capture(model, control, reading=True).record_id == identity

        return show_classic
    if panel is None:
        return None
    if look in ("answer_list", "workbench"):
        if identity not in panel._messages.ids:
            return None

        def show_review() -> bool:
            if not panel.select_message(identity):
                return False
            panel.focus_review()
            return True

        return show_review
    if look == "outline":
        if identity not in panel._nodes:
            return None

        def show_outline() -> bool:
            if not panel.select_message(identity):
                return False
            panel.focus_messages()
            return True

        return show_outline
    if look == "document":
        if panel._projection.for_id(identity) is None:
            return None
        return lambda: panel.select_message(identity)
    if look == "braille_first":
        if f"{identity}:braille:0" not in panel._rows.ids:
            return None

        def show_braille() -> bool:
            if not panel.select_message(identity):
                return False
            panel.focus_messages()
            return True

        return show_braille
    if look == "terminal":
        if not any(span.identity == identity for span in panel._spans):
            return None

        def show_terminal() -> bool:
            panel.restore(position)
            return panel.capture(panel.output).record_id == identity

        return show_terminal
    if look == "guided":
        from quill.core.ai.conversation_compact_views import guided_answer

        if guided_answer(model, record_id=identity) is None:
            return None

        def show_guided() -> bool:
            panel.restore(position)
            return panel.capture(panel.answer).record_id == identity

        return show_guided
    # The Changes look cannot present arbitrary matching conversation text.
    return None


def _idle_for_navigation(window: Any, model: ConversationModel) -> bool:
    queue = getattr(window, "pending", None)
    plan = getattr(window, "_plan_review_waiting", lambda: False)
    return not (
        getattr(window, "_running", False)
        or getattr(window, "_busy", False)
        or getattr(window, "_held", None)
        or plan()
        or not isinstance(queue, PendingQueue)
        or queue.waiting()
        or model.session.state not in (SessionState.IDLE, SessionState.DONE, SessionState.STOPPED)
        or any(record.state is RecordState.PENDING for record in model.records)
    )


def navigate_task_match(owner: Any, scope: Any, parent: Any, hit: TaskHit) -> bool:
    """After the dialog and palette return, revalidate then focus the selected record."""
    view, model = hit.view(), hit.model()
    if (
        _scope(owner) is not scope
        or owner._ai_parent() is not parent
        or not parent
        or _modal_open()
        or presenting(owner)
        or presenting(scope)
        or presenting(parent)
        or model is None
        or _eligible(view, scope) is not model
        or model.session.id != hit.record.session_id
    ):
        owner._announce("That open task result is no longer available.")
        return False
    focus = wx.Window.FindFocus()
    if focus is None or not (focus is parent or parent.IsDescendant(focus)):
        owner._announce("The editor focus has moved. Search again to go to an open task.")
        return False
    try:
        row = model.record(hit.record.record_id)
    except KeyError:
        owner._announce("That conversation record is no longer available.")
        return False
    if (
        len(row.full_text) > MAX_FINGERPRINT_TEXT
        or row.turn != hit.record.turn
        or record_fingerprint(row) != hit.record.fingerprint
    ):
        owner._announce("That conversation record changed. Search again.")
        return False
    window = view.window
    if not _idle_for_navigation(window, model):
        owner._announce("Finish or settle that task before going to a search result.")
        return False
    try:
        action = _navigation_action(view, model, hit.record)
    except (AttributeError, RuntimeError):
        action = None
    if action is None:
        owner._announce(
            "That record cannot be reached in the task's current look. No look was changed."
        )
        return False
    # Selection was explicit; no composer, runner, permission or saved session
    # is recreated, changed or sent. No other task is raised.
    look = view.look.look
    if window.IsIconized():
        window.Iconize(False)
    window.Raise()
    if (
        _eligible(view, scope) is not model
        or _modal_open()
        or view.look.look != look
        or not _idle_for_navigation(window, model)
        or presenting(owner)
        or presenting(scope)
        or presenting(parent)
        or model.record(row.id) is not row
    ):
        owner._announce("That task changed while opening the search result.")
        return False
    try:
        action = _navigation_action(view, model, hit.record)
        if action is not None and action():
            return True
    except (AttributeError, KeyError, RuntimeError):
        pass
    owner._announce("That record is no longer available in this look.")
    return False


def find_open_agent_tasks(owner: Any) -> None:
    """Menu/palette action: explicit query, then explicit selected native result."""
    parent, scope = owner._ai_parent(), _scope(owner)
    if (
        scope is None
        or _modal_open()
        or presenting(owner)
        or presenting(scope)
        or presenting(parent)
    ):
        owner._announce(
            "Open task search is unavailable while presenting or another dialog is open."
        )
        return
    dialog = wx.TextEntryDialog(
        parent,
        "Search messages, task titles or projects in currently open tasks in this app.",
        "Find in Open Agent Tasks",
    )
    dialog.SetHelpText("Search recorded messages in this app's currently open agent tasks.")
    try:
        entry = text_entry_field(dialog)
        if entry is not None:
            entry.SetMaxLength(MAX_QUERY)
            entry.SetHelpText("Search open tasks in this app; no saved history is read.")
        apply_modal_ids(
            dialog, affirmative_id=wx.ID_OK, affirmative_label="Find", cancel_id=wx.ID_CANCEL
        )
        if show_modal_dialog(dialog, "Find in Open Agent Tasks") != wx.ID_OK:
            return
        query = dialog.GetValue()
    finally:
        dialog.Destroy()
    if not 2 <= len(query_text(query)) <= MAX_QUERY:
        owner._announce("Enter a search of 2 to 128 characters.")
        return
    if owner._ai_parent() is not parent or _scope(owner) is not scope or _modal_open():
        owner._announce("Open task search is no longer available.")
        return
    hits, limited = search_open_tasks(owner, query, expected_scope=scope)
    if not hits:
        owner._announce(
            "No matches in open tasks within the search limits."
            if limited
            else "No matches in open tasks."
        )
        return
    if (
        _modal_open()
        or _scope(owner) is not scope
        or presenting(owner)
        or presenting(scope)
        or presenting(parent)
    ):
        owner._announce("Open task search is no longer available.")
        return
    detail = (
        f"{len(hits)} results from open tasks only. "
        "Choose a record to go there in its current look."
    )
    if limited:
        detail += " The search reached a limit; refine your query."
    choice = wx.SingleChoiceDialog(
        parent, detail, "Open Agent Task Results", [hit.record.label for hit in hits]
    )
    choice.SetHelpText("Choose a current recorded message. Going to a result sends nothing.")
    selected = -1
    try:
        apply_modal_ids(
            choice,
            affirmative_id=wx.ID_OK,
            affirmative_label="Go to result",
            cancel_id=wx.ID_CANCEL,
        )
        if show_modal_dialog(choice, "Open Agent Task Results") == wx.ID_OK:
            selected = choice.GetSelection()
    finally:
        choice.Destroy()
    if 0 <= selected < len(hits):
        # The editor's palette restores its own focus after its command returns.
        wx.CallAfter(navigate_task_match, owner, scope, parent, hits[selected])
