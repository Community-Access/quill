"""Help > Check for Updates, Report an Issue and Email Support, for QUILL Scan.

Scan 1.0 and 1.1 shipped without any of the three, so the only way to learn of
a new version was the web site, and the only way to reach support was an
address in the About box. Nothing here is Scan's own implementation:

* **Check for Updates** reads QUILL Scan's signed v2 list
  (``docs/site/updates/v2/quillscan.json``) the way every family app does, and
  QUILL Scan's GitHub releases (``quill-quillscan-v`` tags, ``QuillScan-``
  assets) only while no list is published. It offers what is newer on the
  chosen release channel with the shared offer dialog
  (:mod:`quill.ui.update_notice`), download and Install-and-restart
  (:mod:`quill.ui.update_download`). Help > Release Channel... is the family's
  shared window (:mod:`quill.apps.release_channel_menu`), which reaches the
  same download through :meth:`ScanHelpCommands._download_app_update`.
* **Report an Issue** is the family's support form
  (:mod:`quill.ui.support_dialog`): the same fields everywhere, written into
  the reader's own mail program, and never a public GitHub issue.
* **Email Support** opens a blank message to the help desk, for anyone who
  would rather write in their own words than fill in a form.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import wx

from quill.apps.scan_version import BUILD, VERSION
from quill.ui.dialog_contract import show_message_box, show_modal_dialog

#: The catalog key, the repository and the asset prefix of every Scan release.
APP_KEY = "quillscan"
REPOSITORY = "Community-Access/quill"
ASSET_PREFIX = "QuillScan"
TITLE = "QUILL Scan"


def installed() -> str:
    """The version the installer recorded, else this code's own."""
    from quill.core.app_version import installed_version

    return installed_version(VERSION, build=BUILD)


def _portable() -> bool:
    from quill.core.install_edition import PORTABLE, detect

    return detect() == PORTABLE


def _github_releases(portable: bool) -> list[Any]:
    """QUILL Scan's GitHub releases, newest first, each pointing at the one
    download this copy can use: the portable zip or the installer (two assets,
    one question: ``match_edition=False``)."""
    from quill.core.updates import fetch_app_releases

    return fetch_app_releases(
        ASSET_PREFIX,
        f"https://api.github.com/repos/{REPOSITORY}/releases",
        prefer_portable=portable,
        match_edition=False,
    )


def releases(portable: bool) -> list[Any]:
    """The builds Check for updates chooses from: the signed v2 list, the way
    every family app reads it (``feed_fetch.releases_for_check``), and the
    GitHub listing only while no list is published. A list that exists but
    cannot be trusted raises rather than falling back to unsigned data.

    For a portable copy the list's installer-only builds are added after its
    portable ones, so ``_offer_update`` can still say a newer version has only
    an installer, as it does from the GitHub listing.
    """
    from quill.core.updater.feed_fetch import releases_for_check

    setup_only: list[Any] = []
    found = releases_for_check(
        APP_KEY,
        lambda: _github_releases(portable),
        portable=portable,
        setup_only=setup_only if portable else None,
    )
    return [*found, *setup_only]


def confirm_update_start(version: str, announce: Any) -> None:
    """Tell an update helper waiting on this start that it worked. Never raises.

    Scan 1.1.1 to 1.2.0 ran "Install and restart" under QUILL's name, so the
    helper waits two minutes for ``started-<version>.ok`` in QUILL's data
    folder's ``updates`` and then tries to undo the update -- with QUILL's own
    kept installer, when QUILL has one (``quill.core.updater.apply``). Nothing
    in Scan ever wrote it. A portable copy's folder is Scan's alone, so
    it gets the whole start-up book-keeping, history and clean-up included; an
    installed copy's folder is QUILL's, so it gets the marker and nothing that
    would touch QUILL's own kept installer.
    """
    from quill.core.paths import app_data_dir
    from quill.io.scanning.scan_paths import portable_data

    try:
        updates = app_data_dir() / "updates"
        if portable_data() is not None:
            from quill.ui.updates.started import confirm_after_start

            confirm_after_start(
                app_key=APP_KEY,
                app_name=TITLE,
                version=version,
                updates_dir=updates,
                announce=announce,
            )
            return
        from quill.core.updater.apply import mark_started_only

        mark_started_only(updates, version, setup_prefix=ASSET_PREFIX)
    except Exception:  # noqa: BLE001 - book-keeping must never cost a launch
        pass


class ScanHelpCommands:
    """Mixed into ``ScanWindow``: the three Help rows, and the start that
    answers an update helper."""

    def launch(self, hidden: bool = False) -> None:
        """Show the window (or tray), then confirm startup and defer the services."""
        from quill.apps.scan_startup import defer_scan_startup

        self.tray.launch(hidden=hidden)  # type: ignore[attr-defined]
        wx.CallAfter(confirm_update_start, installed(), self._announce)
        defer_scan_startup(self, wx)

    def check_for_updates(self) -> None:
        """Help > Check for Updates... (Ctrl+Alt+U, the family's key)."""
        from quill.ui.update_download import thread_submit

        portable = _portable()
        self._announce("Checking for updates")

        def fetch(**_kw: object) -> object:
            return releases(portable)

        def failed(_name: str, error: BaseException) -> None:
            from quill.core.net import certificate_problem

            wx.CallAfter(
                self._update_message,
                f"Could not check for updates: {certificate_problem(error) or error}",
                wx.ICON_ERROR,
            )

        thread_submit(
            "scan-update-check",
            fetch,
            on_success=lambda _name, found: wx.CallAfter(self._offer_update, found, portable),
            on_failure=failed,
        )

    def _update_message(self, message: str, icon: int = wx.ICON_INFORMATION) -> None:
        if not getattr(self, "closed", False):
            show_message_box(message, "Check for Updates", icon | wx.OK, self)

    def _offer_update(self, found: Any, portable: bool) -> None:
        if getattr(self, "closed", False):
            return
        from quill.core.updater.check import evaluate, up_to_date_text
        from quill.core.updater.preflight import is_setup_asset, no_portable_update_text
        from quill.core.updates import is_newer_version

        current = installed()
        # Stable only, newest by version, never GitHub's list order.
        releases_found = list(found)
        compatible = (
            [item for item in releases_found if not is_setup_asset(item.download_url)]
            if portable
            else releases_found
        )
        result = evaluate(APP_KEY, current, compatible)
        newest = result.target
        if newest is None or not is_newer_version(current, newest.version):
            if portable:
                from quill.core.updater.policy import choose_offer

                unavailable = choose_offer(current, releases_found, result.state).target
                if unavailable is not None and is_setup_asset(unavailable.download_url):
                    if is_newer_version(current, unavailable.version):
                        self._update_message(no_portable_update_text(unavailable.version))
                        return
            self._update_message(up_to_date_text(current, result.state))
            return
        from quill.ui.update_notice import show_update_available

        choice = show_update_available(
            self,
            app_name=TITLE,
            current_version=current,
            release=newest,
            show_modal_dialog=show_modal_dialog,
            announce=self._announce,
        )
        if choice == "update":
            self._download_update(newest, portable)

    def append_release_channel(self, help_menu: Any) -> Any:
        """Help > Release Channel... (Stable, Beta or Dev), the family's shared row.

        Added after every other Help row so the shared helper picks a letter
        none of them uses, then moved to sit after Check for updates, as in
        Quill Weather.
        """
        from quill.apps import release_channel_menu

        updates_id = self.commands["updates"].GetId()
        ref = release_channel_menu.append(self, help_menu, "quillscan", updates_id)
        item = help_menu.FindItemById(int(ref))
        if item is not None:
            help_menu.Remove(item)
            ids = [row.GetId() for row in help_menu.GetMenuItems()]
            help_menu.Insert(ids.index(updates_id) + 1, item)
        return ref

    def _download_app_update(self, release: Any) -> None:
        """A build the Release Channel window installs: the same download as
        Check for updates, for this copy's edition."""
        self._download_update(release, _portable())

    def _download_update(self, release: Any, portable: bool) -> None:
        from quill.core.paths import running_app_data_dir
        from quill.ui.update_download import download_and_offer_install, thread_submit

        download_and_offer_install(
            self,
            release=release,
            target_dir=running_app_data_dir() / "updates",
            portable=portable,
            announce=self._announce,
            show_message_box=lambda message, caption, style: show_message_box(
                message, caption, style, self
            ),
            show_modal_dialog=show_modal_dialog,
            submit=thread_submit,
            close_app=self.Close,
        )

    def open_whats_new_page(self) -> None:
        """Help > What's new: this version's own page, by the family's one rule."""
        from quill.ui.whats_new import open_whats_new

        open_whats_new("quillscan", "QUILL Scan", self.say, host=self)

    def open_changelog_page(self) -> None:
        """Help > Changelog: every version's changes, online when this copy has none."""
        from quill.ui.whats_new import open_changelog

        open_changelog("quillscan", "QUILL Scan", self.say)

    @staticmethod
    def _docs_folder() -> Path:
        """``docs`` beside the frozen exe, or in this checkout's QUILL Scan."""
        if getattr(sys, "frozen", False):
            return Path(sys.executable).parent / "docs"
        return Path(__file__).resolve().parents[2] / "standalone" / "quillscan" / "docs"

    def open_key_card(self) -> None:
        """Help > Key card (#2217): silent when the browser opens, a sentence when not."""
        from quill.ui.key_card import KEY_CARD_STEM, open_key_card

        open_key_card(
            [self._docs_folder() / f"{KEY_CARD_STEM}.html"],
            app_name=TITLE,
            standalone_folder="quillscan",
            announce=self.say,  # type: ignore[attr-defined]
            open_url=wx.LaunchDefaultBrowser,
        )

    def report_issue(self) -> None:
        """Help > Report an Issue... (Ctrl+Alt+F2): the family's support form."""
        from quill.ui.support_dialog import open_support_message

        open_support_message(self, source_app=TITLE, app_version=installed())

    def open_family_news(self) -> None:
        """Help > Family News (Ctrl+Alt+PageDown): the family's messages for QUILL Scan."""
        from quill.ui.family_news import open_family_news

        open_family_news(self, app_key="quillscan")

    def email_support(self) -> None:
        """Help > Email Support...: a message to the help desk, through the family's handoff.

        The address and the subject go on the clipboard before the mail program
        is asked (quill.ui.mail_handoff), because Windows can say a mail program
        answered when none did.
        """
        from quill.core.mail_drafts import draft_to
        from quill.core.support_message import SUPPORT_EMAIL
        from quill.ui.mail_handoff import send_mail

        draft = draft_to(SUPPORT_EMAIL, subject=f"{TITLE} {installed()}")
        send_mail(self, draft, title="Email Support")
