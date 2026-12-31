"""Open, install, update, repair and uninstall, from the window (``quillville-hub.md`` section 6).

The actions themselves are the core's (:mod:`quill.core.quillville.actions`):
each returns one sentence and never raises. What this adds is the window's
half:

* **On the task manager.** A download and an installer can take minutes, so
  each runs on a worker; its progress goes to the status bar and the row says
  *Working* until it ends, through ``wx.CallAfter``. One action at a time per
  app. Install, Update and Repair also open the download window
  (:mod:`quill.apps.quillville_progress`, QuillVille 1.1.0), which says in
  words what the download is doing and whose Cancel stops it.
* **One sentence at the end**, spoken through the announcement service (so it
  is brailled too, GATE-BRAILLE) -- the result the reader cannot know.
* **Asked first.** Uninstall names the app, and a portable copy's folder is
  named again in a second question. An update of an app that is open asks
  "Quill Radio is open. Close it and update?" and only then runs with
  ``confirmed_close=True``. Every question answers No by default.
* **Safe Mode downloads nothing.** Open and Uninstall still work.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.apps.quillville_model import AppRow
from quill.apps.quillville_progress import cancelled_sentence, no_phase
from quill.core.quillville.actions import ActionResult, UpdateAllResult, UpdateItem

__all__ = ["QuillVilleActionsMixin"]

_SAFE_MODE_DOWNLOADS = "Safe Mode: QuillVille does not download apps."

_NOTES_HELP = (
    "What changed in every version newer than the one on this computer, newest first. "
    "Each version starts with a line naming it and when it was released. Read it with "
    "the arrow keys; Copy puts all of it on the clipboard."
)

_PAST = {
    "install": "installed",
    "update": "updated",
    "repair": "repaired",
    "uninstall": "removed",
}

_GERUNDS = {
    "install": "installing",
    "update": "updating",
    "repair": "repairing",
    "uninstall": "removing",
}


class QuillVilleActionsMixin:
    """The Apps menu, the buttons and the list's keys. Mixed into ``QuillVilleFrame``."""

    # -- helpers --------------------------------------------------------------- #

    def _row_or_say(self) -> AppRow | None:
        row = self.selected_row()  # type: ignore[attr-defined]
        if row is None:
            self._announce("Select an app in the list first.")  # type: ignore[attr-defined]
        return row

    def _busy_keys(self) -> set[str]:
        return set(self._working)  # type: ignore[attr-defined]

    def _ask(self, question: str, caption: str) -> bool:
        """A Yes/No question whose default is No; True only for Yes."""
        answer = self._show_message_box(  # type: ignore[attr-defined]
            question, caption, wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        )
        return bool(answer == wx.YES)

    def _run(
        self,
        row: AppRow,
        action: str,
        work: Callable[[Callable[[int, int], None], Callable[[str], None], Any], ActionResult],
        *,
        after: Callable[[ActionResult], bool] | None = None,
        download: tuple[str, bool] | None = None,
    ) -> bool:
        """Run *work* (given progress, phase and setup callbacks) on the task manager; say its end.

        *after* may take the result over and return True to say nothing more.
        *download*, ("QUILL Scan 1.3.0", portable?), opens the download window.
        """
        if row.key in self._working:  # type: ignore[attr-defined]
            self._announce(f"{row.app.name} is already being worked on.")  # type: ignore[attr-defined]
            return False
        gerund = _GERUNDS.get(action, action)
        self._working[row.key] = gerund  # type: ignore[attr-defined]
        self._rebuild(select_key=row.key)  # type: ignore[attr-defined]
        self._set_status(f"{gerund.capitalize()} {row.app.name}...")  # type: ignore[attr-defined]
        progress = self._progress(row, gerund)  # type: ignore[attr-defined]
        phase: Callable[[str], None] = no_phase
        setup: Any = None
        if download is not None:
            name, portable = download
            progress, phase, setup = self._download_reporters(  # type: ignore[attr-defined]
                row.key, name, portable=portable, status_progress=progress
            )

        def job(**_kw: Any) -> ActionResult:
            return work(progress, phase, setup)

        def done(_name: str, result: ActionResult) -> None:
            self._working.pop(row.key, None)  # type: ignore[attr-defined]
            if result.detail == "cancelled" and download is not None:
                result = replace(result, message=cancelled_sentence(download[0]))
            if after is not None and after(result):
                self._download_finished(row.key, result.message, ok=result.ok)  # type: ignore[attr-defined]
                self._rebuild(select_key=row.key)  # type: ignore[attr-defined]
                return
            self._download_finished(row.key, result.message, ok=result.ok)  # type: ignore[attr-defined]
            self._finish(row.key, result.message)

        def failed(_name: str, error: BaseException) -> None:
            self._working.pop(row.key, None)  # type: ignore[attr-defined]
            sentence = f"{row.app.name} could not be {_PAST.get(action, action)}: {error}"
            self._download_finished(row.key, sentence, ok=False)  # type: ignore[attr-defined]
            self._finish(row.key, sentence)

        self._task_manager.submit(  # type: ignore[attr-defined]
            f"quillville-{action}-{row.key}", job, on_success=done, on_failure=failed
        )
        return True

    def _finish(self, key: str, sentence: str) -> None:
        self._rebuild(select_key=key)  # type: ignore[attr-defined]
        self._announce(sentence)  # type: ignore[attr-defined]
        self._refresh_local(select_key=key)  # type: ignore[attr-defined]

    def _apps(self) -> tuple[Any, ...]:
        return self._catalogue.apps  # type: ignore[attr-defined]

    # -- the primary button and Enter ------------------------------------------------ #

    def cmd_primary(self) -> None:
        """The button named for what the selected app needs most."""
        row = self._row_or_say()
        if row is None:
            return
        action = row.status.primary_action
        if action == "open":
            self.cmd_open_app()
        elif action == "install":
            self.cmd_install_app()
        elif action == "update":
            self.cmd_update_app()
        elif action == "update_quillville":
            self.check_for_updates()  # type: ignore[attr-defined]
        else:
            self._announce(row.status.status)  # type: ignore[attr-defined]

    def cmd_open_app(self) -> None:
        """Apps > Open, and Enter on the list."""
        row = self._row_or_say()
        if row is None:
            return
        if not row.status.can_open:
            hint = " Install it first." if row.status.can_install else ""
            self._announce(f"{row.app.name} is not installed.{hint}")  # type: ignore[attr-defined]
            return
        from quill.core.quillville.actions import launch_app

        result = launch_app(
            row.app,
            row.local,
            local_env=self._local_env,  # type: ignore[attr-defined]
            env=self._services.action_env,  # type: ignore[attr-defined]
        )
        self._announce(result.message)  # type: ignore[attr-defined]
        if result.ok:
            self._refresh_local(select_key=row.key)  # type: ignore[attr-defined]

    # -- install, update, repair ------------------------------------------------------- #

    def _no_downloads(self) -> bool:
        if self._safe_mode:  # type: ignore[attr-defined]
            self._announce(_SAFE_MODE_DOWNLOADS)  # type: ignore[attr-defined]
            return True
        return False

    def cmd_install_app(self, *, after_check: bool = False) -> None:
        """Apps > Install. With no release read for the app yet, read them, then install.

        *after_check* is the call that comes back once they were read
        (``run_pending_installs``): it never asks for another read.
        """
        row = self._row_or_say()
        if row is None or self._no_downloads():
            return
        if row.local.installed:
            self._announce(f"{row.app.name} is already installed.")  # type: ignore[attr-defined]
            return
        if row.status.can_install and row.latest is None:
            if after_check:
                self._announce(  # type: ignore[attr-defined]
                    f"Could not check for a version of {row.app.name} to install. "
                    "Check the connection, then try again."
                )
                return
            # No listing for it this session: read them, then install (run_pending_installs).
            if row.key not in self._pending_installs:  # type: ignore[attr-defined]
                self._pending_installs.append(row.key)  # type: ignore[attr-defined]
            self._announce(f"Checking for the newest version of {row.app.name}...")  # type: ignore[attr-defined]
            self._start_refresh(quiet=True)  # type: ignore[attr-defined]
            return
        if not row.status.can_install or row.latest is None:
            self._announce(row.status.status)  # type: ignore[attr-defined]
            return
        if self._join_beta_if_unset(row.key):  # type: ignore[attr-defined]  # the welcome's Beta
            self._rebuild(select_key=row.key)  # type: ignore[attr-defined]
            row = self.selected_row() or row  # type: ignore[attr-defined]
        release = self._release_for(row)
        if release is None:
            if not self._offer_installer_instead(row, missing=True):
                self._announce(row.status.status)  # type: ignore[attr-defined]
            return
        self._install_release(row, release)

    def _install_release(self, row: AppRow, release: Any) -> None:
        from quill.core.quillville.actions import install_app
        from quill.core.quillville.edition_fallback import was_refused

        recording = self._recording_env("install", [(row.app, release)])  # type: ignore[attr-defined]
        env = self._local_env  # type: ignore[attr-defined]

        def offer_installer(result: ActionResult) -> bool:
            """A refused portable zip: ask whether to use the installer (qv2.md)."""
            if release.kind != "portable" or not was_refused(row.app.name, result.message):
                return False
            wx.CallAfter(self._after_portable_refused, row.key, result.message)
            return True

        self._run(
            row,
            "install",
            lambda progress, phase, setup: install_app(
                row.app,
                release,
                local_env=env,
                env=recording,
                progress=progress,
                phase=phase,
                on_setup=setup,
            ),
            after=offer_installer,
            download=(f"{row.app.name} {release.version}", release.kind == "portable"),
        )

    def _after_portable_refused(self, key: str, refusal: str) -> None:
        row = next((item for item in self._rows if item.key == key), None)  # type: ignore[attr-defined]
        if row is None or not self._offer_installer_instead(row, missing=False):
            self._finish(key, refusal)

    def _offer_installer_instead(self, row: AppRow, *, missing: bool) -> bool:
        """Ask to install with the installer when the portable edition cannot be had.

        True when the question was asked (and answered); False when there is no
        installer to offer, so the caller says what it would have said anyway.
        """
        from quill.core.quillville.edition_fallback import (
            installer_instead,
            missing_question,
            refused_question,
        )

        if self._payload is None:  # type: ignore[attr-defined]
            return False
        installer = installer_instead(
            row.app,
            self._apps(),
            self._payload,  # type: ignore[attr-defined]
            row.local,
            self._local_env,  # type: ignore[attr-defined]
            include_prereleases=row.prereleases,
        )
        if installer is None:
            return False
        question = (missing_question if missing else refused_question)(row.app.name)
        if self._ask(question, f"Install {row.app.name}"):
            self._install_release(row, installer)
        else:
            self._finish(row.key, f"{row.app.name} was not installed.")
        return True

    def _release_for(self, row: AppRow, *, version: str = "") -> Any:
        """The release this app's own edition takes: the newest, or *version*."""
        from quill.core.quillville.actions import choose_release

        if self._payload is None:  # type: ignore[attr-defined]
            return None
        return choose_release(
            row.app,
            self._apps(),
            self._payload,  # type: ignore[attr-defined]
            row.local,
            self._local_env,  # type: ignore[attr-defined]
            version=version,
            include_prereleases=row.prereleases,
        )

    def cmd_update_app(self, *, confirmed_close: bool = False) -> None:
        """Apps > Update. An app that is open is asked about first."""
        row = self._row_or_say()
        if row is None or self._no_downloads():
            return
        if not row.status.can_update:
            self._announce(  # type: ignore[attr-defined]
                f"{row.app.name} is not installed."
                if not row.local.installed
                else f"There is no update for {row.app.name}. {row.status.status}"
            )
            return
        release = self._release_for(row)
        if release is None:
            self._announce(row.status.status)  # type: ignore[attr-defined]
            return
        if not confirmed_close and not self._update_question(row):
            self._announce(f"{row.app.name} was not updated.")  # type: ignore[attr-defined]
            return
        from quill.core.quillville.actions import update_app

        recording = self._recording_env("update", [(row.app, release)])  # type: ignore[attr-defined]
        env = self._local_env  # type: ignore[attr-defined]

        def ask_first(result: ActionResult) -> bool:
            if not result.needs_confirmation:
                return False
            wx.CallAfter(self._confirm_running_update, row.key, result.message)
            return True

        self._run(
            row,
            "update",
            lambda progress, phase, setup: update_app(
                row.app,
                release,
                row.local,
                local_env=env,
                env=recording,
                progress=progress,
                confirmed_close=confirmed_close,
                phase=phase,
                on_setup=setup,
            ),
            after=ask_first,
            # An open app is asked about before anything downloads: no window yet.
            download=(
                (f"{row.app.name} {release.version}", release.kind == "portable")
                if confirmed_close or row.local.running is not True
                else None
            ),
        )

    def _confirm_running_update(self, key: str, question: str) -> None:
        row = next((item for item in self._rows if item.key == key), None)  # type: ignore[attr-defined]
        if row is None:
            return
        if not self._ask(question, f"Update {row.app.name}"):
            self._announce(f"{row.app.name} was not updated.")  # type: ignore[attr-defined]
            return
        self.select_app(key)  # type: ignore[attr-defined]
        self.cmd_update_app(confirmed_close=True)

    def cmd_repair_app(self) -> None:
        """Apps > Repair: reinstall the version that is installed."""
        row = self._row_or_say()
        if row is None or self._no_downloads():
            return
        if not row.status.can_repair:
            self._announce(  # type: ignore[attr-defined]
                f"{row.app.name} is not installed."
                if not row.local.installed
                else f"{row.app.name} cannot be repaired from here. {row.status.status}"
            )
            return
        from quill.core.quillville.actions import repair_app
        from quill.core.quillville.fetch import app_releases

        env = self._local_env  # type: ignore[attr-defined]
        from quill.core.quillville.actions import release_edition_portable

        releases = app_releases(
            row.app,
            self._apps(),
            self._payload,  # type: ignore[attr-defined]
            portable=release_edition_portable(row.local, env),
        )
        recording = self._recording_env("repair", [(row.app, r) for r in releases])  # type: ignore[attr-defined]
        self._run(
            row,
            "repair",
            lambda progress, phase, setup: repair_app(
                row.app,
                releases,
                row.local,
                local_env=env,
                env=recording,
                progress=progress,
                phase=phase,
                on_setup=setup,
            ),
            download=(
                f"{row.app.name} {row.local.version}".strip(),
                row.local.kind == "portable",
            )
            if row.local.running is not True
            else None,
        )

    # -- uninstall ---------------------------------------------------------------------- #

    def cmd_uninstall_app(self) -> None:
        """Apps > Uninstall, and Delete on the list: asked first, by name."""
        row = self._row_or_say()
        if row is None:
            return
        if not row.status.can_uninstall:
            self._announce(f"{row.app.name} is not installed.")  # type: ignore[attr-defined]
            return
        name = row.app.name
        caption = f"Uninstall {name}"
        if not self._ask(f"Uninstall {name}? Your settings and documents are kept.", caption):
            return
        folder: Path | None = None
        if row.local.kind == "portable":
            folder = row.local.folder
            if folder is None or not self._ask(
                f"This deletes the folder {folder} and everything in it. Delete it?", caption
            ):
                return
        from quill.core.quillville.actions import uninstall_app

        services = self._services  # type: ignore[attr-defined]
        env = self._local_env  # type: ignore[attr-defined]
        self._run(
            row,
            "uninstall",
            lambda _progress, _phase, _setup: uninstall_app(
                row.app,
                row.local,
                local_env=env,
                env=services.action_env,
                confirm_portable_folder=folder,
            ),
        )

    # -- Update All ------------------------------------------------------------------------ #

    def _update_items(self, *, running_too: bool = True) -> list[UpdateItem]:
        items: list[UpdateItem] = []
        for row in self._rows:  # type: ignore[attr-defined]
            if not row.status.can_update or row.key in self._working:  # type: ignore[attr-defined]
                continue
            if not running_too and row.local.running is not False:
                continue
            release = self._release_for(row)
            if release is not None:
                items.append(UpdateItem(row.app, release, row.local))
        return items

    def cmd_update_all(self) -> None:
        """Apps > Update All: every update, one after another, and one summary."""
        if self._no_downloads():
            return
        items = self._update_items()
        if not items:
            self._announce("Every installed app is up to date.")  # type: ignore[attr-defined]
            return
        self._run_update_all(items)

    def _install_updates_automatically(self) -> None:
        """Install Updates Automatically: only apps known not to be running."""
        items = self._update_items(running_too=False)
        if items:
            self._run_update_all(items)

    def _run_update_all(self, items: list[UpdateItem]) -> None:
        from quill.core.quillville.actions import update_all

        if self._update_all_running:  # type: ignore[attr-defined]
            self._announce("Update All is already running.")  # type: ignore[attr-defined]
            return
        self._update_all_running = True
        for item in items:
            self._working[item.app.key] = "updating"  # type: ignore[attr-defined]
        self._rebuild()  # type: ignore[attr-defined]
        count = len(items)
        self._set_status(  # type: ignore[attr-defined]
            f"Updating {count} {'app' if count == 1 else 'apps'}..."
        )
        env = self._local_env  # type: ignore[attr-defined]
        reporters: dict[str, Callable[[int, int], None]] = {}

        def on_progress(item: UpdateItem, done: int, total: int) -> None:
            report = reporters.get(item.app.key)
            if report is None:
                row = next((r for r in self._rows if r.key == item.app.key), None)  # type: ignore[attr-defined]
                if row is None:
                    return
                report = reporters[item.app.key] = self._progress(row, "updating")
            report(done, total)

        recording = self._recording_env(  # type: ignore[attr-defined]
            "update", [(item.app, item.release) for item in items]
        )

        def job(**_kw: Any) -> UpdateAllResult:
            return update_all(items, local_env=env, env=recording, on_progress=on_progress)

        def finish(sentence: str) -> None:
            self._update_all_running = False
            for item in items:
                self._working.pop(item.app.key, None)  # type: ignore[attr-defined]
            self._rebuild()  # type: ignore[attr-defined]
            self._announce(sentence)  # type: ignore[attr-defined]
            self._refresh_local()  # type: ignore[attr-defined]

        self._task_manager.submit(  # type: ignore[attr-defined]
            "quillville-update-all",
            job,
            on_success=lambda _n, result: finish(result.summary),
            on_failure=lambda _n, error: finish(f"Update All stopped: {error}"),
        )

    # -- what's new, the guide ---------------------------------------------------------------- #

    def cmd_app_update_notes(self) -> None:
        """Apps > Update Notes for This App: what changed in every newer version.

        The words are the signed ones the catalogue carries
        (:mod:`quill.core.quillville.update_notes`), never the open listing's.
        """
        row = self._row_or_say()
        if row is None:
            return
        if not self._releases_checked:  # type: ignore[attr-defined]
            self._announce(  # type: ignore[attr-defined]
                "QuillVille has not been able to read the releases yet. "
                "Refresh, on the View menu, tries again."
            )
            return
        from quill.core.quillville.update_notes import format_update_notes

        installed = row.status.installed_version if row.local.installed else ""
        notes = row.update_notes()
        if not notes:
            self._announce(  # type: ignore[attr-defined]
                f"Nothing is newer than {row.app.name} {installed}."
                if installed
                else f"No release of {row.app.name} is published for this edition yet."
            )
            return
        intro = (
            f"{row.app.name} {installed} is on this computer. What changed in each newer "
            "version, newest first."
            if installed
            else f"Every version of {row.app.name}, newest first."
        )
        self.show_text_report(  # type: ignore[attr-defined]
            f"Update Notes for {row.app.name}",
            intro,
            format_update_notes(notes),
            box_name="Update notes",
            box_help=_NOTES_HELP,
        )

    def _update_question(self, row: AppRow) -> bool:
        """Before an update: what it changes, and Update or Cancel. True for Update."""
        from quill.core.quillville.update_notes import format_update_notes

        installed = row.status.installed_version or "the version on this computer"
        newest = row.status.available_version
        intro = (
            f"Update {row.app.name} from {installed} to {newest}? "
            "What changed in each newer version, newest first:"
        )
        return bool(
            self.show_text_report(  # type: ignore[attr-defined]
                f"Update {row.app.name}",
                intro,
                format_update_notes(row.update_notes()),
                box_name="Update notes",
                box_help=_NOTES_HELP,
                confirm_label="&Update",
            )
        )

    def cmd_app_user_guide(self) -> None:
        """Apps > User Guide for This App: in the browser."""
        row = self._row_or_say()
        if row is None:
            return
        url = row.app.user_guide_url
        if not url:
            self._announce(f"{row.app.name} has no user guide online yet.")  # type: ignore[attr-defined]
            return
        if not self._services.open_url(url):  # type: ignore[attr-defined]
            self._announce(f"Could not open the browser. The guide is at {url}")  # type: ignore[attr-defined]
