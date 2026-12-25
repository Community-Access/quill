"""Fetching an update and offering to install it -- once, for every app.

:mod:`quill.ui.update_notice` is the dialog that *offers* an update. This is
what happens after the user says yes: the asset downloads off the UI thread
with coarse spoken milestones, and then one dialog offers **Install and restart
now**, **Open folder** or **Close**.

It lives here rather than on ``AppShellFrame`` because QUILL Lite is not an
AppShell app -- it is an MDI editor with no command registry, no tray icon and
no task manager -- and "QUILL Lite cannot update itself" is not an acceptable
consequence of that. The host supplies four small things (a parent window, a
way to speak, a way to run a modal, and a way to run work in the background)
and gets the same update experience as everything else in the family.

The background runner is passed in rather than imported so each host keeps its
own: the companion apps hand over ``QuillTaskManager.submit``, which drains and
cancels on shutdown; QUILL Lite hands over a one-shot thread, because it has no
task manager and a single download does not justify one.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

import wx

from quill.core.net import certificate_problem
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.read_only_text import add_reading_field, reading_field
from quill.ui.spoken_name import set_spoken_name

__all__ = [
    "Submit",
    "apply_and_restart",
    "download_and_offer_install",
    "offer_install",
    "thread_submit",
]


class Submit(Protocol):
    """The background runner, shaped like ``QuillTaskManager.submit``.

    ``func`` is called with the task manager's injected keyword arguments
    (``cancellation_token``, ``operation_id``, ``progress_callback``), so every
    closure passed here absorbs ``**kwargs``. The callbacks take
    ``(name, result)`` and ``(name, error)``.
    """

    def __call__(
        self,
        name: str,
        func: Callable[..., Any],
        *,
        on_success: Callable[[str, Any], None] | None = ...,
        on_failure: Callable[[str, BaseException], None] | None = ...,
    ) -> Any: ...


def thread_submit(
    name: str,
    func: Callable[..., Any],
    *,
    on_success: Callable[[str, Any], None] | None = None,
    on_failure: Callable[[str, BaseException], None] | None = None,
) -> None:
    """A ``Submit`` for a host with no task manager (QUILL Lite).

    One daemon thread, one result, no cancellation -- which is honest for this
    job: an update download the user explicitly asked for, whose only failure
    mode is a network error the callback reports. The callbacks are invoked on
    the worker thread exactly as the task manager does it; every caller here
    marshals back with ``wx.CallAfter``.
    """
    import threading

    def _run() -> None:
        try:
            result = func(
                cancellation_token=None,
                operation_id=name,
                progress_callback=lambda *_a, **_k: None,
            )
        except BaseException as error:  # noqa: BLE001 - mirrors QuillTaskManager
            if on_failure is not None:
                on_failure(name, error)
            return
        if on_success is not None:
            on_success(name, result)

    threading.Thread(  # GATE-40-OK: one-shot update download for a host with no
        # task manager (QUILL Lite); nothing to cancel, result reported to the caller.
        target=_run,
        name=f"quill-{name}",
        daemon=True,
    ).start()


def download_and_offer_install(
    parent: wx.Window,
    *,
    release: Any,
    target_dir: Path,
    portable: bool,
    announce: Callable[[str], Any],
    show_message_box: Callable[..., Any],
    show_modal_dialog: Callable[[Any, str], int],
    submit: Submit,
    close_app: Callable[[], Any],
) -> None:
    """Download the release asset to *target_dir*, then offer install actions.

    Progress is announced at 25/50/75 percent rather than continuously: a
    percentage read out on every socket read is noise, and three milestones are
    enough to know the thing is moving. A release with no downloadable asset
    falls back to opening its web page, which is the only remaining honest
    answer.
    """
    from quill.core.updater.preflight import is_setup_asset, no_portable_update_text
    from quill.core.updates import download_release_asset

    url = str(getattr(release, "download_url", "") or "")
    version = str(getattr(release, "version", "") or "")
    if portable and is_setup_asset(url):
        # Never fetch Setup for a portable copy (#3964): say so, change nothing.
        show_message_box(
            no_portable_update_text(version), "Check for Updates", wx.ICON_INFORMATION | wx.OK
        )
        return
    if "/releases/download/" not in url:
        import webbrowser

        if url and webbrowser.open(url):
            announce(f"Opened download page for {version}")
        else:
            announce("No downloadable update asset found.")
        return

    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / (url.rsplit("/", 1)[-1] or f"update-{version}")
    announce(f"Downloading update {version}")
    last_milestone = {"value": -1}

    def _progress(done: int, total: int) -> None:
        if total <= 0:
            return
        percent = int(done * 100 / total)
        milestone = percent - (percent % 25)
        if milestone > last_milestone["value"] and milestone in (25, 50, 75):
            last_milestone["value"] = milestone
            wx.CallAfter(announce, f"Update download {milestone} percent")

    def _download(**_kw: object) -> None:
        # Absorb the task manager's injected kwargs (cancellation_token, ...).
        size = int(getattr(release, "size", 0) or 0)
        digest = str(getattr(release, "download_digest", "") or "")
        if size and digest:
            # A build from the signed v2 list: resumable, and checked against
            # the list's own size and SHA-256 (release channels, plan 6.4).
            from quill.core.updater.download import download_verified

            download_verified(url, target, sha256=digest, size=size, progress=_progress)
            return
        download_release_asset(
            url,
            target,
            progress=_progress,
            expected_sha256=str(getattr(release, "download_digest", "") or ""),
        )

    def _downloaded(_name: str, _result: object) -> None:
        wx.CallAfter(
            offer_install,
            parent,
            release=release,
            target=target,
            portable=portable,
            announce=announce,
            show_message_box=show_message_box,
            show_modal_dialog=show_modal_dialog,
            close_app=close_app,
        )

    def _failed(_name: str, error: BaseException) -> None:
        wx.CallAfter(
            show_message_box,
            f"Update download failed: {certificate_problem(error) or error}",
            "Check for Updates",
            wx.ICON_ERROR | wx.OK,
        )

    submit("app-update-download", _download, on_success=_downloaded, on_failure=_failed)


def can_apply_download(target: str, digest: str) -> bool:
    """True when "Install and restart" may be offered for the downloaded file.

    It must be something this platform can apply, and its bytes must have been
    checked against a published SHA-256: an installer that runs as the user is
    never offered on the strength of one unchecked redirect chain (#2328). With
    no digest the person still gets "Open folder".
    """
    return (
        target.lower().endswith((".exe", ".msi", ".zip"))
        and sys.platform.startswith("win")
        and bool(digest.strip())
    )


def offer_install(
    parent: wx.Window,
    *,
    release: Any,
    target: Path,
    portable: bool,
    announce: Callable[[str], Any],
    show_message_box: Callable[..., Any],
    show_modal_dialog: Callable[[Any, str], int],
    close_app: Callable[[], Any],
) -> None:
    """Post-download: Install and restart now, Open folder, or Close.

    Close is the escape and carries no access key (GATE-14); Install is the
    default when the asset is something this platform can actually apply.
    """
    version = str(getattr(release, "version", "") or "")
    announce(f"Update {version} downloaded")
    digest = str(getattr(release, "download_digest", "") or "")
    applyable = can_apply_download(str(target), digest)
    no_digest_line = (
        ""
        if digest or not str(target).lower().endswith((".exe", ".msi", ".zip"))
        else (
            "This release published no checksum, so QUILL cannot confirm the file is "
            "intact and will not run it for you. "
        )
    )
    action_line = no_digest_line + (
        "Select 'Install and restart now' to update and relaunch automatically, "
        "or 'Install when I close' to keep using the app and update the next "
        "time you close it -- your settings and data are kept either way -- or "
        if applyable
        else ""
    )
    dialog = wx.Dialog(
        parent, title="Update downloaded", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
    )
    sizer = wx.BoxSizer(wx.VERTICAL)
    body = reading_field(
        dialog,
        f"Update {version} downloaded.\n\n"
        f"Saved to: {target}\n\n"
        f"{action_line}Select 'Open folder' to find it.",
        name="Update details, read-only",
        min_lines=6,
        min_chars=60,
    )
    set_spoken_name(body, "Update details")
    add_reading_field(sizer, body, border=12)
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    buttons.AddStretchSpacer()
    close_btn = wx.Button(dialog, wx.ID_CANCEL, label="Close")
    folder_btn = wx.Button(dialog, wx.ID_OPEN, label="Open folder")
    close_btn.Bind(wx.EVT_BUTTON, lambda _e: dialog.EndModal(wx.ID_CANCEL))
    folder_btn.Bind(wx.EVT_BUTTON, lambda _e: dialog.EndModal(wx.ID_OPEN))
    buttons.Add(close_btn, 0, wx.RIGHT, 6)
    buttons.Add(folder_btn, 0, wx.RIGHT, 6)
    if applyable:
        later_btn = wx.Button(dialog, wx.ID_APPLY, label="Install when I &close")
        later_btn.SetHelpText(
            "Keeps the app open now, and installs the update the next time you "
            "close it. It does not reopen by itself; the next time you open it, "
            "it is the new version."
        )
        later_btn.Bind(wx.EVT_BUTTON, lambda _e: dialog.EndModal(wx.ID_APPLY))
        buttons.Add(later_btn, 0, wx.RIGHT, 6)
        apply_btn = wx.Button(dialog, wx.ID_OK, label="Install and restart now")
        apply_btn.Bind(wx.EVT_BUTTON, lambda _e: dialog.EndModal(wx.ID_OK))
        apply_btn.SetDefault()
        buttons.Add(apply_btn, 0)
    else:
        close_btn.SetDefault()
    sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, 12)
    dialog.SetSizerAndFit(sizer)
    apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
    dialog.CentreOnParent()
    result = show_modal_dialog(dialog, "Update downloaded")
    dialog.Destroy()
    if result == wx.ID_OPEN:
        # Off the UI thread (#3822): Explorer starts on a worker, a failure is
        # said once, and success is Explorer's own window (GATE-13), so the
        # "Opening ..." line the action returns is deliberately not spoken.
        from quill.ui.persistence_reporting import open_folder_action

        open_folder_action(Path(str(target)), announce=announce)()
        return
    if result in (wx.ID_OK, wx.ID_APPLY) and applyable:
        on_close = result == wx.ID_APPLY
        apply_and_restart(
            release=release,
            target=Path(str(target)),
            portable=portable,
            announce=announce,
            show_message_box=show_message_box,
            # Updating on close leaves the app open: nothing to close now.
            close_app=(lambda: None) if on_close else close_app,
            when="on_close" if on_close else "now",
        )


def apply_and_restart(
    *,
    release: Any,
    target: Path,
    portable: bool,
    announce: Callable[[str], Any],
    show_message_box: Callable[..., Any],
    close_app: Callable[[], Any],
    when: str = "now",
) -> None:
    """Apply the downloaded update and relaunch (one click), or -- with
    ``when="on_close"`` -- arrange for it to be applied when the app closes.

    *close_app* is called only on success -- on any failure the app stays open
    and the user can still open the folder and update by hand, because an
    update that cannot be applied must never leave somebody with no editor.
    Passed in rather than derived from a window: for QUILL Lite the thing to
    close is the MDI shell, not the document the dialog is parented to.
    """
    from quill.core.paths import app_data_dir
    from quill.ui.update_apply import apply_update_and_restart

    if apply_update_and_restart(
        target=target,
        portable=portable,
        version=str(getattr(release, "version", "")),
        app_data_dir=app_data_dir(),
        announce=announce,
        show_error=lambda msg: show_message_box(msg, "Update", wx.ICON_ERROR | wx.OK),
        # Unfinished work turns "now" into "when you close" (#2560): said on
        # screen, where the reader reads it and it stays until it is answered.
        show_notice=lambda msg: show_message_box(msg, "Update", wx.ICON_INFORMATION | wx.OK),
        when=when,
        prerelease=getattr(release, "prerelease", None),
    ):
        close_app()
