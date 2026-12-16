"""The toast, the tone and the words when a transcription or model download ends.

:mod:`quill.core.transcription_notify` decides; this spends the decision in the
app that ran the job (complete.md section 7, R-NOTIFY).

**Told once, in words** (:func:`tell`). In front, the sentence is spoken and
brailled through the host's ``_dictation_say`` and there is no toast. Not in
front, the toast goes first -- NVDA, JAWS and Narrator read a toast aloud, and
NVDA brailles it, so the toast *is* the telling -- and the sentence is spoken
only when no toast was really shown: toasts switched off, quiet hours holding
a success back from the toast, Focus Assist refusing it
(:func:`quill.platform.windows.notification_state.accepts_notifications`), or
a toast that failed to appear. That background sentence goes through
:func:`quill.ui.quiet_hours_ui.speak_background`, so quiet hours hold a success
back there too, and through ``_dictation_say_background``, which does not cut
off what the person is listening to. A failure follows the same once-only rule
and is never held back.

**The tone** is the only thing ``action_feedback`` decides for a success
(through the shared :func:`~quill.core.action_feedback.resolve`, with
:data:`~quill.core.sound_events.SoundEvent.TASK_COMPLETE`): ``sound`` and
``both`` add it when the pack has one. The words never depend on the setting,
because they carry counts and a place no tone can (CLAUDE.md, feedback
channels). A failure's error tone is its caller's, and always plays.

**Settings** come from the host's ``_notification_settings()`` hook -- QUILL's
own settings in QUILL even while it hosts podcasts, QUILL Lite's app settings,
QUILL Transcribe's ``_settings``. An app without the hook gets the defaults.

**The runner.** The app that ran the job is this process: whichever host the
transcription queue was last handed (:func:`remember_runner`, called by
``durable_host``). Only the runner toasts.

**Choosing a toast** brings the app forward and opens the notice's target,
exactly as Enter on the notice in Notifications would -- unless a modal dialog
is up, which would put the result behind it where nobody can reach it. Then the
app comes forward, says once what opens when that dialog closes, and opens it
then (:func:`open_target`).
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
    "app_in_front",
    "model_download_ended",
    "open_job_progress",
    "open_target",
    "raise_toast",
    "remember_runner",
    "runner",
    "setting",
    "success_cue",
    "tell",
]

_RUNNER: Any = None
#: How often, in milliseconds, a queued open looks again for the modal to close.
_WAIT_MS = 500
#: How long a queued open keeps waiting: two hours, then it lets go quietly.
_WAIT_TRIES = 2 * 60 * 60 * 1000 // _WAIT_MS


def remember_runner(host: Any) -> None:
    """Note *host* as this process's runner of background transcription."""
    global _RUNNER
    _RUNNER = host


def runner() -> Any:
    """The host that runs background work in this app, or ``None``."""
    return _RUNNER


def setting(host: Any, name: str, default: Any = True) -> Any:
    """The app's value for *name*, from the host's ``_notification_settings()``.

    Asked of the host explicitly rather than sniffed from whatever settings-like
    attributes it happens to carry: QUILL hosts podcasts too, and Cast's
    switches must never answer for QUILL's.
    """
    hook = getattr(host, "_notification_settings", None)
    if not callable(hook):
        return default
    try:
        source = hook()
    except Exception:  # noqa: BLE001 - unreadable settings are the defaults
        return default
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


def _accepts_notifications() -> bool:
    from quill.platform.windows.notification_state import accepts_notifications

    return accepts_notifications()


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


def success_cue(host: Any) -> str:
    """The success tone ``action_feedback`` asks for, or ``""`` for none.

    ``sound`` and ``both`` play it when the pack has one; ``speech`` and
    ``silent`` do not. An app with no such setting (QUILL Transcribe) answers
    ``both``. The words are not this setting's to decide.
    """
    from quill.core.action_feedback import resolve
    from quill.core.sound_events import SoundEvent

    event = SoundEvent.TASK_COMPLETE.value
    play, _speak = resolve(
        setting(host, "action_feedback", "both"), has_sound=_has_cue(host, event)
    )
    return event if play else ""


def _held_back(kind: str) -> bool:
    try:
        from quill.ui.quiet_hours_ui import held_back

        return bool(held_back(kind))
    except Exception:  # noqa: BLE001 - an unreadable quiet window holds nothing
        return False


def _cue(host: Any, event: str) -> None:
    play = getattr(host, "_dictation_cue", None)
    if event and callable(play):
        play(event)


class _BackgroundVoice:
    """*host* as :func:`~quill.ui.quiet_hours_ui.speak_background` expects it:
    an ``_announce`` that speaks and brailles without cutting anything off."""

    def __init__(self, host: Any) -> None:
        self._host = host

    def _announce(self, message: str) -> None:
        say = getattr(self._host, "_dictation_say_background", None)
        if not callable(say):
            say = self._host._dictation_say
        say(message)


def tell(host: Any, notice: Notice, sentence: str, *, cue: str = "") -> str:
    """Deliver one result once, in words: ``"spoken"``, ``"toast"`` or ``"held"``.

    In front: *cue*, then *sentence* spoken and brailled. Not in front: the
    toast; when it was not really shown, *cue* and *sentence* in the background,
    unless quiet hours hold a success back (``"held"`` -- the notice is still
    in Notifications). A failure always gets through.
    """
    if app_in_front():
        _cue(host, cue)
        host._dictation_say(sentence)
        return "spoken"
    if raise_toast(host, notice):
        _cue(host, cue)
        return "toast"
    kind = quiet_kind(notice)
    if not notice.failed and _held_back(kind):
        return "held"
    _cue(host, cue)
    voice = _BackgroundVoice(host)
    if notice.failed:
        # Never through a quiet-hours check: no answer to it may hide a failure.
        voice._announce(sentence)
        return "spoken"
    from quill.ui.quiet_hours_ui import speak_background

    speak_background(voice, sentence, kind=kind)
    return "spoken"


def _parent(host: Any) -> Any:
    parent = getattr(host, "_dictation_parent", None)
    if callable(parent):
        try:
            return parent()
        except Exception:  # noqa: BLE001 - a parentless toast is the fallback
            return None
    return getattr(host, "frame", None)


def _rise(window: Any) -> None:
    for name, args in (("Iconize", (False,)), ("Show", ()), ("Raise", ())):
        method = getattr(window, name, None)
        if callable(method):
            try:
                method(*args)
            except Exception:  # noqa: BLE001 - a window that will not rise still opens
                pass


def _bring_forward(host: Any) -> None:
    window = _parent(host)
    if window is None:
        current = getattr(host, "_current", None)
        window = current() if callable(current) else None
        window = getattr(window, "frame", window)
    _rise(window)


def _blocker(host: Any) -> Any:
    """The modal dialog in front of this app, or ``None`` when nothing blocks it."""
    try:
        import wx

        for window in wx.GetTopLevelWindows():
            is_modal = getattr(window, "IsModal", None)
            if callable(is_modal) and window.IsShown() and is_modal():
                return window
    except Exception:  # noqa: BLE001 - no wx: nothing can be modal
        return None
    frame = _parent(host)
    enabled = getattr(frame, "IsEnabled", None)
    if callable(enabled) and not enabled():
        return frame  # disabled under a modal this process did not list
    return None


def _what_opens(target: str) -> str:
    from quill.core import notification_targets

    kind, _value = notification_targets.parse(target)
    if kind == notification_targets.KIND_TRANSCRIPTION_JOB:
        return "Transcriptions on This Computer opens"
    if kind == notification_targets.KIND_MODEL_DOWNLOAD:
        return "Activity opens"
    return "The transcript opens"


def _is_download(target: str) -> bool:
    from quill.core import notification_targets

    kind, _value = notification_targets.parse(target)
    return kind == notification_targets.KIND_MODEL_DOWNLOAD


def _open_now(host: Any, target: str) -> None:
    opener = getattr(host, "open_notification_target", None)
    if callable(opener):
        opener(target)


def _open_when_unblocked(host: Any, target: str, tries: int = _WAIT_TRIES) -> None:
    if _blocker(host) is None:
        _open_now(host, target)
        return
    if tries <= 0:
        return
    try:
        import wx

        wx.CallLater(_WAIT_MS, _open_when_unblocked, host, target, tries - 1)
    except Exception:  # noqa: BLE001 - no loop to wait on: it stays in Notifications
        return


def open_job_progress(host: Any, job_id: str, kind: str) -> bool:
    """Where a failed transcription's or a download's notice lands. ``False``: nowhere.

    *kind* is ``"transcription"`` (*job_id* is the queue job's id) or
    ``"download"``. The one place this is decided, so that when the Progress
    window lands the switch is one line:
    ``quill.ui.work_progress_commands.open_progress_window(host, select=job_id)``
    (for a download it wants the work-store id; today's target carries the
    model id). Until then: Transcriptions on This Computer with the job's row
    selected and focused, or Activity, which keeps a download's outcome.
    """
    if kind == "transcription":
        opener = getattr(host, "open_transcription_job", None)
        if callable(opener):
            opener(job_id)
            return True
        return False
    activity = getattr(host, "open_activity", None) or getattr(host, "cmd_activity", None)
    if callable(activity):
        activity()
        return True
    return False


def open_target(host: Any, target: str) -> None:
    """Bring the app forward and open *target*, as Enter in Notifications does.

    A modal dialog in front would hide the result behind it. A model download
    whose Speech Models window is that dialog is answered by raising it -- the
    outcome is already on its screen. Anything else waits: the app comes
    forward, says once what opens when the dialog closes, and opens it then.
    """
    blocker = _blocker(host)
    if blocker is None:
        _bring_forward(host)
        _open_now(host, target)
        return
    _bring_forward(host)
    if _is_download(target) and type(blocker).__name__ == "SpeechModelsDialog":
        _rise(blocker)
        return
    _rise(blocker)
    get_title = getattr(blocker, "GetTitle", None)
    name = str(get_title() if callable(get_title) else "").strip()
    closing = name or "the window in front"
    host._dictation_say(f"{_what_opens(target)} when you close {closing}.")
    _open_when_unblocked(host, target)


def raise_toast(host: Any, notice: Notice, *, ran_here: bool = True) -> bool:
    """Show *notice* as a desktop toast when every rule allows it. Returns whether shown.

    "Shown" means Windows will put it in front of the person: a toast raised
    while Focus Assist is on is swallowed, so it is not raised at all and the
    caller speaks instead.
    """
    if not should_toast(
        notice,
        in_front=app_in_front(),
        ran_here=ran_here,
        notify_on=bool(setting(host, NOTIFY_SETTING, True)),
        toasts_on=bool(setting(host, TOASTS_SETTING, True)),
        held_back=_held_back(quiet_kind(notice)),
    ):
        return False
    if not _accepts_notifications():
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


def model_download_ended(
    model_id: str,
    model_name: str,
    failure: str = "",
    *,
    said: str = "",
    say: Any = None,
) -> str:
    """A speech model download finished (*failure* empty) or failed (its sentence).

    Keeps the outcome in Activity and a notice in the runner's Notifications
    that opens Activity, then tells it once: *said* through *say* (Speech
    Models' own voice) when the app is in front or there is no runner, a toast
    ("Download finished", "Parakeet Ultra is ready to use") when it is not, and
    *said* in the background when no toast was shown -- quiet hours holding a
    success back there as well. A download the person stopped is none of these.
    Returns ``"spoken"``, ``"toast"`` or ``"held"``.
    """
    from quill.core import notification_targets, transcription_notify
    from quill.ui.outcome_report import keep_outcome
    from quill.ui.transcription_queue_notices import write_notice

    target = notification_targets.for_model_download(model_id)
    if failure:
        notice = transcription_notify.download_failed(model_name, failure, target=target)
        keep_outcome(
            "Download", notice.sentence, object_name=model_name, failed=True, reason=failure
        )
    else:
        notice = transcription_notify.download_finished(model_name, target=target)
        keep_outcome("Download", notice.sentence, object_name=model_name)
    words = said or notice.sentence
    host = runner()
    if host is not None:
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
                body=notice.sentence,
                target=target,
                category="error" if failure else "success",
            )
    if host is None or app_in_front():
        if callable(say):
            say(words)
        return "spoken"
    if raise_toast(host, notice):
        return "toast"
    if not notice.failed and _held_back(quiet_kind(notice)):
        return "held"
    if callable(say):
        say(words)
    return "spoken"


def _after(function: Any, *args: Any) -> None:
    try:
        import wx

        wx.CallAfter(function, *args)
    except Exception:  # noqa: BLE001 - no loop: run it now
        function(*args)
