"""Activity: every result this app produced this session, and what you can do about each.

The window over :mod:`quill.core.activity` (qc.md F-10, 7.2 and 7.5). Recent
Problems keeps *failures* across restarts; Activity keeps *everything* that
happened in this session -- saves, refreshes, imports, things that finished
after you closed the window that started them -- with the next actions each
result offers: Retry, Undo, Open, Open Folder. A result spoken while you were
in another window is not gone; it is here, with its buttons.

Shared by every app (QUILL, QUILL Lite, and every app on the shell). The house
ListBox pattern: one whole sentence per row, a details pane, buttons that say
what they do and are dimmed (with the reason as their help) when the selected
row does not offer them. Focus returns to the same result by identity after
the list changes (:func:`quill.core.activity.restore_index`).

**Next actions are closures, kept for this session only.** A result's Retry is
the code that can try *that* write again, which cannot survive a restart --
that is what Recent Problems' retry-by-kind is for. :func:`report_result`
registers them; an evicted result's closures go with it.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core import activity
from quill.core.activity import ActionResult
from quill.ui.outcome_announce import announce_result, write_clipboard_text
from quill.ui.read_only_text import add_reading_field, reading_field, size_window_for_reading

TITLE = "Activity"

#: (operation id, action id) -> callable returning the sentence to say.
_ACTIONS: dict[tuple[str, str], Callable[[], str | None]] = {}


def register_actions(result: ActionResult, actions: dict[str, Callable[[], str | None]]) -> None:
    """Keep *result*'s next-action callables, by its operation id."""
    for action_id, handler in actions.items():
        _ACTIONS[(result.operation_id, action_id)] = handler
    # Bounded with the log: drop closures whose result has been evicted.
    live = {r.operation_id for r in activity.LOG.recent()}
    for key in [key for key in _ACTIONS if key[0] not in live]:
        del _ACTIONS[key]


def can_run(result: ActionResult | None, action_id: str) -> bool:
    return (
        result is not None
        and result.has(action_id)
        and (result.operation_id, action_id) in _ACTIONS
    )


def run_action(result: ActionResult, action_id: str) -> str:
    """Run one next action; what to say either way. Never raises."""
    handler = _ACTIONS.get((result.operation_id, action_id))
    label = next((a.label for a in result.next_actions if a.id == action_id), action_id)
    if handler is None:
        return f"{label} is not available for this result any more."
    try:
        return handler() or f"{label}: done."
    except Exception as error:  # noqa: BLE001 - an action that fails must say so
        return f"{label} did not work: {error}."


def report_result(
    host: Any,
    result: ActionResult,
    actions: dict[str, Callable[[], str | None]] | None = None,
) -> ActionResult:
    """Record *result*, keep its actions, and say it if it is to be said.

    The one call a feature makes when something finishes. Speech goes through
    the host's own ``_announce`` (so verbosity, braille, earcons and the
    transcript all apply); a ``review`` result is only recorded.
    """
    activity.LOG.record(result)
    if actions:
        register_actions(result, actions)
    if result.importance == activity.SPEAK:
        announce = getattr(host, "_announce", None)
        if callable(announce):
            announce(result.spoken())
    return result


def repeat_last_result(host: Any) -> str:
    """Say the newest important result again, with what can be done about it."""
    latest = activity.LOG.latest_important()
    if latest is None:
        said = "Nothing to repeat yet: no result has been reported in this session."
    else:
        said = latest.spoken()
        offered = [a.label for a in latest.next_actions if can_run(latest, a.id)]
        if offered:
            said += " Activity offers " + ", ".join(offered) + "."
    host._announce(said)
    return said


#: The buttons, in order: (action id, label, help when available).
_BUTTONS = (
    (activity.RETRY.id, "&Retry", "Tries the selected action again, the same way."),
    (activity.UNDO.id, "&Undo", "Undoes the selected action, if it can still be undone."),
    (activity.OPEN.id, "O&pen", "Opens what the selected action made or changed."),
    (
        activity.OPEN_FOLDER.id,
        "Open &Folder",
        "Opens the folder involved -- for a failed save, the folder the file "
        "lives in, so you can see whether the disk is full or the folder is "
        "read only.",
    ),
)


def _summary(results: list[ActionResult], host: Any = None) -> str:
    """The results' summary, then what is still running (qc.md X-04): a long
    download batch or a slow open is listed while it works, not only after.

    *host* adds the family's shared background work this process's log does not
    hold (transcription plan 6): a transcription another app is running, read
    from the shared queue, and every model download."""
    text = activity.summary_sentence(results)
    working = [progress.spoken() for progress in activity.LOG.active()]
    if host is not None:
        from quill.ui.work_progress_commands import activity_lines

        try:
            working.extend(activity_lines(host))
        except Exception:  # noqa: BLE001 - Activity opens whatever the queue says
            pass
    if working:
        text += " Still working: " + "; ".join(working) + "."
    return text


def show_activity(host: Any) -> None:
    """Open the Activity window. Modal, house pattern; changes nothing by itself."""
    import wx

    from quill.ui.activity_downloads import recent_activity
    from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids

    results = recent_activity(host)
    parent = getattr(host, "frame", None) or getattr(host, "_ai_parent", lambda: None)()
    dialog = wx.Dialog(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    root = wx.BoxSizer(wx.VERTICAL)

    summary_label = wx.StaticText(dialog, label=_summary(results, host))
    root.Add(summary_label, 0, wx.ALL, 8)
    root.Add(wx.StaticText(dialog, label="&What happened:"), 0, wx.LEFT | wx.RIGHT, 8)
    listbox = wx.ListBox(dialog, choices=[r.row() for r in results], style=wx.LB_SINGLE)
    listbox.SetName("What happened")
    listbox.SetHelpText(
        "Results from this session and recent speech model downloads, newest first. "
        "Download history is shared with Progress and survives a restart. "
        "Choose Forget in Progress to remove a download from history."
    )
    root.Add(listbox, 1, wx.EXPAND | wx.ALL, 8)

    root.Add(wx.StaticText(dialog, label="&Details:"), 0, wx.LEFT | wx.RIGHT, 8)
    details = reading_field(dialog, name="Details", min_lines=10)
    details.SetHelpText(
        "Everything about the selected result: the full sentence, the reason, "
        "when it happened and what you can do. Read only."
    )
    add_reading_field(root, details, border=8)

    row = wx.BoxSizer(wx.HORIZONTAL)
    buttons: dict[str, Any] = {}
    for action_id, label, help_text in _BUTTONS:
        button = wx.Button(dialog, label=label)
        button.SetHelpText(help_text)
        buttons[action_id] = button
        row.Add(button, 0, wx.RIGHT, 6)
    copy_btn = wx.Button(dialog, label="&Copy Details")
    copy_btn.SetHelpText("Copies the selected result's details as text, for a support message.")
    clear_btn = wx.Button(dialog, label="C&lear List")
    clear_btn.SetHelpText(
        "Clears this session's results. Download history stays until you choose Forget "
        "in Progress. Recent Problems keeps its own record of failures."
    )
    close_btn = wx.Button(dialog, wx.ID_CLOSE, label="Close")
    close_btn.SetHelpText("Close Activity. Speech model downloads stay in Progress.")
    for button in (copy_btn, clear_btn, close_btn):
        row.Add(button, 0, wx.RIGHT, 6)
    root.Add(row, 0, wx.ALL, 8)
    dialog.SetSizer(root)
    size_window_for_reading(dialog)
    apply_modal_ids(dialog, affirmative_id=close_btn.GetId(), escape_id=close_btn.GetId())

    live: list[ActionResult] = list(results)

    def _selected() -> ActionResult | None:
        index = listbox.GetSelection()
        if index == wx.NOT_FOUND or index >= len(live):
            return None
        return live[index]

    def _sync() -> None:
        current = _selected()
        details.SetValue(current.details_text() if current is not None else "")
        for action_id, button in buttons.items():
            available = can_run(current, action_id)
            if not available and button.HasFocus():
                listbox.SetFocus()
            button.Enable(available)
        copy_btn.Enable(current is not None)
        clear_btn.Enable(bool(activity.LOG.recent()))

    def _refill(keep: str | None, previous: int) -> None:
        live[:] = recent_activity(host)
        listbox.Set([r.row() for r in live])
        summary_label.SetLabel(_summary(live, host))
        index = activity.restore_index([r.operation_id for r in live], keep, previous)
        if index >= 0:
            listbox.SetSelection(index)
        _sync()

    def _run(action_id: str) -> None:
        current = _selected()
        if current is None:
            host._announce("No result is selected.")
            return
        if not can_run(current, action_id):
            return
        previous = listbox.GetSelection()
        host._announce(run_action(current, action_id))
        _refill(current.operation_id, previous)

    def _default_action(_event: Any) -> None:
        current = _selected()
        if current is None:
            return
        for action_id, _label, _help in _BUTTONS:
            if can_run(current, action_id):
                _run(action_id)
                return
        details.SetFocus()

    def _on_copy(_event: Any) -> None:
        current = _selected()
        if current is None:
            return
        text = current.details_text()
        copier = getattr(host, "_copy_text", None)
        if callable(copier):
            copied = copier(text) is not False
        else:
            copied = write_clipboard_text(wx, text)
        announce_result(host._announce, copied, "Details copied.", "Could not copy the details.")

    def _on_clear(_event: Any) -> None:
        # A disabled Clear button loses focus on Windows.
        listbox.SetFocus()
        removed = activity.LOG.clear()
        _refill(None, -1)
        noun = "result" if removed == 1 else "results"
        message = f"Cleared {removed} session {noun}."
        if live:
            message += " Download history remains. Choose Forget in Progress to remove a row."
        host._announce(message)

    for action_id, button in buttons.items():
        button.Bind(wx.EVT_BUTTON, lambda _e, a=action_id: _run(a))
    copy_btn.Bind(wx.EVT_BUTTON, _on_copy)
    clear_btn.Bind(wx.EVT_BUTTON, _on_clear)
    close_btn.Bind(wx.EVT_BUTTON, lambda _e: dialog.EndModal(wx.ID_CLOSE))
    listbox.Bind(wx.EVT_LISTBOX, lambda _e: _sync())
    apply_listbox_activation(listbox, _default_action)
    if live:
        listbox.SetSelection(0)
    _sync()
    wx.CallAfter(listbox.SetFocus)
    try:
        shower = getattr(host, "_show_modal_dialog", None)
        if callable(shower):
            shower(dialog, TITLE)
        else:  # pragma: no cover - every host has one
            from quill.ui.dialog_contract import show_modal_dialog

            show_modal_dialog(dialog, TITLE, announce=getattr(host, "_announce", None))
    finally:
        dialog.Destroy()


class ActivityMixin:
    """The frame's side: two commands, and the one call features make."""

    def _register_activity_commands(self) -> None:
        commands: Any = self.commands  # type: ignore[attr-defined]
        binding_for = getattr(self, "_binding_for", None)
        rows: list[tuple[str, str, Callable[[], Any]]] = [
            ("app.activity", "Activity...", self.open_activity),
            ("app.repeat_last_result", "Repeat Last Result", self.repeat_last_result),
        ]
        say_progress = getattr(self, "cmd_say_progress", None)
        if callable(say_progress):  # transcription plan 6: QUILL's Help row
            rows.append(("app.say_progress", "Say Progress", say_progress))
        for command_id, label, handler in rows:
            commands.try_register(
                command_id,
                label,
                handler,
                keybinding=binding_for(command_id) if callable(binding_for) else None,
                feature_id="core.app",
            )

    def open_activity(self) -> None:
        show_activity(self)

    def repeat_last_result(self) -> None:
        repeat_last_result(self)

    def report_result(
        self,
        result: ActionResult,
        actions: dict[str, Callable[[], str | None]] | None = None,
    ) -> ActionResult:
        return report_result(self, result, actions)


__all__ = [
    "TITLE",
    "ActivityMixin",
    "can_run",
    "register_actions",
    "repeat_last_result",
    "report_result",
    "run_action",
    "show_activity",
]
