"""The record, the toast and the way back when an AI task needs you or ends (#2559).

:mod:`quill.core.ai.task_notify` decides; this spends the decision for every
AI task window and every one-shot AI request in every QuillVille app. The
shape follows :mod:`quill.ui.transcription_notify`:

* **Nothing is spoken here.** These notices exist only for the app in the
  background, and outside the app QUILL never speaks (code.md 5.3). In front,
  the task window's own announcement has already said it.
* **The record is written first** (:func:`quill.core.notifications.add_notice`),
  so a toast that Focus Assist, quiet hours or the app's toast switch kept back
  is still in Notifications, and opening it there does what choosing the toast
  does.
* **The toast** goes through :func:`quill.ui.toast.show_toast`, with the
  sound-scheme cue only when it was really shown and this app's sounds are on.
  It is kept, and closed when the person comes back to the window, when they
  answer, and when the task stops -- an answered question must not sit in the
  notification centre still looking as if it needs an answer.
* **Choosing it** (the toast, or Enter in Notifications) brings the task's
  window forward, where its own activation asks the waiting question. A
  window that has closed since brings the app's main window forward instead.

**The owner** is the app's hosted-AI mixin (:class:`~quill.ui.hosted_ai_commands.HostedAiMixin`):
it answers who the app is, where its settings are, its parent window and its
sound cue. One :class:`TaskNotifier` per app, made by :func:`notifier_for`.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from typing import Any
from uuid import uuid4

from quill.core.ai import task_notify
from quill.ui.agent_presenting_output import presenting
from quill.ui.ai_task_notice_privacy import protected_notice, show_task_toast

__all__ = [
    "BUTTON_LABEL",
    "TaskNotifier",
    "add_level_choice",
    "choose_level",
    "level_for",
    "notifier_for",
    "open_target",
    "preference_action",
    "rise",
    "set_level",
]

#: Window key -> (window, notifier). In this process only: a notice another
#: app raised names that app, and opening it here says so.
_WINDOWS: dict[str, tuple[Any, TaskNotifier]] = {}
#: App name -> its notifier, for a notice whose window is ``app`` or gone.
_APPS: dict[str, TaskNotifier] = {}
_COUNTER = itertools.count(1)
#: This run's mark on every window key: notices outlive the run on disk, and an
#: old notice must miss (and bring the app forward) rather than name a new window.
_RUN = uuid4().hex[:8]
#: The key of a notice about the app itself (a one-shot request).
APP_KEY = "app"

_CUES = {
    task_notify.EVENT_NEEDS_YOU: "question",
    task_notify.EVENT_FAILED: "ai_error",
    task_notify.EVENT_FINISHED: "task_complete",
}


# -- the level ----------------------------------------------------------------- #


def _app_name(ai_host: Any) -> str:
    """The app's own name: its AI agent name, else the name its sounds go by."""
    for name in ("ai_agent_name", "_app_sounds_name"):
        value = str(getattr(ai_host, name, "") or "").strip()
        if value:
            return value
    return "QUILL"


def level_for(ai_host: Any) -> str:
    """This app's level: its settings field where it has one, else its row in the store."""
    settings = getattr(ai_host, "settings", None)
    if settings is not None and hasattr(settings, task_notify.SETTING):
        return task_notify.normalize_level(getattr(settings, task_notify.SETTING))
    try:
        from quill.core.paths import app_data_dir

        return task_notify.load_level(app_data_dir(), _app_name(ai_host))
    except Exception:  # noqa: BLE001 - an unreadable store is the default, off
        return task_notify.DEFAULT_LEVEL


def set_level(ai_host: Any, level: str) -> None:
    """Store *level* where :func:`level_for` reads it."""
    value = task_notify.normalize_level(level)
    settings = getattr(ai_host, "settings", None)
    if settings is not None and hasattr(settings, task_notify.SETTING):
        setattr(settings, task_notify.SETTING, value)
        save = getattr(ai_host, "save_settings", None)
        if callable(save):
            save()
            _configure_saved_reminders(ai_host)
            return
    # No settings field, or none that this host can save: the per-app store.
    from quill.core.paths import app_data_dir

    task_notify.save_level(app_data_dir(), _app_name(ai_host), value)
    _configure_saved_reminders(ai_host)


def _configure_saved_reminders(ai_host: Any) -> None:
    notifier = getattr(ai_host, "ai_task_notifier", None)
    main_window = getattr(notifier, "_main_window", None)
    if callable(main_window):
        parent = main_window()
        for owner in getattr(parent, "_saved_placement_owners", {}).values():
            owner.configure()


def choose_level(owner: Any) -> None:
    """The chooser behind every app's Preferences button: three levels, one choice."""
    import wx

    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

    host = owner._ai_host()
    current = level_for(host)
    labels = [task_notify.LEVEL_LABELS[level] for level in task_notify.LEVELS]
    # Over the window that pressed the button (Preferences), not behind it.
    dialog = wx.SingleChoiceDialog(
        wx.GetActiveWindow() or owner._ai_parent(),
        "When an AI task needs your answer, stops or finishes while this app is in "
        "the background, show a Windows notification:",
        CHOOSER_TITLE,
        labels,
    )
    try:
        dialog.SetHelpText(BUTTON_HELP)  # F1 on the chooser says what it is for
        from quill.ui.accessible_names import set_accessible_name

        for child in dialog.GetChildren():
            if isinstance(child, wx.ListBox):  # named for the setting, not the prompt
                set_accessible_name(child, CHOICE_LABEL.replace("&", ""))
        dialog.SetSelection(task_notify.LEVELS.index(current))
        apply_modal_ids(
            dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="OK",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        announce = getattr(owner, "_announce", None)
        if show_modal_dialog(dialog, CHOOSER_TITLE, announce=announce) != wx.ID_OK:
            return
        chosen = task_notify.LEVELS[max(0, dialog.GetSelection())]
    finally:
        dialog.Destroy()
    if chosen != current:
        set_level(host, chosen)


CHOOSER_TITLE = "AI Task Notifications"
#: The Preferences button, the same in every app. No access key, as App Sounds
#: Play On has none: it joins windows whose letters are spent (GATE-14).
BUTTON_LABEL = "AI Task Notifications..."
BUTTON_HELP = (
    "Choose whether a Windows notification tells you when an AI task needs your "
    "answer, stops or finishes while this app is in the background: Off, the "
    "default; Only when a task needs me; or Every finished turn. Choosing the "
    "notification brings the task back. Each one is also kept in Notifications."
)
#: Find a setting's key for the button, in the apps whose Preferences declare theirs.
SETTING_KEY = "ai.task_notify"


def preference_action(owner: Any, *, key: str = SETTING_KEY) -> Any:
    """The AI Task Notifications button for an app's Preferences window."""
    from quill.ui.app_preferences_dialog import PreferenceAction

    return PreferenceAction(BUTTON_LABEL, BUTTON_HELP, lambda: choose_level(owner), key=key)


CHOICE_LABEL = "&Notify me about AI tasks"


def add_level_choice(panel: Any, sizer: Any, service: Any, announce: Any, pad: int) -> Any:
    """The level as a labelled choice, saved the moment it changes (Choose Your AI).

    It is in every app's Choose Your AI because every app has AI and not every
    app has a Preferences window. *service* is the app's AI service, whose app
    holds the setting. Saved at once, like Choose Your AI's model: the screen reader has already
    said the new choice, so nothing more is announced unless saving failed.
    """
    import wx

    from quill.ui.accessible_names import set_accessible_name

    ai_host = getattr(service, "_app", None)
    label = wx.StaticText(panel, label=CHOICE_LABEL)
    choice = wx.Choice(
        panel, choices=[task_notify.LEVEL_LABELS[level] for level in task_notify.LEVELS]
    )
    set_accessible_name(choice, CHOICE_LABEL.replace("&", ""))
    choice.SetHelpText(
        "Whether a Windows notification tells you when an AI task needs your "
        "answer, stops or finishes while this app is in the background. Off is "
        "the default. Choosing the notification brings the task back, and each "
        "one is also kept in Notifications. Your choice is saved at once."
    )
    choice.SetSelection(task_notify.LEVELS.index(level_for(ai_host)))

    def chosen(_event: Any) -> None:
        index = choice.GetSelection()
        if not 0 <= index < len(task_notify.LEVELS):
            return
        try:
            set_level(ai_host, task_notify.LEVELS[index])
        except OSError:
            announce("Your choice could not be saved.")

    choice.Bind(wx.EVT_CHOICE, chosen)

    def refresh(event: Any) -> None:  # changed in Preferences meanwhile: show it
        event.Skip()
        if event.GetActive() and choice:
            choice.SetSelection(task_notify.LEVELS.index(level_for(ai_host)))

    panel.GetTopLevelParent().Bind(wx.EVT_ACTIVATE, refresh)
    sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, pad)
    sizer.Add(choice, 0, wx.EXPAND | wx.ALL, pad)
    return choice


# -- the notifier ---------------------------------------------------------------- #


def _in_front() -> bool:
    from quill.ui.transcription_notify import app_in_front

    return app_in_front()


def _accepts() -> bool:
    from quill.platform.windows.notification_state import accepts_notifications

    return accepts_notifications()


def _held_back(kind: str) -> bool:
    try:
        from quill.ui.quiet_hours_ui import held_back

        return bool(held_back(kind))
    except Exception:  # noqa: BLE001 - an unreadable quiet window holds nothing
        return False


def _show_toast(title: str, body: str, **kwargs: Any) -> Any:
    from quill.ui.toast import show_toast

    return show_toast(title, body, **kwargs)


def _after(function: Callable[..., Any], *args: Any) -> None:
    try:
        import wx

        wx.CallAfter(function, *args)
    except Exception:  # noqa: BLE001 - no loop: run it now
        function(*args)


def rise(window: Any) -> bool:
    """Bring *window* forward through Windows' focus-stealing rule. False when it is gone."""
    if window is None or not window:
        return False
    deleting = getattr(window, "IsBeingDeleted", None)
    if callable(deleting) and deleting():
        return False  # closed, its destruction still pending
    for name, args in (("Iconize", (False,)), ("Show", ()), ("Raise", ())):
        method = getattr(window, name, None)
        if callable(method):
            try:
                method(*args)
            except Exception:  # noqa: BLE001 - a window that will not rise is still there
                pass
    window = _modal_over(window) or window  # a question open over it takes the keys
    handle = getattr(window, "GetHandle", None)
    if callable(handle):
        try:
            from quill.platform.windows.foreground import force_foreground_window

            force_foreground_window(int(handle()))
        except Exception:  # noqa: BLE001 - off Windows, Raise was the whole job
            pass
    return True


def _modal_over(window: Any) -> Any:
    """The modal dialog open over *window*, raised with it; ``None`` when there is none."""
    try:
        import wx

        for top in wx.GetTopLevelWindows():
            is_modal = getattr(top, "IsModal", None)
            if top is window or not callable(is_modal) or not top.IsShown() or not is_modal():
                continue
            parent = top.GetParent()
            while parent is not None and parent is not window:
                parent = parent.GetParent()
            if parent is window:
                top.Raise()
                return top
    except Exception:  # noqa: BLE001 - no wx, or a window going: nothing is modal
        return None
    return None


class TaskNotifier:
    """One app's AI task notices: what was raised, for which window, and the way back."""

    def __init__(self, owner: Any, *, path: Any = None) -> None:
        self._owner = owner
        #: The Notifications file; ``None`` is the app's own (its data folder's).
        self._path = path
        #: Window key -> the toast still on screen for it.
        self._live: dict[str, Any] = {}
        #: Window key -> notice ids still unread because of it.
        self._unread: dict[str, list[str]] = {}
        _APPS[self.app_name] = self

    # -- what the owner answers -- #

    def _host(self) -> Any:
        return self._owner._ai_host()

    @property
    def app_name(self) -> str:
        try:
            return _app_name(self._host())
        except Exception:  # noqa: BLE001 - an owner still starting is QUILL
            return "QUILL"

    def level(self) -> str:
        try:
            return level_for(self._host())
        except Exception:  # noqa: BLE001 - unsure is off
            return task_notify.DEFAULT_LEVEL

    def _toasts_on(self) -> bool:
        settings = getattr(self._host(), "settings", None)
        return bool(getattr(settings, "toasts_enabled", True))

    def _main_window(self) -> Any:
        parent = getattr(self._owner, "_ai_parent", None)
        try:
            return parent() if callable(parent) else None
        except Exception:  # noqa: BLE001 - no parent: a parentless toast
            return None

    def _sounds_on(self) -> bool:
        try:
            from quill.ui.app_sounds import sounds_on

            return bool(sounds_on(self._owner))
        except Exception:  # noqa: BLE001 - no sound stack: nothing would play anyway
            return False

    def _cue(self, event: str) -> None:
        cue = getattr(self._owner, "_ai_cue", None)
        name = _CUES.get(event, "")
        if callable(cue) and name and self._sounds_on():
            cue(name)

    # -- windows -- #

    def key_for(self, window: Any) -> str:
        """The key this notifier knows *window* by, registering it the first time."""
        if window is None:
            return APP_KEY
        key = getattr(window, "_ai_notice_key", "")
        if not key:
            key = f"{_RUN}-{next(_COUNTER)}"
            try:
                window._ai_notice_key = key
            except Exception:  # noqa: BLE001 - a window that takes no attribute is the app
                return APP_KEY
        _WINDOWS[key] = (window, self)
        return key

    def forget(self, window: Any) -> None:
        """The window is closing: close its toast, keep its record."""
        key = getattr(window, "_ai_notice_key", "")
        if key:
            self.close(key)
            _WINDOWS.pop(key, None)

    # -- telling -- #

    def tell(self, event: str, name: str, *, project: bool = False, window: Any = None) -> bool:
        """Record *event* and raise its toast when every rule allows. True when recorded.

        Never speaks, wherever the person is: in front, nothing happens here at
        all, because the window's own announcement already told them.
        """
        protected = protected_notice(self, window)
        if protected:
            self.close(window if window is not None else APP_KEY)
            if event == task_notify.EVENT_FINISHED:
                return False
            name = "Task details hidden while presenting"
        level = self.level()
        in_front = _in_front()
        if not task_notify.should_record(event, level=level, in_front=in_front):
            return False
        if protected_notice(self, window):
            self.close(window if window is not None else APP_KEY)
            protected = True
            name = "Task details hidden while presenting"
            if event == task_notify.EVENT_FINISHED:
                return False
        key = self.key_for(window)
        from quill.core import notification_targets

        target = notification_targets.for_ai_task(self.app_name, key)
        notice = task_notify.notice(event, name, project=project, target=target)
        self._record(key, notice)
        if task_notify.should_toast(
            event,
            level=level,
            in_front=in_front,
            toasts_on=self._toasts_on(),
            held_back=_held_back(task_notify.quiet_kind(event)),
            accepts=_accepts(),
        ):
            show_task_toast(self, key, notice, event, window, protected, _show_toast, _after)
        return True

    def _notices_path(self) -> Any:
        """The list this app's Notifications window reads: its data folder's."""
        if self._path is not None:
            return self._path
        from quill.core.notifications import notifications_path

        try:
            return notifications_path(self._host().data_dir)
        except Exception:  # noqa: BLE001 - no data folder of its own: the family's
            return None

    def _record(self, key: str, notice: task_notify.TaskNotice) -> None:
        from quill.core.notifications import add_notice

        try:
            entries = add_notice(
                app=self.app_name,
                title=notice.title,
                body=notice.body,
                target=notice.target,
                category="error" if notice.failed else "info",
                path=self._notices_path(),
            )
        except (OSError, TypeError, ValueError):
            return  # a record that cannot be written must not stop the task
        if entries:
            self._unread.setdefault(key, []).append(entries[-1].id)

    def saved_reminder_due(self, count: int) -> None:
        """A due saved-conversation snooze, never an instruction or running task."""
        if count < 1 or self.level() == task_notify.LEVEL_OFF:
            return
        title = "Saved AI conversation reminder"
        noun = "conversation is" if count == 1 else "conversations are"
        body = f"{count} saved {noun} ready to revisit."
        # Generic content only: saved conversation titles can contain the prompt.
        notice = task_notify.TaskNotice(title, body, task_notify.EVENT_FINISHED)
        key = "saved-conversation-reminders"
        self._record(key, notice)
        if _in_front():
            announce = getattr(self._owner, "_announce", None)
            if callable(announce):
                announce(notice.sentence)
            return
        if (
            self._toasts_on()
            and _accepts()
            and not _held_back(task_notify.quiet_kind(task_notify.EVENT_FINISHED))
        ):
            self.close(key)
            toast = _show_toast(
                title,
                body,
                parent=self._main_window(),
                on_click=lambda: _after(rise, self._main_window()),
            )
            if toast:
                self._live[key] = toast

    # -- after -- #

    def close(self, key_or_window: Any) -> None:
        """Take the toast for this window off screen, if one is still up."""
        key = self._key(key_or_window)
        note = self._live.pop(key, None)
        close = getattr(note, "Close", None)
        if callable(close):
            try:
                close()
            except Exception:  # noqa: BLE001 - a toast already gone is closed
                pass

    def answered(self, key_or_window: Any) -> None:
        """The person answered: no toast, and no record still marked New."""
        key = self._key(key_or_window)
        self.close(key)
        ids = self._unread.pop(key, [])
        if not ids:
            return
        from quill.core.notifications import mark_read

        for notice_id in ids:
            try:
                mark_read(notice_id, path=self._notices_path())
            except (OSError, TypeError, ValueError):
                return

    def open(self, key: str) -> bool:
        """Bring *key*'s window forward, or the app's main window when it has gone."""
        entry = _WINDOWS.get(key)
        if entry is not None and entry[1] is not self:
            return False
        window = entry[0] if entry is not None else None
        self.close(key)
        if protected_notice(self, window):
            return False
        if window is not None and rise(window):
            return True
        _WINDOWS.pop(key, None)
        raised = rise(self._main_window())
        say = getattr(self._owner, "_announce", None)
        if callable(say):  # the app is in front now; otherwise nothing seems to happen
            say(WINDOW_CLOSED)
        return raised

    @staticmethod
    def _key(key_or_window: Any) -> str:
        if isinstance(key_or_window, str):
            return key_or_window
        return str(getattr(key_or_window, "_ai_notice_key", "") or "")


def notifier_for(owner: Any) -> TaskNotifier:
    """The app's one notifier, kept on its AI host so every window shares it."""
    host = owner._ai_host()
    notifier = getattr(host, "ai_task_notifier", None)
    if not isinstance(notifier, TaskNotifier):
        notifier = TaskNotifier(owner)
        try:
            host.ai_task_notifier = notifier
        except Exception:  # noqa: BLE001 - a host that takes no attribute makes one each time
            pass
    return notifier


#: What is said when a notice's task window has closed since: the app comes forward.
WINDOW_CLOSED = "That task's window has closed."
#: What Notifications says for a notice another app raised, or a closed task.
OTHER_APP = "{app} ran that task. Switch to {app} to see it."


def open_target(host: Any, target: str) -> bool:
    """Enter on an AI task notice in Notifications. False when *target* is not one.

    The task's window comes forward when it is still open in this app; a
    question still waiting is asked as the window activates. A closed window
    brings the app forward, and its status says what happened. A notice another
    app raised says which app to switch to.
    """
    from quill.core import notification_targets

    app_name, key = notification_targets.ai_task_parts(target)
    if not app_name:
        return False
    if presenting(host):
        return True
    entry = _WINDOWS.get(key)
    if entry is not None and entry[1].app_name == app_name:
        return entry[1].open(key)
    notifier = _APPS.get(app_name)
    if notifier is not None:
        return notifier.open(key)
    say = getattr(host, "_announce", None)
    if callable(say):
        say(OTHER_APP.format(app=app_name))
    return True
