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

**The runner.** The app that ran the job is this process: the host that claimed the
queue job, or the explicit owner of a download. Only the runner toasts.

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
    "finish_dialog_download",
    "model_download_ended",
    "open_job_progress",
    "open_target",
    "raise_toast",
    "remember_runner",
    "report_quarter",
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
        # Studio shares QUILL's speech settings and has no dictation mixin.
        if getattr(host, "_app_sounds_id", "") == "studio":
            return getattr(getattr(host, "settings", None), name, default)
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


def report_quarter(host: Any, name: str, percent: int) -> None:
    """Keep the visual percent current everywhere. Only the foreground app cues."""
    from quill.core.action_feedback import resolve
    from quill.core.sound_events import SoundEvent

    quarter = percent // 25
    if not app_in_front() or quarter not in {1, 2, 3}:
        return
    event = (SoundEvent.PROGRESS_25, SoundEvent.PROGRESS_50, SoundEvent.PROGRESS_75)[quarter - 1]
    play, speak = resolve(
        setting(host, "action_feedback", "speech"), has_sound=_has_cue(host, event.value)
    )
    if play:
        _cue(host, event.value)
    if speak:
        host._dictation_say_quietly(f"{name}: {percent} percent")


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
        if callable(say):
            say(message)
        else:
            _speak(self._host, message)


def _speak(host: Any, words: str) -> None:
    """Use a host's own announcement pipeline, including non-dictation apps."""
    from quill.ui.work_progress_sources import say

    say(host, words)


def tell(host: Any, notice: Notice, sentence: str, *, cue: str = "", foreground: Any = None) -> str:
    """Deliver one result once, in words: ``"spoken"``, ``"toast"`` or ``"held"``.

    In front: *cue*, then *sentence* spoken and brailled. Not in front: the
    toast; when it was not really shown, *cue* and *sentence* in the background,
    unless quiet hours hold a success back (``"held"`` -- the notice is still
    in Notifications). A failure always gets through.
    """
    if app_in_front():
        _cue(host, cue)
        quiet = getattr(host, "_dictation_say_quietly", None)
        if callable(quiet) and not notice.failed:
            quiet(sentence)
        elif callable(foreground):
            foreground(sentence)
        else:
            _speak(host, sentence)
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

    return "spoken" if speak_background(voice, sentence, kind=kind) else "held"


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
    if kind in {
        notification_targets.KIND_TRANSCRIPTION_JOB,
        notification_targets.KIND_MODEL_DOWNLOAD,
    }:
        return "Progress opens"
    return "The transcript opens"


def _open_now(host: Any, target: str) -> None:
    opener = getattr(host, "open_notification_target", None)
    if callable(opener):
        opener(target)
        return
    # Studio can run a model download without hosting the transcription editor.
    from quill.core import notification_targets as targets
    from quill.ui.notification_open import NOTHING_TO_OPEN

    kind, value = targets.parse(target)
    if kind == targets.KIND_MODEL_DOWNLOAD and not open_job_progress(host, value, "download"):
        _speak(host, NOTHING_TO_OPEN)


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
    """Open the precise Progress row or leave a stale notice unselected.

    Early download notices carried a model name. Only use it when the history
    has exactly one match. A later retry must never hijack the original notice.
    """
    from quill.core.work_progress import KIND_MODEL_DOWNLOAD, KIND_TRANSCRIPTION
    from quill.ui.work_progress_commands import items_for, open_progress_window
    from quill.ui.work_progress_sources import source_for

    if not job_id or kind not in {"download", "transcription"}:
        return False
    expected = KIND_MODEL_DOWNLOAD if kind == "download" else KIND_TRANSCRIPTION
    candidates = [item for item in items_for(host, fresh=True) if item.kind == expected]
    if not any(item.id == job_id for item in candidates):
        if kind != "download":
            return False
        store = source_for(host).store
        try:
            matches = [i.id for i in candidates if store.extra(i.id).get("model_id") == job_id]
        except OSError:
            return False
        if len(matches) != 1:
            return False
        job_id = matches[0]
    open_progress_window(host, select=job_id)
    return True


def open_target(host: Any, target: str) -> None:
    """Bring the app forward and open *target*, as Enter in Notifications does.

    A modal dialog in front would hide the result behind it. Opening waits for
    that dialog, including Speech Models. The app comes
    forward, says once what opens when the dialog closes, and opens it then.
    """
    blocker = _blocker(host)
    if blocker is None:
        _bring_forward(host)
        _open_now(host, target)
        return
    _bring_forward(host)
    _rise(blocker)
    get_title = getattr(blocker, "GetTitle", None)
    name = str(get_title() if callable(get_title) else "").strip()
    closing = name or "the window in front"
    _speak(host, f"{_what_opens(target)} when you close {closing}.")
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


def _keep_download_notice(host: Any, notice: Notice) -> None:
    """Save one entry off the UI thread under the actual downloading app."""
    from quill.core.notifications import notifications_path
    from quill.ui.transcription_queue_notices import write_notice
    from quill.ui.work_progress_sources import app_name, data_dir

    try:
        locate = getattr(host, "_dictation_notification_path", None)
        path = locate() if callable(locate) else notifications_path(data_dir(host))
        app = app_name(host)
    except (OSError, TypeError, AttributeError, RuntimeError):
        return  # A closing host must not prevent the completion from being heard.
    if path is not None and app:
        write_notice(
            path,
            app=app,
            title=notice.title,
            body=notice.body,
            target=notice.target,
            category="error" if notice.failed else "success",
        )


def model_download_ended(
    model_id: str,
    model_name: str,
    failure: str = "",
    *,
    host: Any = None,
    item_id: str = "",
    said: str = "",
    say: Any = None,
    quiet: bool = False,
) -> str:
    """Record a completed transfer and tell it exactly once on the UI thread.

    The durable work id distinguishes retries of the same model. An older
    caller may know only the model id. The opener checks that it is unique.
    User-initiated stops have a separate acknowledgement and no toast.
    """
    from quill.core import notification_targets, transcription_notify
    from quill.ui.activity_downloads import download_key
    from quill.ui.outcome_report import keep_outcome
    from quill.ui.transcription_queue_host import durable_host

    target = notification_targets.for_model_download(item_id or model_id)
    reason = failure.strip()
    if reason:
        if "progress" not in reason.lower():
            reason = reason.rstrip(".") + ". Open Progress and choose Retry."
        notice = transcription_notify.download_failed(model_name, reason, target=target)
    else:
        notice = transcription_notify.download_finished(model_name, target=target)
    keep_outcome(
        "Download",
        f"{model_name} could not be downloaded." if reason else notice.sentence,
        object_name=model_name,
        failed=bool(reason),
        reason=reason,
        operation_id=download_key(item_id) if item_id else "",
    )
    words = (said or notice.sentence).strip()
    if reason and "progress" not in words.lower():
        words = words.rstrip(".") + ". Open Progress and choose Retry."
    owner = durable_host(host) if host is not None else runner()
    if owner is None:
        if callable(say) and not quiet:
            say(words)
            return "spoken"
        return "held"
    _keep_download_notice(owner, notice)
    return "held" if quiet else tell(owner, notice, words, foreground=say)


def finish_dialog_download(
    model: Any,
    error: Any,
    item_id: str,
    said: str,
    say: Any,
    *,
    quiet: bool = False,
) -> str:
    """Speech Models uses the foreground host's voice and the exact transfer id."""
    owner = getattr(say, "__self__", None)
    return model_download_ended(
        model.id,
        model.name,
        said if error is not None else "",
        item_id=item_id,
        said=said,
        say=say,
        quiet=quiet,
        host=owner if hasattr(owner, "_announce") else None,
    )


def _after(function: Any, *args: Any) -> None:
    try:
        import wx

        wx.CallAfter(function, *args)
    except Exception:  # noqa: BLE001 - no loop: run it now
        function(*args)
