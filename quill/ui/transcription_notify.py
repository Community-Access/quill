"""The toast, the tone and the words when a transcription or model download ends.

:mod:`quill.core.transcription_notify` decides; this spends the decision in the
app that ran the job (complete.md section 7, R-NOTIFY):

* **Words and tone** go through the host's own hooks -- ``_dictation_say``,
  which every host routes through its announcement service (so it is brailled
  as well as spoken, GATE-BRAILLE), and ``_dictation_cue``. Success follows the
  app's ``action_feedback`` setting through the shared
  :func:`~quill.core.action_feedback.resolve`, with
  :data:`~quill.core.sound_events.SoundEvent.TASK_COMPLETE` as its tone; a
  pack with no such clip falls through to words. Failures are not this
  module's to soften: their callers always speak them.
* **The toast** appears only when the app is not in front, only from the
  runner, and only when the app's switches and quiet hours allow it. Choosing
  it brings the app forward and opens the notice's target, exactly as Enter on
  the notice in Notifications would.

**The runner.** The app that ran the job is this process: whichever host the
transcription queue was last handed (:func:`remember_runner`, called by
``durable_host``). A speech model download, which happens inside a window that
knows nothing about its app, asks the same question through :func:`runner`.
"""

from __future__ import annotations

from typing import Any

from quill.core.transcription_notify import (
    NOTIFY_SETTING,
    TOASTS_SETTING,
    Notice,
    quiet_kind,
    should_toast,
)

__all__ = [
    "announce_success",
    "app_in_front",
    "model_download_ended",
    "open_target",
    "raise_toast",
    "remember_runner",
    "runner",
    "setting",
]

_RUNNER: Any = None


def remember_runner(host: Any) -> None:
    """Note *host* as this process's runner of background transcription."""
    global _RUNNER
    _RUNNER = host


def runner() -> Any:
    """The host that runs background work in this app, or ``None``."""
    return _RUNNER


def setting(host: Any, name: str, default: Any = True) -> Any:
    """The app's value for *name*, wherever that app keeps its settings.

    QUILL Cast keeps them on its podcast history, QUILL Transcribe on
    ``_settings``, QUILL on ``settings`` and QUILL Lite on its app's settings.
    The first that has the field answers; an app without it gets *default*.
    """
    app = getattr(host, "app", None)
    for source in (
        getattr(host, "_podcast_history", None),
        getattr(host, "_settings", None),
        getattr(host, "settings", None),
        getattr(app, "settings", None),
    ):
        if source is not None and hasattr(source, name):
            return getattr(source, name)
    return default


def app_in_front() -> bool:
    """Whether one of this app's windows has the keyboard. No app reads as in front."""
    try:
        import wx

        app = wx.GetApp()
        if app is None:
            return True
        is_active = getattr(app, "IsActive", None)
        if callable(is_active):
            return bool(is_active())
        return wx.GetActiveWindow() is not None
    except Exception:  # noqa: BLE001 - when unsure, do not pop anything up
        return True


def _has_cue(host: Any, event: str) -> bool:
    ask = getattr(host, "_dictation_has_cue", None)
    if callable(ask):
        try:
            return bool(ask(event))
        except Exception:  # noqa: BLE001 - no answer is "no clip"
            return False
    try:
        from quill.ui.sound_manager import has_sound_for

        return bool(has_sound_for(event))
    except Exception:  # noqa: BLE001 - no sound stack is an answer, not an error
        return False


def announce_success(host: Any, sentence: str) -> None:
    """A finished result: the sentence always, the tone as ``action_feedback`` asks.

    The sentence is a background result the person did not watch happen, and it
    carries counts and a place -- how long, how many speakers, where the
    transcript went -- which no tone can (CLAUDE.md, feedback channels; GATE-13).
    So it is always spoken, and brailled through ``_dictation_say``.
    ``action_feedback`` decides only whether the success tone plays as well:
    ``sound`` and ``both`` add it when the pack has one; ``speech`` and
    ``silent`` do not. ``silent`` silences the tone, never the result. Quiet
    hours hold back the toast, not this.
    """
    from quill.core.action_feedback import resolve
    from quill.core.sound_events import SoundEvent

    event = SoundEvent.TASK_COMPLETE.value
    mode = setting(host, "action_feedback", "both")
    play, _speak = resolve(mode, has_sound=_has_cue(host, event))
    if play:
        cue = getattr(host, "_dictation_cue", None)
        if callable(cue):
            cue(event)
    host._dictation_say(sentence)


def _held_back(kind: str) -> bool:
    try:
        from quill.ui.quiet_hours_ui import held_back

        return bool(held_back(kind))
    except Exception:  # noqa: BLE001 - an unreadable quiet window holds nothing
        return False


def _parent(host: Any) -> Any:
    parent = getattr(host, "_dictation_parent", None)
    if callable(parent):
        try:
            return parent()
        except Exception:  # noqa: BLE001 - a parentless toast is the fallback
            return None
    return getattr(host, "frame", None)


def _bring_forward(host: Any) -> None:
    window = _parent(host)
    if window is None:
        current = getattr(host, "_current", None)
        window = current() if callable(current) else None
        window = getattr(window, "frame", window)
    for name, args in (("Iconize", (False,)), ("Show", ()), ("Raise", ())):
        method = getattr(window, name, None)
        if callable(method):
            try:
                method(*args)
            except Exception:  # noqa: BLE001 - a window that will not rise still opens
                pass


def open_target(host: Any, target: str) -> None:
    """Bring the app forward and open *target*, as Enter in Notifications does."""
    _bring_forward(host)
    opener = getattr(host, "open_notification_target", None)
    if callable(opener):
        opener(target)


def raise_toast(host: Any, notice: Notice, *, ran_here: bool = True) -> bool:
    """Show *notice* as a desktop toast when every rule allows it. Returns whether shown."""
    if not should_toast(
        notice,
        in_front=app_in_front(),
        ran_here=ran_here,
        notify_on=bool(setting(host, NOTIFY_SETTING, True)),
        toasts_on=bool(setting(host, TOASTS_SETTING, True)),
        held_back=_held_back(quiet_kind(notice)),
    ):
        return False
    from quill.ui.toast import show_toast

    target = notice.target

    def chosen() -> None:
        _after(open_target, host, target)

    return bool(
        show_toast(
            notice.title,
            notice.body,
            parent=_parent(host),
            on_click=chosen if target else None,
        )
    )


def model_download_ended(model_id: str, model_name: str, failure: str = "") -> bool:
    """A speech model download finished (*failure* empty) or failed (its sentence).

    Speech Models has already said the outcome aloud -- the person pressed
    Download, so it is an answer, and a failure is always said. What this adds
    is what outlives the window: the outcome kept in Activity, a notice in the
    app's own Notifications that opens Activity, and a toast when the app is not
    in front ("Download finished: Parakeet Ultra is ready to use"). A download
    the person stopped is none of these. Returns whether a toast was shown.
    """
    from quill.core import notification_targets, transcription_notify
    from quill.ui.outcome_report import keep_outcome
    from quill.ui.transcription_queue_notices import write_notice

    target = notification_targets.for_model_download(model_id)
    if failure:
        notice = transcription_notify.download_failed(model_name, failure, target=target)
        keep_outcome("Download", notice.body, object_name=model_name, failed=True, reason=failure)
    else:
        notice = transcription_notify.download_finished(model_name, target=target)
        keep_outcome("Download", notice.body, object_name=model_name)
    host = runner()
    if host is None:
        return False
    try:
        path = host._dictation_notification_path()
        app = str(host._dictation_app_name())
    except Exception:  # noqa: BLE001 - a host that cannot name its list keeps no notice
        path = None
    if path is not None:
        write_notice(
            path,
            app=app,
            title=notice.title,
            body=notice.body,
            target=target,
            category="error" if failure else "success",
        )
    return raise_toast(host, notice)


def _after(function: Any, *args: Any) -> None:
    try:
        import wx

        wx.CallAfter(function, *args)
    except Exception:  # noqa: BLE001 - no loop: run it now
        function(*args)
