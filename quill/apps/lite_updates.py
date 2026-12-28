"""QUILL Lite checks for its own updates, like every other app in the family.

It shipped without this. Eight QuillVille apps answer Ctrl+Alt+U with "here is
what is new, do you want it", and the ninth -- the one most likely to be
somebody's only Quill product, installed because they wanted Notepad and got a
screen-reader-first editor instead -- had no way to learn that a new version
existed at all. A user who never opens GitHub would have stayed on 1.0.0
forever, and would have had no way to know that was happening.

Nothing here is a second implementation. The offer dialog is
:mod:`quill.ui.update_notice`, shared with QUILL and the companion apps; the
download, the spoken milestones and the Install-and-restart dialog are
:mod:`quill.ui.update_download`, likewise. What is QUILL Lite's own is the small
amount that genuinely differs:

* it has no ``TaskManager``, so the background work runs on
  ``update_download.thread_submit`` -- one daemon thread for one download;
* the silent launch check is throttled to once a day through QUILL Lite's own
  settings file, because QUILL Lite must never adopt QUILL's;
* the dialog's parent is the *document window*, not a top-level app frame,
  since QUILL Lite is MDI and the active document is where the user is;
* and the asset is chosen by one question: portable, or not. QUILL Lite, like
  every app in the family, ships exactly two downloads -- the portable zip and
  the installer (``installer/quilllite.iss``) -- so ``match_edition=False``
  lets the portable check below decide and nothing else. Older releases that
  still carry a thin installer or a Companion zip never offer either one
  (:mod:`quill.core.install_edition`).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import wx

from quill.apps.lite_guides import DocumentGuidesMixin
from quill.core.app_version import installed_version
from quill.core.lite import (
    APP_BUILD,
    APP_NAME,
    APP_VERSION,
    RELEASE_ASSET_PREFIX,
    RELEASE_REPO,
)
from quill.core.versioning import ReleaseVersion
from quill.ui.dialog_contract import show_message_box, show_modal_dialog

__all__ = [
    "DocumentUpdatesMixin",
    "check_at_launch",
    "check_for_updates",
    "update_check_due",
]

#: Hours between silent launch checks. A manual Ctrl+Alt+U always runs.
CHECK_INTERVAL_HOURS = 24

#: How far ahead of now a stored stamp may be before it is not believed.
_CLOCK_SKEW_TOLERANCE = timedelta(minutes=10)


def update_check_due(last_check: str, *, interval_hours: int = CHECK_INTERVAL_HOURS) -> bool:
    """True when enough time has passed since the last silent launch check.

    Unparseable or missing means due: a settings file somebody has hand-edited
    into nonsense should not be able to switch update checking off silently.
    """
    last = (last_check or "").strip()
    if not last:
        return True
    try:
        previous = datetime.fromisoformat(last)
    except ValueError:
        return True
    if previous.tzinfo is None:
        previous = previous.replace(tzinfo=UTC)
    elapsed = datetime.now(UTC) - previous
    if elapsed < -_CLOCK_SKEW_TOLERANCE:
        # Stamped in the future (dead CMOS battery, restored VM snapshot, a
        # hand-set date): it would otherwise keep checking off until real time
        # caught up. Treat it as due, like an unparseable stamp (#2327).
        return True
    return elapsed >= timedelta(hours=interval_hours)


def _running_portable_build() -> bool:
    """True when this is the extracted portable bundle, not an install.

    Asked of the *app's* folder rather than of ``sys.executable`` -- on the
    shared runtime that is QuillVilleRuntime.exe in %LOCALAPPDATA%, which has
    no uninstaller beside it, so every installed user would otherwise be
    offered the portable .zip on every update (#1100).
    """
    from quill.core.install_edition import PORTABLE, detect

    return detect() == PORTABLE


def check_for_updates(
    window: Any,
    *,
    silent_no_update: bool = False,
    on_checked: Callable[[], None] | None = None,
) -> None:
    """Check QUILL Lite's own releases and offer what is newer, with its notes.

    *window* is the document window the dialog belongs to. ``silent_no_update``
    is the launch check: "checking", "up to date" and a failed check all stay
    quiet, because a launch is not the place to announce that nothing happened.
    A genuine available update still shows the same dialog, but on the launch
    check only at a quiet moment (:func:`_offer_when_quiet`, FUX-15); asking
    opens an offer that is waiting straight away.

    *on_checked* runs on the UI thread only when the release list actually
    arrived, so a failed or offline check leaves the once-a-day clock alone
    and is retried at the next launch (#4704 Row 6).
    """
    from quill.core.updates import fetch_app_releases, is_newer_version
    from quill.ui.maintenance_moment_ui import take_held

    if not silent_no_update:
        held = take_held("quilllite", "update")
        if held is not None:
            held()
            return
    api_url = f"https://api.github.com/repos/{RELEASE_REPO}/releases"
    prefer_portable = _running_portable_build()
    # Found now, while the window that asked is certainly open: by the time
    # the network answers it may be closed, and a closed window cannot say
    # which shell it belonged to.
    shell = _top(window)
    if not silent_no_update:
        getattr(window, "_announce", lambda _msg: None)("Checking for updates")

    def _legacy() -> object:
        return fetch_app_releases(
            RELEASE_ASSET_PREFIX,
            api_url,
            prefer_portable=prefer_portable,
            # Two assets, one question. See this module's docstring.
            match_edition=False,
        )

    def _fetch(**_kw: object) -> object:
        # The signed v2 list when one is published; the GitHub path until then.
        from quill.core.updater.feed_fetch import releases_for_check

        return releases_for_check("quilllite", _legacy, portable=prefer_portable)

    def _show(releases: Any, window: Any = window) -> None:
        # The answer is shown over a window that is open *now* (#3210): the one
        # that asked, else the document in use, else the shell. The document
        # that asked may have been closed while the network was answering, and
        # a dialog parented to a destroyed window raises inside the event loop,
        # where nobody is told and the answer is simply lost.
        window = _owner(shell, window)
        if window is None:  # QUILL Lite itself has gone; nobody is left to tell
            return
        announce = getattr(window, "_announce", lambda _msg: None)
        from quill.core.updater.check import evaluate, up_to_date_text

        # The installer's version, not the runtime's code constant: a
        # sibling's newer runtime must never make this copy look up to date.
        current = installed_version(APP_VERSION, build=APP_BUILD)
        # The release channel decides what may be offered, and the newest by
        # version wins -- never GitHub's list order.
        result = evaluate("quilllite", current, list(releases))
        for notice in result.notices:
            announce(notice)
        newest = result.target
        if newest is None or not is_newer_version(current, newest.version):
            if not silent_no_update:
                # A manual check deserves a real dialog: an announcement alone
                # is easy to miss, and "I pressed the key and nothing happened"
                # is indistinguishable from a key that is not bound.
                show_message_box(
                    up_to_date_text(current, result.state),
                    "Check for Updates",
                    wx.ICON_INFORMATION | wx.OK,
                    window,
                )
            return
        if silent_no_update and _update_in_background(window, newest, result.state, current):
            return

        def _offer(parent: Any = window) -> None:
            from quill.ui.update_notice import show_update_available

            choice = show_update_available(
                parent,
                app_name=APP_NAME,
                current_version=current,
                release=newest,
                show_modal_dialog=show_modal_dialog,
                announce=announce,
            )
            if choice == "update":
                _download(parent, newest, getattr(parent, "_announce", announce))

        if silent_no_update:
            _offer_when_quiet(window, str(newest.version), _offer)
        else:
            _offer()

    def _report(_name: str, releases: object) -> None:
        if on_checked is not None:
            wx.CallAfter(on_checked)
        wx.CallAfter(_show, releases)

    def _say_failed(message: str) -> None:
        owner = _owner(shell, window)  # as in _show: never a closed window
        if owner is not None:
            show_message_box(message, "Check for Updates", wx.ICON_ERROR | wx.OK, owner)

    def _failed(_name: str, error: BaseException) -> None:
        if silent_no_update:
            return
        from quill.core.net import certificate_problem

        wx.CallAfter(
            _say_failed, f"Could not check for updates: {certificate_problem(error) or error}"
        )

    from quill.ui.update_download import thread_submit

    thread_submit("app-update-check", _fetch, on_success=_report, on_failure=_failed)


def _update_in_background(window: Any, release: Any, state: Any, current: str) -> bool:
    """Beta and Dev: fetch the update quietly first, then offer it (owner decision 11)."""
    from quill.core.lite.paths import local_dir
    from quill.ui.update_download import thread_submit
    from quill.ui.updates.background import offer_downloaded, silent_found

    announce = getattr(window, "_announce", lambda _msg: None)
    version = str(getattr(release, "version", "") or "")
    return silent_found(
        app_key="quilllite",
        release=release,
        state=state,
        target_dir=local_dir() / "updates",
        submit=thread_submit,
        # "Downloaded" is written, not spoken, on the launch check (FUX-15).
        announce=getattr(window, "_set_status_message", lambda _msg: None),
        on_ready=lambda path: _offer_when_quiet(
            window,
            version,
            lambda parent: offer_downloaded(
                parent,
                app_name=APP_NAME,
                current_version=current,
                release=release,
                target=path,
                portable=_running_portable_build(),
                announce=getattr(parent, "_announce", announce),
                show_message_box=lambda message, caption, style: show_message_box(
                    message, caption, style, parent
                ),
                show_modal_dialog=show_modal_dialog,
                close_app=lambda: wx.GetTopLevelParent(parent).Close(),
            ),
        ),
    )


def _top(window: Any) -> Any:
    try:
        return window.GetTopLevelParent()
    except Exception:  # noqa: BLE001 - a stand-in, or already a top-level window
        return window


def _current(shell: Any, window: Any) -> Any:
    """The document in use when a held offer opens: the shell's active one,
    else the one the check began in, else the shell itself."""
    try:
        active = shell.GetActiveChild()
    except Exception:  # noqa: BLE001 - no MDI shell (a stand-in in tests)
        active = None
    if active:
        return active
    try:
        return window if window else shell
    except Exception:  # noqa: BLE001 - wx raises on a destroyed window
        return shell


def _owner(shell: Any, window: Any) -> Any:
    """Who a late answer belongs to, or ``None`` when nobody is left.

    The window that asked while it is still open: it is where the person
    pressed the key. If it has been closed, the document in use now, and with
    no document the shell itself. A destroyed wx window is false, and asking
    it anything raises, so each is tried in turn and a dead one is passed over.
    """
    for find in (lambda: window, lambda: shell.GetActiveChild(), lambda: shell):
        try:
            found = find()
            if found:
                return found
        except Exception:  # noqa: BLE001 - destroyed, or a stand-in with no shell
            continue
    return None


def _offer_when_quiet(window: Any, version: str, offer: Any) -> None:
    """The launch check's offer, at a quiet moment (FUX-15).

    Held while dictating, in the first minute after launch, while QUILL Lite
    is not the window in front, and while typing. The one sentence saying
    what waits goes to the status bar's message cell and Update History,
    never spoken. *offer* is given the document window in use when it opens:
    the one the check began in may have been closed meanwhile.
    """
    from quill.core.updater import history
    from quill.ui.maintenance_moment_ui import offer_when_quiet
    from quill.ui.maintenance_probes import probes_for

    def _note(line: str) -> None:
        setter = getattr(window, "_set_status_message", None)
        if callable(setter):
            setter(line)
        history.record("quilllite", "held_back", to_version=version, detail=line)

    shown = ReleaseVersion.try_parse(version)
    shell = _top(window)
    offer_when_quiet(
        "quilllite",
        kind="update",
        label=f"Update {shown.display() if shown is not None else version}",
        run=lambda: offer(_current(shell, window)),
        route="Help, Check for Updates (Ctrl+Alt+U) offers it now.",
        window=shell,
        note=_note,
        probes=probes_for("quilllite", window),
    )


def _download(window: Any, release: Any, announce: Any) -> None:
    from quill.core.lite.paths import local_dir
    from quill.ui.update_download import download_and_offer_install, thread_submit

    download_and_offer_install(
        window,
        release=release,
        # QUILL Lite's own folder (%LOCALAPPDATA%\QuillLite), never QUILL's:
        # a user who removes QUILL Lite must not leave a download behind in
        # another product's data directory.
        target_dir=local_dir() / "updates",
        portable=_running_portable_build(),
        announce=announce,
        show_message_box=lambda message, caption, style: show_message_box(
            message, caption, style, window
        ),
        show_modal_dialog=show_modal_dialog,
        submit=thread_submit,
        # The MDI shell, not the document the dialog is parented to: closing
        # one document would leave the app running while the installer waited
        # for it to exit.
        close_app=lambda: wx.GetTopLevelParent(window).Close(),
    )


def _confirm_update_started(app: Any) -> None:
    """Release channels, Phase 4: tell the update helper this version started.

    The ``updates`` folder is the one the apply step uses
    (``update_download.apply_and_restart`` passes ``quill.core.paths.app_data_dir``,
    which a portable copy has confined to :func:`quill_shared_dir`), so the helper
    and this find the same marker -- and a portable copy never uses QUILL's.
    """
    from quill.core.lite.paths import quill_shared_dir
    from quill.ui.updates.started import confirm_after_start

    shell = getattr(app, "shell", None)
    window = shell.GetActiveChild() if shell is not None else None
    target = window or shell
    confirm_after_start(
        app_key="quilllite",
        app_name=APP_NAME,
        version=installed_version(APP_VERSION, build=APP_BUILD),
        updates_dir=quill_shared_dir() / "updates",
        announce=getattr(target, "_announce", lambda _msg: None),
    )


class DocumentUpdatesMixin(DocumentGuidesMixin):
    """``cmd_check_updates``, mixed into the QUILL Lite document window.

    It brings the Help menu's guide rows with it (``cmd_user_guide``,
    opens a page in the browser, and ``lite_window.py`` is at its GATE-11 cap.
    """

    def cmd_check_updates(self) -> None:
        """Help > Check for Updates... -- the family key, Ctrl+Alt+U."""

        def _stamp() -> None:
            self.app.settings.last_update_check = datetime.now(UTC).isoformat()
            self.app._queue_settings_save()

        check_for_updates(self, on_checked=_stamp)

    def cmd_release_channel(self) -> None:
        """Help > Release Channel... -- Stable, Beta or Dev (no key; rules 4 and 9)."""
        open_release_channel_for(self)

    def cmd_whats_new(self) -> None:
        """Help > What's New: this version's notes, as HTML in the browser (no key)."""
        from quill.ui.whats_new import open_whats_new

        open_whats_new("quilllite", APP_NAME, self._announce, host=self)

    def cmd_changelog(self) -> None:
        """Help > Changelog: every version's changes, as HTML in the browser (no key)."""
        from quill.ui.whats_new import open_changelog

        open_changelog("quilllite", APP_NAME, self._announce)


def open_release_channel_for(window: Any, *, check: bool = True) -> None:
    """The shared Release Channel window, for QUILL Lite (menu and Preferences).

    *check* runs an update check on the new channel after joining Beta or Dev;
    Preferences passes False, because its window may be gone by the time the
    answer arrives.
    """
    from quill.ui.updates.flow import open_release_channel

    open_release_channel(
        window,
        app_key="quilllite",
        installed_version=installed_version(APP_VERSION, build=APP_BUILD),
        show_modal=show_modal_dialog,
        announce=getattr(window, "_announce", lambda _msg: None),
        check_now=(lambda: check_for_updates(window)) if check else None,
        install_release=lambda release: _download(
            window, release, getattr(window, "_announce", lambda _msg: None)
        ),
    )


def check_at_launch(app: Any) -> None:
    """The quiet once-a-day check QUILL Lite runs when it opens.

    Silent in every direction but one: nothing while it runs, nothing when
    there is nothing, and nothing when the network is down -- a launch is not
    the place to report that. Only a genuine newer version speaks, and even
    then it only offers.

    Deferred onto the event loop so a slow or blocked DNS lookup can never sit
    between the double-click and the first window, and parented to the active
    document because that is where the user is.

    The app records the data formats this build writes before its first
    editable window can open (release channels, Phase 0).
    """
    from quill.ui.maintenance_moment_ui import note_launch

    note_launch("quilllite")  # FUX-15: the first minute starts as the window opens
    if wx.GetApp() is not None:
        wx.CallAfter(_confirm_update_started, app)
    if not getattr(app.settings, "check_updates_on_launch", True):
        return
    if not update_check_due(str(getattr(app.settings, "last_update_check", "") or "")):
        return

    def _stamp() -> None:
        # Only a check that got an answer counts: stamping before it ran
        # meant an offline launch skipped checking for a whole day.
        app.settings.last_update_check = datetime.now(UTC).isoformat()
        app.save_settings()

    def _run() -> None:
        if getattr(app, "shutting_down", False):
            return
        shell = getattr(app, "shell", None)
        window = shell.GetActiveChild() if shell is not None else None
        check_for_updates(window or shell, silent_no_update=True, on_checked=_stamp)

    wx.CallAfter(_run)
