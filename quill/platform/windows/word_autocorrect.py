"""Ask Microsoft Word for its AutoCorrect list (the importer's adapter).

Word keeps AutoCorrect in an undocumented ``.acl`` file, so nothing reads that
file. Word's own automation interface says what is in the list
(``Application.AutoCorrect.Entries``: ``Name``, ``Value``, ``RichText``), and
this adapter asks it, implementing
:class:`quill.core.expansion.importers.autocorrect.AutoCorrectSource`.

A Word that is already running is asked and left running; one this started is
closed again without saving anything. Nothing is written, nothing leaves the
computer. Run it off the UI thread: starting Word can take seconds. COM is
initialised for the calling thread here, because a worker thread has none.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from quill.core.expansion.importers.autocorrect import (
    AutoCorrectItem,
    AutoCorrectUnavailableError,
)

__all__ = ["WordAutoCorrect"]


class WordAutoCorrect:
    """Every AutoCorrect entry Word reports."""

    def autocorrect_entries(self) -> Iterator[AutoCorrectItem]:
        return iter(self._read())

    def _read(self) -> list[AutoCorrectItem]:
        try:
            import pythoncom
            import win32com.client
        except ImportError as exc:
            raise AutoCorrectUnavailableError(
                "Importing from Word needs Windows with Microsoft Word installed."
            ) from exc
        pythoncom.CoInitialize()
        word: Any = None
        started = False
        try:
            try:
                word = win32com.client.GetActiveObject("Word.Application")
            except Exception:  # noqa: BLE001 - Word is not running: start it
                try:
                    word = win32com.client.DispatchEx("Word.Application")
                    started = True
                except Exception as exc:  # noqa: BLE001 - not installed, or refused
                    raise AutoCorrectUnavailableError(
                        "Microsoft Word could not be started, so its AutoCorrect list "
                        "could not be read. Nothing was imported."
                    ) from exc
            try:
                entries = word.AutoCorrect.Entries
                found: list[AutoCorrectItem] = []
                for index in range(1, int(entries.Count) + 1):
                    item = entries.Item(index)
                    found.append(
                        AutoCorrectItem(
                            name=str(item.Name),
                            value=str(item.Value),
                            rich_text=bool(item.RichText),
                        )
                    )
                return found
            except AutoCorrectUnavailableError:
                raise
            except Exception as exc:  # noqa: BLE001 - Word refused the question
                raise AutoCorrectUnavailableError(
                    "Microsoft Word did not give its AutoCorrect list. Nothing was imported."
                ) from exc
        finally:
            if started and word is not None:
                try:
                    word.Quit(0)  # wdDoNotSaveChanges
                except Exception:  # noqa: BLE001 - it closes with the process anyway
                    pass
            pythoncom.CoUninitialize()
