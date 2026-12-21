"""Two safety checks around Quill Converter's Auphonic runs (#2200, N2 and row 51).

Both guard something that costs a person: credit spent on a production whose
result cannot be saved, and a production that silently drops out of Work
Waiting and History. wx-free; the run's own module (:mod:`auphonic_run`) calls
these, and the Converter turns the warning into one announcement.
"""

from __future__ import annotations

import logging
import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

_log = logging.getLogger(__name__)

RECORD_WARNING = (
    "The production continues, but it will not be listed in Work Waiting or History "
    "if the app closes, because its record could not be saved."
)


def folder_problem(folder: Path) -> str:
    """One plain sentence if results cannot be saved in *folder*, else ``""``.

    Creates the folder when it is missing (the download would have) and proves it
    is writable with a throwaway file that is removed at once, so nothing is left
    behind. Called before anything is uploaded: a bad folder found afterwards is
    found after credit is spent.
    """
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        return f"The finished-files folder {folder} cannot be created."
    if not folder.is_dir():
        return f"The finished-files location {folder} is not a folder."
    probe = ""
    try:
        handle, probe = tempfile.mkstemp(prefix=".quill-write-test-", dir=folder)
        os.close(handle)
    except OSError:
        return f"The finished-files folder {folder} cannot be written to."
    finally:
        if probe:
            try:
                os.unlink(probe)
            except OSError:
                _log.warning("Could not remove the folder write test file")
    return ""


def refusal(problem: str) -> str:
    """The words for a refused run: what is wrong, and that nothing happened."""
    return f"{problem} Nothing was uploaded or started, and no credit was used."


@dataclass(slots=True)
class RecordWatch:
    """Says once per run that a pending or history record could not be saved."""

    on_warning: Callable[[str], None] | None = None
    said: bool = False

    def reset(self) -> None:
        self.said = False

    def failed(self, error: BaseException) -> None:
        """Log the error's type only (no paths), and warn the first time."""
        _log.warning("An Auphonic record could not be saved: %s", type(error).__name__)
        if self.said:
            return
        self.said = True
        if self.on_warning is not None:
            self.on_warning(RECORD_WARNING)
