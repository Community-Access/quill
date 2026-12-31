"""The rest of one app's commands (``qv.md`` section 2, the context menu).

Install with Installer and Install as Portable, Release Channel for This App,
Open Its Folder and Copy Its Download Link -- on the Apps menu and the app
list's context menu beside Open, Install, Update, Repair and Uninstall -- and
the welcome's two defaults on the Options menu (Install New Apps as Portable,
Put New Apps on Beta), so every answer it took can be changed without it.

* **Install as...** remembers that app's own edition over the welcome's
  default (``QuillVilleSettings.app_editions``), and only when that edition has
  a download: an app with no portable download says so and changes nothing. It
  never quietly offers the installer instead.
* **Release Channel for This App** is the family's shared window, for that app.
* **The welcome's Beta** puts an app QuillVille installs on Beta, unless the
  app already has a channel of its own (:meth:`_join_beta_if_unset`).
"""

from __future__ import annotations

import os
from typing import Any

from quill.apps.quillville_model import AppRow

__all__ = ["QuillVilleAppCommandsMixin"]


class QuillVilleAppCommandsMixin:
    """Mixed into ``QuillVilleFrame`` after the actions mixin."""

    # -- install as --------------------------------------------------------------- #

    def cmd_install_as_installed(self) -> None:
        """Apps > Install with Installer."""
        self._install_as("installed")

    def cmd_install_as_portable(self) -> None:
        """Apps > Install as Portable."""
        self._install_as("portable")

    def _apply_editions(self) -> None:
        from quill.core.quillville.welcome import environment_for

        self._local_env = environment_for(self._settings, self._local_env)  # type: ignore[attr-defined]

    def _install_as(self, edition: str) -> None:
        row = self._row_or_say()  # type: ignore[attr-defined]
        if row is None or self._no_downloads():  # type: ignore[attr-defined]
            return
        name = row.app.name
        if row.local.installed:
            kind = "a portable copy" if row.local.kind == "portable" else "installed"
            self._announce(  # type: ignore[attr-defined]
                f"{name} is already {kind}. Uninstall it first to install it the other way."
            )
            return
        editions = self._settings.app_editions  # type: ignore[attr-defined]
        before = editions.get(row.key)
        editions[row.key] = edition
        self._apply_editions()
        release = self._release_for(row)  # type: ignore[attr-defined]
        wanted = "portable" if edition == "portable" else "installer"
        if release is None or release.kind != wanted:
            if before is None:
                editions.pop(row.key, None)
            else:
                editions[row.key] = before
            self._apply_editions()
            if self._payload is None:  # type: ignore[attr-defined]
                self._announce(row.status.status)  # type: ignore[attr-defined]
            else:
                self._announce(  # type: ignore[attr-defined]
                    f"{name} has no {edition} download yet. Nothing was changed."
                )
            return
        self._save_settings()  # type: ignore[attr-defined]
        self._rebuild(select_key=row.key)  # type: ignore[attr-defined]
        self.cmd_install_app()  # type: ignore[attr-defined]

    # -- the welcome's defaults, on the Options menu ---------------------------------- #

    def new_apps_portable(self) -> bool:
        """Whether an app with no edition of its own downloads as a portable copy."""
        edition = self._settings.default_edition  # type: ignore[attr-defined]
        if edition:
            return bool(edition == "portable")
        env = getattr(self, "_local_env", None)
        return bool(env is not None and env.portable)

    def set_new_apps_portable(self, enabled: bool) -> None:
        """Options > Install New Apps as Portable: the welcome's second page, again."""
        from quill.core.quillville.local import portable_home

        self._settings.default_edition = "portable" if enabled else "installed"  # type: ignore[attr-defined]
        self._save_settings()  # type: ignore[attr-defined]
        self._apply_editions()
        selected = self.selected_row()  # type: ignore[attr-defined]
        self._rebuild(select_key=selected.key if selected is not None else "")  # type: ignore[attr-defined]
        home = portable_home(self._local_env)  # type: ignore[attr-defined]
        self._announce(  # type: ignore[attr-defined]
            f"New apps will be installed as portable copies, in {home}."
            if enabled and home is not None
            else "New apps will be installed as portable copies."
            if enabled
            else "New apps will be installed in Program Files."
        )

    def set_new_apps_beta(self, enabled: bool) -> None:
        """Options > Put New Apps on Beta: the welcome's channel, again."""
        self._settings.default_channel = "beta" if enabled else "stable"  # type: ignore[attr-defined]
        self._save_settings()  # type: ignore[attr-defined]
        self._announce(  # type: ignore[attr-defined]
            "Each app QuillVille installs from now on starts on Beta."
            if enabled
            else "Each app QuillVille installs from now on starts on Stable."
        )

    def sync_option_checks(self) -> None:
        """Tick the Options menu's rows to match the settings, after the welcome changed them."""
        ids = getattr(self, "_option_item_ids", {})
        menu_bar = self.frame.GetMenuBar()  # type: ignore[attr-defined]
        if menu_bar is None:
            return
        settings = self._settings  # type: ignore[attr-defined]
        values = {
            "quillville.check_automatically": settings.check_automatically,
            "quillville.install_automatically": settings.install_automatically,
            "quillville.show_setup_window": self.show_setup_window_enabled(),  # type: ignore[attr-defined]
            "quillville.default_portable": self.new_apps_portable(),
            "quillville.default_beta": settings.default_channel == "beta",
        }
        for command_id, item_id in ids.items():
            if command_id in values:
                menu_bar.Check(int(item_id), bool(values[command_id]))

    # -- the release channel --------------------------------------------------------- #

    def _join_beta_if_unset(self, app_key: str) -> bool:
        """The welcome's Beta, for one app with no channel of its own. True when it joined."""
        if self._settings.default_channel != "beta":  # type: ignore[attr-defined]
            return False
        try:
            from quill.core.updater.channels import ChannelState, load_channels, update_states

            if load_channels().has(app_key):
                return False
            update_states({app_key: ChannelState(channel="beta", set_by="you")})
        except Exception:  # noqa: BLE001 - an unwritable channel file leaves Stable, as before
            return False
        return True

    def cmd_app_release_channel(self) -> None:
        """Apps > Release Channel for This App: the shared window, for this app."""
        row = self._row_or_say()  # type: ignore[attr-defined]
        if row is None:
            return
        from quill.core.updater.profiles import PROFILES

        if row.key not in PROFILES:
            self._announce(f"{row.app.name} has no release channels yet.")  # type: ignore[attr-defined]
            return
        from quill.ui.updates.flow import open_release_channel

        key = row.key
        open_release_channel(
            self._dialog_parent(),  # type: ignore[attr-defined]
            app_key=key,
            installed_version=row.status.installed_version,
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
            announce=self._announce,  # type: ignore[attr-defined]
            on_changed=lambda _state: self._rebuild(select_key=key),  # type: ignore[attr-defined]
        )

    # -- its folder, its link ----------------------------------------------------------- #

    def cmd_open_app_folder(self) -> None:
        """Apps > Open Its Folder, in File Explorer."""
        row = self._row_or_say()  # type: ignore[attr-defined]
        if row is None:
            return
        folder = row.local.folder
        if folder is None:
            self._announce(  # type: ignore[attr-defined]
                f"{row.app.name} is not installed."
                if not row.local.installed
                else f"QuillVille cannot tell where {row.app.name} is installed."
            )
            return
        try:
            if hasattr(os, "startfile"):
                os.startfile(str(folder))  # noqa: S606 - the folder QuillVille found the app in
            else:
                from quill.core.file_manager import reveal_in_file_manager

                reveal_in_file_manager(folder)
        except OSError as error:
            self._announce(f"Could not open {folder}: {error}")  # type: ignore[attr-defined]

    def download_link(self, row: AppRow) -> str:
        """The address of the download this app would take; "" when there is none."""
        release: Any = self._release_for(row)  # type: ignore[attr-defined]
        return str(release.url) if release is not None else ""

    def cmd_copy_download_link(self) -> None:
        """Apps > Copy Its Download Link: the address of this app's download."""
        row = self._row_or_say()  # type: ignore[attr-defined]
        if row is None:
            return
        url = self.download_link(row)
        if not url:
            self._announce(  # type: ignore[attr-defined]
                f"No download of {row.app.name} is published for this edition yet."
            )
            return
        if self._copy_to_clipboard(url):  # type: ignore[attr-defined]
            self._announce(f"Copied the download link for {row.app.name}.")  # type: ignore[attr-defined]
        else:
            self._announce("Could not open the clipboard.")  # type: ignore[attr-defined]
