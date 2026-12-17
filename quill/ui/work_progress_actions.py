"""Progress row values and commands shared by the modeless Progress frame."""

from __future__ import annotations

import os
from typing import Any

from quill.core.work_progress import (
    DONE,
    FAILED,
    KIND_TRANSCRIPTION,
    QUEUED,
    RUNNING,
    WorkItem,
    detail_lines,
    duration_words,
)
from quill.ui.work_progress_sources import WorkSource, say


def _missing_transcript(item: WorkItem) -> str:
    if item.progress.output_path:
        return "That transcript is no longer available."
    return "This recording has no saved transcript. Check Details."


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def process_running(pid: int) -> bool:
    """Whether process *pid* is still alive (``True`` when it cannot be told)."""
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.windll.kernel32  # type: ignore[attr-defined]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def _row(item: WorkItem) -> tuple[str, ...]:
    """The row cells, each saying what it is: "3 minutes taken", "about 6 minutes left"."""
    progress = item.progress
    state = (
        item.step_words()
        if item.state == RUNNING and progress.step and not item.pause
        else item.state_words
    )
    percent = (
        ""
        if progress.percent is None or item.state not in {RUNNING, DONE}
        else f"{int(progress.percent)}%"
    )
    elapsed = (
        f"{duration_words(progress.elapsed_seconds)} taken" if progress.elapsed_seconds else ""
    )
    left = (
        f"about {duration_words(progress.remaining_seconds)} left"
        if item.state == RUNNING and not item.pause and progress.remaining_seconds is not None
        else ""
    )
    return (
        f"{item.kind_word.capitalize()}: {item.title}",
        state,
        percent,
        elapsed,
        left,
        progress.engine,
        progress.model,
        progress.language,
    )


def settings_command(host: Any) -> Any:
    """Use the host's existing dialog, including its normal modal and focus handling."""
    for name in (
        "edit_dictation_settings",
        "cmd_dictation_settings",
        "open_preferences",
        "cmd_cloud_transcription_setup",
    ):
        action = getattr(host, name, None)
        if callable(action):
            return action
    return None


class ProgressActions:
    """Button and list handlers. The frame owns the controls and the current selection."""

    def _pause(self) -> None:
        item = self.selected()
        if item is not None:
            self.focus_list()
            message = self._source().toggle_pause(item)
            self.refresh()
            say(self._host, message)

    def _settings(self) -> None:
        action = settings_command(self._host)
        cloud = getattr(self._host, "cmd_cloud_transcription_setup", None)
        if not callable(cloud):
            if action:
                action()
            return
        if action != cloud:
            import wx

            with wx.SingleChoiceDialog(
                self,
                "Which settings do you want to open?",
                "Progress Settings",
                ["App settings", "Set Up Cloud Transcription"],
            ) as picker:
                picker.SetHelpText(
                    "Choose App settings for this app's preferences, or Set Up Cloud "
                    "Transcription to connect your own transcription account."
                )
                from quill.ui.dialog_contract import show_modal_dialog

                modal = getattr(self._host, "_show_modal_dialog", None) or show_modal_dialog
                if modal(picker, "Progress Settings") != wx.ID_OK:
                    return
                choice = picker.GetSelection()
            if choice == 0:
                action()
                return
            if choice != 1:
                return
        cloud(parent=self)

    def _stop(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(item, self._source().stop(item))

    def _retry(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(item, self._source().retry(item))

    def _forget(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(item, self._source().forget(item))

    def _move(self, offset: int) -> None:
        item = self.selected()
        if item is None:
            return
        direction = "up" if offset < 0 else "down"
        self.focus_list()
        if not self._source().move(item, offset):
            say(self._host, f"{item.title} cannot move {direction}.")
            return
        self.select(item.id)  # the moved row, where it now is, keeps the focus
        waiting = [entry.id for entry in self._items if entry.state == QUEUED]
        place = waiting.index(item.id) + 1 if item.id in waiting else 0
        where = f"; {_ordinal(place)} of {len(waiting)} waiting" if place else ""
        say(self._host, f"Moved {item.title} {direction}{where}.")

    def _open(self) -> None:
        item = self.selected()
        if item is None:
            return
        if WorkSource.result_path(item) is not None:
            said = self._source().open_result(item)
            if said:
                say(self._host, said)
            return
        if item.state in {QUEUED, RUNNING}:
            doing = item.step_words().lower() if item.state == RUNNING else "waiting"
            say(self._host, f"{item.title} is still {doing}; nothing to open yet.")
        elif item.state == FAILED:
            say(self._host, f"{item.title} did not finish, so there is nothing to open.")
        elif item.state == DONE and item.kind == KIND_TRANSCRIPTION:
            say(self._host, _missing_transcript(item))

    def _read(self) -> None:
        from quill.ui.transcript_reader_open import read_file

        item = self.selected()
        path = WorkSource.result_path(item) if item is not None else None
        if path is None:
            if item is not None and item.state == DONE and item.kind == KIND_TRANSCRIPTION:
                say(self._host, _missing_transcript(item))
            else:
                say(self._host, "Choose a finished transcript to read.")
            return
        read_file(self._host, path, parent=self)

    def _open_folder(self) -> None:
        item = self.selected()
        folder = WorkSource.folder(item) if item is not None else None
        if folder is None:
            return
        from quill.ui.persistence_reporting import open_folder_action

        open_folder_action(folder, announce=lambda text: say(self._host, text))()

    def _copy(self) -> None:
        item = self.selected()
        if item is None:
            return
        from quill.ui.say_commands import set_clipboard_text

        copied = set_clipboard_text("\n".join(detail_lines(item)))
        say(self._host, "Details copied." if copied else "The details could not be copied.")
