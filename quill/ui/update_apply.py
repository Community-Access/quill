"""Shared one-click "apply the downloaded update and restart" action.

Every Quill app's post-download dialog (Radio/Cast via ``app_shell``, QUILL via
``main_frame_updates``, Quill Social via its own frame) offers "Install and
restart now". They all do the same thing: hand the already-downloaded asset to
:func:`quill.core.self_update.begin_self_update` and, on success, close the
window so the detached helper can swap the files and relaunch. This is that one
shared bridge, kept thin and wx-free at the boundary -- callers pass their own
``announce``/``show_error`` hooks -- so the behavior lives (and is tested) in
exactly one place instead of being copy-pasted into each app's frame.

It is also the one place that refuses to restart under unfinished work (#2560):
while an AI task or a command runs, or an instruction is typed and not sent
(:mod:`quill.core.work_in_progress`), "now" becomes "when you close the app",
and one sentence says why: in a box on screen, which the screen reader reads,
so it is said once. Windows register with :func:`hold_while_open`; the two
older routes that close the editor for an installer ask
:func:`refused_for_unfinished_work` first.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

__all__ = [
    "apply_update_and_restart",
    "hold_chat_while_open",
    "hold_while_open",
    "later_sentence",
    "refused_for_unfinished_work",
]


def later_sentence(reason: str, version: str) -> str:
    """Why the update is not installed now, and when it will be."""
    return f"{reason}, so update {version} will be installed when you close the app, not now."


def hold_while_open(window: Any, reason: Callable[[], str]) -> Callable[[], None]:
    """Register *reason* as unfinished work for as long as *window* lives.

    A destroyed window holds nothing back, and neither does one whose reason
    raises. Child controls being destroyed (the event travels up) do not end
    the hold. Returns the release, for a window that knows it is done sooner.
    """
    import wx

    from quill.core.work_in_progress import hold

    def asked() -> str:
        return reason() if window and not window.IsBeingDeleted() else ""

    release = hold(asked)

    def gone(event: Any) -> None:
        if event.GetEventObject() is window:
            release()
        event.Skip()

    window.Bind(wx.EVT_WINDOW_DESTROY, gone)
    return release


def hold_chat_while_open(
    window: Any,
    *,
    busy: Callable[[], object],
    draft: object,
) -> Callable[[], None]:
    """:func:`hold_while_open` for a conversation window, in the family's words.

    *busy* answers True while a reply is on its way (or its own clause, such as
    "has a change waiting for your answer"); *draft* answers the typed, unsent
    message, or is the control holding it. A window on its way out holds nothing.
    """

    def reason() -> str:
        if window.IsBeingDeleted() or not window.IsShown():
            return ""
        title = window.GetTitle()
        waiting = busy()
        if waiting:
            clause = waiting if isinstance(waiting, str) else "is still waiting for a reply"
            return f"{title} {clause}"
        typed = draft() if callable(draft) else draft
        typed = typed.GetValue() if hasattr(typed, "GetValue") else typed
        if str(typed or "").strip():
            return f"A message typed in {title} has not been sent"
        return ""

    return hold_while_open(window, reason)


def refused_for_unfinished_work(
    show_message_box: Callable[..., Any],
    *,
    doing: str = "closing the app to install the update",
    busy: Callable[[], str] | None = None,
) -> bool:
    """Say on screen why *doing* waits for unfinished work; True when refused.

    For a route that cannot arrange the update for later by itself: the
    sentence names what is unfinished and what to do once it is done.
    *show_message_box* is the host's ``(message, title, style)`` box.
    """
    import wx

    from quill.core.work_in_progress import why_not_now

    reason = (busy or why_not_now)()
    if not reason:
        return False
    show_message_box(
        f"{reason}, so {doing} now would lose it. Finish or stop that first, then try again.",
        "Update",
        wx.ICON_INFORMATION | wx.OK,
    )
    return True


def apply_update_and_restart(
    *,
    target: Path,
    portable: bool,
    version: str,
    app_data_dir: Path,
    announce: Callable[[str], None],
    show_error: Callable[[str], None],
    when: str = "now",
    busy: Callable[[], str] | None = None,
    prerelease: bool | None = None,
    show_notice: Callable[[str], object] | None = None,
) -> bool:
    """Stage + launch the update helper for the downloaded ``target``.

    ``app_data_dir`` is the calling app's own data directory (where the update
    staging folder and apply log live) -- passed in so each app (which may have
    its own data root) stages under the right place. Returns ``True`` when the
    caller should now close its window (the helper is running and will relaunch
    the app), or ``False`` on failure -- in which case ``show_error`` has already
    been called and the app should stay open so the user can update manually via
    Open folder.

    *busy* answers what is unfinished (default: every window's registered
    reason). When something is and *when* is ``"now"``, the restart is refused:
    the update is arranged for when the app closes instead (Later), the reason
    is said in one sentence, and ``False`` keeps the window open. The sentence
    goes to *show_notice* (a box on screen, read by the screen reader) when the
    caller has one, and is announced otherwise -- never both.

    *prerelease* says whether the download is a Beta or Dev build, whose
    unsigned files run on their digest (None: read it from *version*). A
    download whose signature is not the family's is refused in one sentence,
    already deleted (:class:`~quill.core.updater.update_trust.UpdateNotVerifiedError`).
    """
    from quill.core import self_update
    from quill.core.updater.update_trust import UpdateNotVerifiedError
    from quill.core.work_in_progress import why_not_now

    reason = (busy or why_not_now)() if when == "now" else ""
    if reason:
        when = "on_close"
    try:
        self_update.begin_self_update(
            download_path=target,
            portable=portable,
            app_data_dir=app_data_dir,
            when=when,
            version=version,
            prerelease=prerelease,
        )
    except UpdateNotVerifiedError as exc:
        # Its signature was not the family's: the download is already deleted,
        # so there is no folder to open. The box is the one thing said, and its
        # one sentence is plain (the code is in the log, beside the reason).
        show_error(str(exc.args[0]) if exc.args else str(exc))
        return False
    except self_update.SelfUpdateError as exc:
        show_error(
            f"Could not install the update automatically: {exc}\n\n"
            "You can still choose Open folder to update manually."
        )
        return False
    # Said once the helper is staged, so a refusal is never preceded by "Installing".
    if reason:
        (show_notice or announce)(later_sentence(reason, version))
    elif when == "on_close":
        announce(f"Update {version} will be installed when you close the app.")
    else:
        announce(f"Installing update {version} and restarting")
    return not reason
