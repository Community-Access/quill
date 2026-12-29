"""Abbreviations > Libraries and Export Group as Library, in Quill Inkwell (IW-LIB).

The app half of :mod:`quill.core.expansion.libraries`:

* **Libraries...** (Ctrl+L) opens :class:`quill.ui.abbreviation_libraries_dialog.LibrariesDialog`.
* **Export Group as Library...** (Ctrl+Shift+L) asks which group, the
  library's name and version, and a folder, and writes the library there.
* **Watching.** Once a minute Inkwell asks the service what is due: a file or
  folder whose size or time changed, and a web address not checked in the
  last day. Those are read on a worker thread and applied here; an update is
  said with its counts ("Help desk replies updated to 1.4: 4 new, 1 changed,
  1 removed"), because nothing on screen changes that a screen reader would
  notice. A check that fails goes on the status line only, and the kept copy
  keeps working.
* **Matching.** :meth:`_with_subscriptions` joins the subscriptions to your
  library after your own entries, cached until either changes, so the hook
  never rebuilds it per keystroke.

Safe Mode loads the subscriptions you have, but checks no web address.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["LIBRARY_POLL_MS", "InkwellLibrariesMixin", "LibrariesHostAdapter"]

#: How often the files and the once-a-day web check are looked at.
LIBRARY_POLL_MS = 60_000


class LibrariesHostAdapter:
    """What the Libraries window needs, from the Inkwell frame (``LibrariesHost``)."""

    def __init__(self, frame: Any) -> None:
        self._frame = frame

    def libraries(self) -> Any:
        return self._frame.libraries()

    def user_library(self) -> Any:
        return self._frame._library

    def save_user_library(self) -> bool:
        from quill.core.abbreviations_store import save_abbreviation_library_or_reload

        frame = self._frame
        saved = save_abbreviation_library_or_reload(frame._library, frame._data_dir)
        frame._library_stamp = None
        frame._reload_list()
        frame._refresh_status()
        return saved

    def libraries_changed(self) -> None:
        self._frame.libraries_changed()

    def announce(self, message: str) -> None:
        self._frame._announce(message)

    def show_modal(self, dialog: Any, title: str) -> int:
        return int(self._frame._show_modal_dialog(dialog, title))

    def background(self, name: str, work: Any, done: Any) -> None:
        self._frame._task_manager.submit(
            name,
            lambda **_kw: work(),  # the manager passes keyword arguments the work does not take
            on_success=lambda _op, result: done(result),
            on_failure=lambda _op, error: done(error),
        )


class InkwellLibrariesMixin:
    """On ``QuillInkwellFrame``: the Libraries rows, the watching, and the joined library."""

    frame: Any
    _data_dir: Any
    _library: Any
    _safe_mode: bool

    # -- the service -------------------------------------------------------------

    def libraries(self) -> Any:
        service = getattr(self, "_library_service", None)
        if service is None:
            from quill.core.expansion.libraries.service import LibraryService

            service = LibraryService(self._data_dir, safe_mode=self._safe_mode)
            try:
                service.load()
            except Exception:  # noqa: BLE001 - a bad subscription file never stops typing
                pass
            self._library_service = service
            from quill.core.expansion.libraries.service import set_active

            set_active(service)  # the edit window names a clash with a subscription
        return service

    def _start_libraries(self) -> None:
        """Load the subscriptions and, when there are any, start watching them."""
        self.libraries()
        # A timer outliving its window would fire into nothing: stop it with the window.
        self.frame.Bind(wx.EVT_WINDOW_DESTROY, self._stop_library_timer)
        self._watch_libraries()

    def _watch_libraries(self) -> None:
        """Look once a minute (and once now) -- only while something is subscribed."""
        service = getattr(self, "_library_service", None)
        wanted = bool(service is not None and service.subscriptions)
        timer = getattr(self, "_library_timer", None)
        if wanted and timer is None:
            timer = wx.Timer(self.frame)
            self.frame.Bind(wx.EVT_TIMER, lambda _e: self._poll_libraries(), timer)
            timer.Start(LIBRARY_POLL_MS)
            self._library_timer = timer
            wx.CallAfter(self._poll_libraries)
        elif not wanted and timer is not None:
            timer.Stop()
            self._library_timer = None

    def _stop_library_timer(self, event: Any) -> None:
        if event.GetEventObject() is self.frame:
            timer = getattr(self, "_library_timer", None)
            if timer is not None:
                timer.Stop()
            self._library_timer = None
        event.Skip()

    def _with_subscriptions(self, user: Any) -> Any:
        """*user* followed by every subscription, rebuilt only when either changed."""
        service = getattr(self, "_library_service", None)
        if service is None or not service.subscriptions:
            return user
        key = (id(user), len(user.abbreviations), service.revision)
        cached = getattr(self, "_library_join", None)
        if cached is not None and cached[0] == key:
            return cached[1]
        joined = service.layered(user)
        self._library_join = (key, joined)
        return joined

    def libraries_changed(self) -> None:
        """Forget the joined library, so the next match sees what changed."""
        self._library_join = None
        self._watch_libraries()

    # -- commands ----------------------------------------------------------------

    def _install_libraries(self, menu: Any) -> None:
        """The Libraries rows in *menu*, then a separator, and the watching started."""
        self._append_library_rows(menu)
        menu.AppendSeparator()
        self._start_libraries()

    def _append_library_rows(self, menu: Any) -> None:
        self._libraries_id, self._export_library_id = wx.NewIdRef(), wx.NewIdRef()
        menu.Append(self._libraries_id, "&Libraries...\tCtrl+L")
        menu.Append(self._export_library_id, "Export Group as Li&brary...\tCtrl+Shift+L")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_libraries(), id=self._libraries_id)
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.export_group_as_library(), id=self._export_library_id
        )
        self._keep_menu_ids(self._libraries_id, self._export_library_id)  # type: ignore[attr-defined]

    def open_libraries(self) -> None:
        from quill.ui.abbreviation_libraries_dialog import TITLE, LibrariesDialog

        host = LibrariesHostAdapter(self)
        window = LibrariesDialog(self.frame, host)
        try:
            host.show_modal(window.dialog, TITLE)
        finally:
            window.close()
        self.libraries_changed()

    def export_group_as_library(self) -> None:
        """Ask which group, its name and version and a folder; write the library."""
        from quill.core.expansion.libraries.manifest import LibraryRefusedError
        from quill.core.expansion.libraries.publish import (
            export_group,
            exportable_groups,
            folder_name,
            next_version,
            published_version,
        )
        from quill.ui.cancel_prompts import ask_text

        host = LibrariesHostAdapter(self)
        groups = exportable_groups(self._library)
        if not groups:
            host.announce(
                "There is no group to export. Give abbreviations a category in Manage "
                "Abbreviations, and that category is a group."
            )
            return
        chooser = wx.SingleChoiceDialog(
            self.frame, "Group to export:", "Export Group as Library", groups
        )
        try:
            if host.show_modal(chooser, "Export Group as Library") != wx.ID_OK:
                return
            group = groups[chooser.GetSelection()]
        finally:
            chooser.Destroy()
        name = ask_text(
            self.frame, "Library Name", "Library name:", value=group, show_modal=host.show_modal
        )
        if not name:
            return
        picker = wx.DirDialog(self.frame, "Folder to Export the Library Into")
        try:
            if host.show_modal(picker, "Folder to Export the Library Into") != wx.ID_OK:
                return
            from pathlib import Path

            parent = Path(picker.GetPath())
        finally:
            picker.Destroy()
        before = published_version(parent / folder_name(name))
        version = ask_text(
            self.frame,
            "Library Version",
            "Version (raise it to update everybody subscribed):",
            value=next_version(before) if before else "1.0.0",
            show_modal=host.show_modal,
        )
        if not version:
            return
        try:
            folder = export_group(self._library, group, parent, name=name, version=version)
        except LibraryRefusedError as error:
            host.announce(str(error.args[0]))
            return
        except OSError:
            host.announce("The library could not be written to that folder.")
            return
        host.announce(
            f"Exported {group} as {name} {version}, in {folder}. Anybody who subscribes "
            "to that folder, or to its library file, gets it."
        )

    # -- watching ----------------------------------------------------------------

    def _poll_libraries(self) -> None:
        if getattr(self, "_library_reading", False) or getattr(self, "_library_timer", 1) is None:
            return
        service = self.libraries()
        due = service.due_for_check()
        if not due:
            return
        self._library_reading = True

        def work() -> list[tuple[str, Any]]:
            results: list[tuple[str, Any]] = []
            for sub in due:
                try:
                    results.append((sub.id, service.read_existing(sub)))
                except Exception as error:  # noqa: BLE001 - one bad library never stops the rest
                    results.append((sub.id, error))
            return results

        try:
            LibrariesHostAdapter(self).background(
                "inkwell-library-poll", work, self._apply_library_reads
            )
        except RuntimeError:  # the task manager has shut down: Inkwell is closing
            self._library_reading = False

    def _apply_library_reads(self, results: Any) -> None:
        self._library_reading = False
        if isinstance(results, BaseException):
            return
        service = self.libraries()
        for sub_id, read in results:
            if isinstance(read, BaseException):
                reason = str(read.args[0]) if read.args else "it could not be read."
                self._set_status(service.failed(sub_id, reason).sentence)  # type: ignore[attr-defined]
                continue
            content, stamp = read
            outcome = service.apply(sub_id, content, stamp, self._library)
            if outcome.status in ("updated", "waiting"):
                self._announce(outcome.sentence)  # type: ignore[attr-defined]
        self.libraries_changed()
