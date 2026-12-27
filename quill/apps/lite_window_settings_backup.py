"""Back Up Settings and Restore Settings, for QUILL Lite (#1501).

Asked for by a QUILL user who wanted to configure the app once and carry that
configuration to his other machines: *"the user often makes several changes to a
complex app like this over a long period of time, and they often don't remember
exactly how they got something to work as they did."*

Two rules, and both come straight out of his description.

**The file is a configuration, not a snapshot of one desk.** What describes
*this* computer -- the recent-files list, the restored session, the window size,
the last time it checked for an update -- is left out
(:data:`quill.core.lite.settings.LOCAL_SETTINGS`). Carrying those to another
machine gives you an app pointing at files that are not there, which is the
failure he was asking to avoid rather than a backup of anything.

**Restoring says what was different.** He asked for a wizard that would notice
settings added since the file was written and walk him through them. What
actually answers the question is a sentence: how many came across, how many are
new since, and how many locations were left alone. A listener can act on that;
an interrogation of three hundred settings is not something anybody finishes.

Nothing here writes a partial state. Restore builds the whole settings object
from defaults plus the file, so the result is a configuration you could describe,
rather than a merge of two that nobody can.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import wx

from quill.core.lite.settings import LOCAL_SETTINGS, export_portable, import_portable
from quill.core.settings_portable import UNMARKED
from quill.core.storage import write_text_atomic

__all__ = ["DocumentSettingsBackupMixin"]

#: The file a backup goes in. ``.qsf`` is what QUILL already uses and what the
#: reporter proposed by name, so the two products agree on the extension even
#: though they do not read each other's files.
WILDCARD = "Quill settings files (*.qsf)|*.qsf|All files (*.*)|*.*"

_SUFFIX = ".qsf"

#: How a refused backup's app is named. An app not listed is named as written.
_FAMILY_NAMES = {
    "quill": "QUILL",
    "cast": "QUILL Cast",
    "inkwell": "Quill Inkwell",
    "weather": "Quill Weather",
    "radio": "Quill Radio",
}


def _app_name(app: str) -> str:
    return _FAMILY_NAMES.get(app, app)


class DocumentSettingsBackupMixin:
    """``Tools > Back Up Settings`` / ``Restore Settings``, and the family pair in File."""

    def cmd_backup_settings(self) -> None:
        """Write every portable setting to a file you can take with you."""
        with wx.FileDialog(
            self,
            "Back up settings",
            wildcard=WILDCARD,
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if self._show_lite_modal(dialog, "Back up settings") != wx.ID_OK:
                self.control.SetFocus()
                return
            target = Path(dialog.GetPath())
        if target.suffix.lower() != _SUFFIX:
            target = target.with_suffix(_SUFFIX)
        payload, report = export_portable(self.app.settings)
        try:
            write_text_atomic(target, json.dumps(payload, indent=2))
        except OSError as error:
            # Named, not swallowed: a backup that did not happen and did not say
            # so is worse than no backup, because you stop worrying about it.
            self._announce(f"Could not write {target.name}: {error}")
            self.control.SetFocus()
            return
        message = f"Backed up {report.carried} settings to {target.name}"
        if report.local:
            count = len(report.local)
            noun = "location" if count == 1 else "locations"
            message += (
                f". {count} folder and file {noun} were left out, "
                "because those belong to this computer"
            )
        self._announce(message + ".")
        self.control.SetFocus()

    def cmd_restore_settings(self) -> None:
        """Read a backup back in, and say what was different about it."""
        with wx.FileDialog(
            self,
            "Restore settings",
            wildcard=WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if self._show_lite_modal(dialog, "Restore settings") != wx.ID_OK:
                self.control.SetFocus()
                return
            source = Path(dialog.GetPath())
        try:
            raw = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            self._announce(f"Could not read settings from {source.name}: {error}")
            self.control.SetFocus()
            return
        settings, report = import_portable(raw)
        if report.foreign_app == UNMARKED:
            self._announce(
                f"{source.name} does not say which app it came from, so QUILL Lite will not "
                "restore it. QUILL Lite restores only its own backups. Nothing was changed."
            )
            self.control.SetFocus()
            return
        if report.foreign_app:
            # Refused, not imported (plan.md, settings review): another app's
            # choices under the same names are not a QUILL Lite configuration.
            self._announce(
                f"{source.name} is a settings backup from {_app_name(report.foreign_app)}, "
                "another app in the QUILL family, not from QUILL Lite. QUILL Lite restores "
                "only its own backups. Nothing was changed."
            )
            self.control.SetFocus()
            return
        if not report.carried:
            # A file with nothing this build recognises is almost always the
            # wrong file. Changing every setting to its default on the strength
            # of it would be the worst possible reading of the user's intent.
            self._announce(
                f"{source.name} has no settings this version recognises. Nothing was changed."
            )
            self.control.SetFocus()
            return
        # This computer's own recent files, session, window and startup folder
        # stay: the file never carries them, so a restore must not reset them.
        for name in LOCAL_SETTINGS:
            setattr(settings, name, copy.deepcopy(getattr(self.app.settings, name)))
        self.app.settings = settings
        self.app._queue_settings_save()
        self.app.reapply_settings()
        self.app.rebuild_all_menus()
        self._announce(f"Settings restored from {source.name}. {report.summary()}")
        self.control.SetFocus()

    # -- the family's settings (File menu) ------------------------------ #
    #
    # Not the .qsf above: one zip with every QUILL app's settings, the file
    # QuillVille's Tools menu and QUILL's File menu make, for moving to a new
    # computer. The work is quill.ui.family_backup_commands, shared with QUILL.

    def cmd_backup_family_settings(self) -> object:
        """File > Back Up Family Settings: every QUILL app's settings in one zip."""
        from quill.ui.family_backup_commands import back_up_family_settings

        result = back_up_family_settings(
            self, announce=self._announce, show_modal=self._show_lite_modal
        )
        self.control.SetFocus()
        return result

    def cmd_restore_family_settings(self) -> object:
        """File > Restore Family Settings: asks, then ready for the next launch."""
        from quill.ui.family_backup_commands import restore_family_settings

        pending = restore_family_settings(
            self, app_key="quilllite", app_name="QUILL Lite", show_modal=self._show_lite_modal
        )
        self.control.SetFocus()
        return pending

    # ------------------------------------------------------------------ #

    def _show_lite_modal(self, dialog: wx.Dialog, label: str) -> int:
        """The hardened modal path, reached the way the rest of QUILL Lite does."""
        from quill.ui.dialog_contract import show_modal_dialog

        return int(show_modal_dialog(dialog, label))
