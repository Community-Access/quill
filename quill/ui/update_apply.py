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
and one sentence says why.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path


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
    is said in one sentence, and ``False`` keeps the window open.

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
        announce(
            f"{reason}, so update {version} will be installed when you close the app, not now."
        )
    elif when == "on_close":
        announce(f"Update {version} will be installed when you close the app.")
    else:
        announce(f"Installing update {version} and restarting")
    return not reason
