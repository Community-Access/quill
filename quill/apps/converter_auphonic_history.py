"""Quill Converter's Auphonic Production History and Auphonic Account commands.

Post-MVP (``docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md``,
section 14), the base class of :class:`~quill.apps.converter_auphonic.ConverterAuphonicMixin`
so the Converter window's own module does not grow:

* **Convert > Auphonic Production History** (Ctrl+Alt+H) lists every
  production sent, from a file on this computer. Refresh from Auphonic reads
  the account's recent productions; Download Again runs as an ordinary
  Converter job (progress, Stop with Ctrl+Enter, the Conversion Report);
  Open Folder and Remove from List are local.
* **Convert > Auphonic Account** (Ctrl+Alt+Shift+A) shows whether a token is
  stored and, on Check Account, the account, credits and plan; Sign In stores
  a token Auphonic accepted, Sign Out removes it.

Opening either window contacts nobody; every request is a button press, and
each goes through the shared client's one reviewed egress site. The token is
the family's one credential (``quill:publish:auphonic``), read and written by
:func:`quill.apps.converter_auphonic.load_token` and ``save_token``.
Unavailable in Safe Mode, like Process with Auphonic, and hidden with every
other Auphonic row until File > Preferences > Auphonic (beta) is checked.
"""

from __future__ import annotations

import logging
import os
import threading
from pathlib import Path
from typing import Any

import wx

from quill.apps import converter_auphonic_storage as storage

_SAFE_MODE = "Processing with Auphonic is unavailable in Safe Mode."
#: Said if an Auphonic command is reached while Auphonic (beta) is off.
BETA_OFF = "Auphonic is off. To use it, check Auphonic (beta) in File, Preferences (Ctrl+,)."
_TITLE = "Auphonic Production History"
_log = logging.getLogger(__name__)
#: The newest Refresh from Auphonic's number (touched only on the UI thread).
_refreshes = [0]


class ConverterAuphonicHistoryMixin:
    """Production History and the account view. Mixed into the Converter window."""

    def _auphonic_hidden(self) -> bool:
        """True, after saying how to turn it on, while Auphonic (beta) is off.

        Its rows are out of the menu bar then, so only something that kept hold
        of a command can get here; it is answered rather than opening a window.
        """
        if getattr(getattr(self, "_settings", None), "auphonic_beta", False):
            return False
        self._announce(BETA_OFF)
        return True

    # -- Production History ----------------------------------------------------------

    def show_auphonic_history(self) -> None:
        """Convert > Auphonic Production History (Ctrl+Alt+H): read locally."""
        from quill.core.publish.auphonic_history import history_path, load_history, remove_entry
        from quill.ui.converter_auphonic_history_dialog import ask_history

        if self._auphonic_hidden():
            return
        if getattr(self, "_safe_mode", False):
            self._show_message_box(_SAFE_MODE, _TITLE)
            return
        store = history_path()

        def remove(entry: Any) -> None:
            remove_entry(store, entry.uuid)

        dest = self._history_dest()
        # Where a production found only in the account would be saved: the
        # person's own choice (it has no file here to be saved beside).
        place = storage.place_for(getattr(self, "_settings", None))
        chosen = ask_history(
            self,
            load_history(store),
            refresh=lambda deliver: start_history_refresh(store, dest, deliver, place=place),
            open_folder=open_results_folder,
            remove=remove,
            load_older=lambda offset, deliver: start_load_older(
                store, dest, offset, deliver, place=place
            ),
            report=lambda entry, deliver: start_report(store, entry, deliver),
            list_files=start_file_list,
            save_file=start_file_save,
        )
        if chosen is not None:
            self._download_again(chosen)

    def _history_dest(self) -> Path:
        """Where a production found only in the account would save its results."""
        try:
            return self._destination()
        except (IndexError, AttributeError):  # an empty queue has no source folder
            return Path.home() / "Downloads" / "Converted"

    def _download_again(self, entry: Any) -> None:
        from quill.apps.converter_auphonic import load_token

        if self._busy:
            self._announce("A job is already running.")
            return
        token = load_token()
        if not token:
            self._show_message_box(
                "Downloading needs your Auphonic API token, and none is stored. Sign in "
                "with Convert > Auphonic Account (Ctrl+Alt+Shift+A), then try again.",
                _TITLE,
            )
            return
        record = entry.as_pending()
        self._auphonic_run(
            token,
            lambda runner: runner.resume([record]),
            f"Downloading {entry.title} again from Auphonic",
            storage.fetched_folder(getattr(self, "_settings", None), [entry.out_dir]),
            door="Convert > Auphonic Production History can try again",
        )

    # -- the account ------------------------------------------------------------------

    def show_auphonic_account(self) -> None:
        """Convert > Auphonic Account (Ctrl+Alt+Shift+A): nothing is asked until a button."""
        from quill.apps.converter_auphonic import load_token, save_token
        from quill.ui.converter_auphonic_history_dialog import ACCOUNT_TITLE, show_account

        if self._auphonic_hidden():
            return
        if getattr(self, "_safe_mode", False):
            self._show_message_box(_SAFE_MODE, ACCOUNT_TITLE)
            return
        show_account(
            self,
            stored_token=load_token,
            check=start_account_details,
            save=save_token,
            forget=forget_token,
        )


# -- wx-free helpers (module level so tests can replace them) ----------------------------


def start_history_refresh(store: Path, dest: Path, deliver: Any, *, place: Any = None) -> None:
    """Read the account's productions off the UI thread; ``deliver(entries, words)`` on it.

    Only the network read runs on the worker. The merge and the write happen
    on the UI thread when the answer arrives, against the history file as it
    is *then*, so a Remove from List made while Auphonic was answering is
    never written back over.
    """
    from quill.apps.converter_auphonic import load_token

    token = load_token()
    if not token:
        deliver(
            None,
            "Refreshing needs your Auphonic API token, and none is stored. Sign in with "
            "Convert > Auphonic Account first.",
        )
        return

    _refreshes[0] += 1
    generation = _refreshes[0]

    def arrived(remote: list[Any]) -> None:
        if generation != _refreshes[0]:
            # A newer Refresh (perhaps from a window opened again since) has
            # been asked for; this older list must not overwrite what it brings.
            return
        try:
            entries, words = merge_into_history(store, dest, remote, place=place)
        except OSError as error:
            deliver(None, f"Auphonic answered, but the history could not be saved: {error}")
            return
        deliver(entries, words, len(remote))

    def worker() -> None:
        from quill.core.publish.auphonic_account import list_productions
        from quill.core.publish.auphonic_run import said

        try:
            remote = list_productions(token)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            wx.CallAfter(deliver, None, f"Could not refresh from Auphonic: {said(error)}")
            return
        wx.CallAfter(arrived, list(remote))

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-history").start()


def start_load_older(
    store: Path, dest: Path, offset: int, deliver: Any, *, place: Any = None
) -> None:
    """Read the next page of the account's productions (the ones after *offset*).

    ``deliver(entries, words, got)`` runs on the UI thread. Like a Refresh, only
    the read is off-thread; the merge happens against the file as it is then.
    """
    from quill.apps.converter_auphonic import load_token

    token = load_token()
    if not token:
        deliver(
            None, "Loading older productions needs your Auphonic API token, and none is stored."
        )
        return

    def worker() -> None:
        from quill.core.publish.auphonic_account import list_productions
        from quill.core.publish.auphonic_run import said

        try:
            remote = list_productions(token, offset=offset)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            wx.CallAfter(deliver, None, f"Could not load older productions: {said(error)}")
            return
        wx.CallAfter(arrived, list(remote))

    def arrived(remote: list[Any]) -> None:
        from quill.core.publish.auphonic_history import load_history, merge_remote, save_history

        try:
            entries = load_history(store)
            _updated, added = merge_remote(entries, list(remote), dest, place)
            if added or _updated:
                save_history(store, entries)
        except OSError as error:
            deliver(None, f"Auphonic answered, but the history could not be saved: {error}")
            return
        if not remote:
            deliver(entries, "There are no older productions.", 0)
            return
        noun = "production" if added == 1 else "productions"
        deliver(
            entries, f"Loaded {len(remote)} older: {added} {noun} added to the list.", len(remote)
        )

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-older").start()


def start_report(store: Path, entry: Any, deliver: Any) -> None:
    """Read one production's report; ``deliver(uuid, lines | None, words)`` on the UI thread.

    A finished or failed production's report is kept with its history entry;
    one still processing is shown but not kept, since it would soon be stale.
    """
    from quill.apps.converter_auphonic import load_token

    token = load_token()
    if not token:
        deliver(entry.uuid, None, "The report needs your Auphonic API token, and none is stored.")
        return

    def worker() -> None:
        from quill.core.publish.auphonic_report import fetch_report
        from quill.core.publish.auphonic_run import said

        try:
            report = fetch_report(token, entry.uuid)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            wx.CallAfter(deliver, entry.uuid, None, f"Could not read the report: {said(error)}")
            return
        wx.CallAfter(arrived, report)

    def arrived(report: Any) -> None:
        from quill.core.publish.auphonic_history import save_report

        lines = report.lines()
        if report.status in (2, 3):
            try:
                save_report(store, entry.uuid, lines)
            except OSError:
                pass  # shown now, just not kept
        deliver(entry.uuid, lines, "")

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-report").start()


def start_file_list(entry: Any, deliver: Any) -> None:
    """Read which files a production holds; ``deliver(choices | None, words)`` on the UI thread."""
    from quill.apps.converter_auphonic import load_token

    token = load_token()
    if not token:
        deliver(None, "Downloading a file needs your Auphonic API token, and none is stored.")
        return

    def worker() -> None:
        from quill.core.publish import auphonic
        from quill.core.publish.auphonic_report import output_choices
        from quill.core.publish.auphonic_run import said

        try:
            status = auphonic.production_status(token, entry.uuid)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            wx.CallAfter(deliver, None, f"Could not ask Auphonic: {said(error)}")
            return
        choices = output_choices(status.output_files) if status.done else []
        if not choices:
            words = (
                "Auphonic has no files for this production yet."
                if not status.done
                else "Auphonic holds no files for this production."
            )
            wx.CallAfter(deliver, None, words)
            return
        wx.CallAfter(deliver, choices, "")

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-files").start()


def start_file_save(choice: Any, target: Path, deliver: Any) -> None:
    """Download one file to *target* (numbered when taken); ``deliver(path | None, words)``."""
    from quill.apps.converter_auphonic import load_token

    token = load_token()
    if not token:
        deliver(None, "Downloading a file needs your Auphonic API token, and none is stored.")
        return

    def worker() -> None:
        from quill.core.publish.auphonic_report import download_one
        from quill.core.publish.auphonic_run import said

        try:
            path = download_one(token, choice, target)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            wx.CallAfter(deliver, None, f"Could not download {choice.filename}: {said(error)}")
            return
        wx.CallAfter(deliver, path, "")

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-file").start()


def merge_into_history(
    store: Path, dest: Path, remote: list[Any], *, place: Any = None
) -> tuple[list[Any], str]:
    """Merge the account's productions into the history file; returns it and words."""
    from quill.core.publish.auphonic_history import load_history, merge_remote, save_history

    entries = load_history(store)
    updated, added = merge_remote(entries, list(remote), dest, place)
    if updated or added:
        save_history(store, entries)
    found = f"{len(remote)} recent production{'s' if len(remote) != 1 else ''}"
    return entries, f"Auphonic listed {found}: {updated} brought up to date, {added} added."


def open_results_folder(entry: Any) -> str:
    """Open *entry*'s results folder; ``""``, or why it could not."""
    folder = Path(entry.out_dir) if entry.out_dir else None
    if folder is None or not folder.is_dir():
        return "That folder does not exist yet: nothing has been saved there, or it was moved."
    try:
        os.startfile(str(folder))  # type: ignore[attr-defined]  # Windows only
    except (AttributeError, OSError) as error:
        return f"Could not open the folder: {error}"
    return ""


def account_details(token: str) -> Any:
    """The account view's one request (``user.json``). Never uploads anything."""
    from quill.core.publish.auphonic_account import account_details as fetch

    return fetch(token)


def start_account_details(token: str, deliver: Any) -> None:
    """Run :func:`account_details` off the UI thread; ``deliver(info, error)`` on it."""

    def worker() -> None:
        from quill.core.publish.auphonic_run import said

        try:
            info = account_details(token)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            wx.CallAfter(deliver, None, said(error))
            return
        wx.CallAfter(deliver, info, "")

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-account").start()


def forget_token() -> bool:
    """Sign Out: remove the family's stored Auphonic token (never anything else).

    ``True`` only when no token is stored afterwards. ``delete_generic_credential``
    returns ``False`` both when CredDeleteW failed and when there was nothing
    to delete, and raises off Windows or for a bad target, so the answer is
    checked against what is still stored rather than trusted on its own.
    """
    from quill.apps.converter_auphonic import load_token

    try:
        from quill.core.publish.auphonic import CREDENTIAL_TARGET
        from quill.platform.windows.credential_manager import delete_generic_credential

        deleted = bool(delete_generic_credential(CREDENTIAL_TARGET))
    except Exception:  # noqa: BLE001 - no credential store here; reported as False
        _log.warning("Could not remove the Auphonic token from the credential manager")
        return False
    if deleted:
        return True
    if load_token():
        _log.warning("The credential manager kept the Auphonic token after a delete")
        return False
    return True  # there was nothing stored to remove
