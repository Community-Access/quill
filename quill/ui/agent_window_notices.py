"""The agent window's notices outside the app (#2559), for every AI task window.

Mixed into :class:`~quill.ui.agent_window.AgentWindow`, and so into every
document, app and project task window in the family. The window says when a
turn needs you, finished or failed; the app's
:class:`~quill.ui.ai_task_notify.TaskNotifier` (``hooks.notifier``) decides,
records and raises -- only while the app is in the background, and never by
speaking. Here are the window's halves: one "needs you" a turn, the toast
closed when the person comes back, answers or stops, and forgotten with the
window.

**Never spoken outside the app (code.md 5.3).** :meth:`_tell` is how a task
window speaks an outcome: in front it is the announcement as before; with
another program in front it is held -- the status line and the conversation
already carry it -- and said once when the person comes back to the app.
"""

from __future__ import annotations

from typing import Any

from quill.core.ai import task_notify
from quill.ui.agent_presenting_output import presenting, protected_text

__all__ = ["AgentNoticesMixin"]


class AgentNoticesMixin:
    """What a task window tells its app's notifier."""

    _hooks: Any
    _needs_you_told: bool
    #: What a turn said while the app was in the background, said on return.
    _held_words: str = ""
    _held_protected: bool = False

    # -- speech, only in front -- #

    def _tell(self, words: str) -> None:
        """Announce *words* now if the app is in front, else hold them for the return."""
        if not words:
            return
        if _app_in_front():
            self._hooks.announce(protected_text(self, words))
            return
        self._held_protected = presenting(self)
        self._held_words = (
            "A task update was held while presenting." if self._held_protected else words
        )

    def _say_in_front(self, words: str) -> None:
        """For a dialog's own cue: in front it is said; outside, the reader has the title."""
        if _app_in_front():
            self._hooks.announce(protected_text(self, words))

    def _bind_return(self) -> None:
        import wx

        app = wx.GetApp()
        if app is not None:
            app.Bind(wx.EVT_ACTIVATE_APP, self._on_return)

    def _on_return(self, event: Any) -> None:
        event.Skip()
        if event.GetActive() and self._held_words:
            import wx

            wx.CallAfter(self._say_held, presenting(self))

    def _say_held(self, protected_on_return: bool = False) -> None:
        if not self or not self._held_words or not _app_in_front():
            return
        words, self._held_words = self._held_words, ""
        if self._held_protected or protected_on_return or presenting(self):
            words = "A task update was held while presenting."
        self._held_protected = False
        self._hooks.announce(protected_text(self, words))

    # -- notices -- #

    def _notice_name(self) -> str:
        """What a notice calls this task: the window's title, never its text."""
        return self.GetTitle() if self else ""  # type: ignore[attr-defined]

    def _notice_is_project(self) -> bool:
        return False

    def _notify(self, event: str) -> bool:
        """Tell the app's notifier; it records and raises only in the background."""
        notifier = self._hooks.notifier
        if notifier is None:
            return False
        if presenting(self) and event == task_notify.EVENT_FINISHED:
            self._close_notice()
            return False
        try:
            return bool(
                notifier.tell(
                    event,
                    "Task details hidden while presenting"
                    if presenting(self)
                    else self._notice_name(),
                    project=self._notice_is_project(),
                    window=self if self else None,
                )
            )
        except Exception:  # noqa: BLE001 - a notice is never worth a failed task
            return False

    def _notify_needs_you(self) -> None:
        """One "needs you" notice a turn, however many questions it asks."""
        if not self._needs_you_told and self._notify(task_notify.EVENT_NEEDS_YOU):
            self._needs_you_told = True

    def _notice_answered(self) -> None:
        notifier = self._hooks.notifier
        if notifier is not None and self:
            try:
                notifier.answered(self)
            except Exception:  # noqa: BLE001 - a stale notice is never worth a failure
                pass

    def _close_notice(self) -> None:
        notifier = self._hooks.notifier
        if notifier is not None:
            try:
                notifier.close(self)
            except Exception:  # noqa: BLE001 - a toast already gone is closed
                pass

    def _on_notice_activate(self, event: Any) -> None:
        event.Skip()
        if event.GetActive():
            self._close_notice()  # back in the window: the toast has done its job

    def _forget_notice(self, event: Any) -> None:
        from quill.ui.surface_lifetime import destroy_event_matches

        if not destroy_event_matches(event, self, getattr(self, "_runtime_destroy_id", None)):
            return
        import wx

        app = wx.GetApp()
        if app is not None:
            app.Unbind(wx.EVT_ACTIVATE_APP, handler=self._on_return)
        notifier = self._hooks.notifier
        if notifier is not None:
            try:
                notifier.forget(self)
            except Exception:  # noqa: BLE001 - closing must always finish
                pass


def _app_in_front() -> bool:
    """The family's one in-front test (:func:`quill.ui.transcription_notify.app_in_front`)."""
    from quill.ui.transcription_notify import app_in_front

    return app_in_front()
