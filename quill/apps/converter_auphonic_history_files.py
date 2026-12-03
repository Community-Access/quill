"""User-initiated workers for the production-history file picker and pagination."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import wx


def _later(callback: Any, *args: Any) -> None:
    call_after = getattr(wx, "CallAfter", None)
    if callable(call_after):
        call_after(callback, *args)
    else:
        callback(*args)


def start_files(entry: Any, deliver: Any) -> None:
    """Fetch one production's actual output files, only after Check Files."""
    from quill.apps.converter_auphonic import load_token
    from quill.core.publish.auphonic import AuphonicError, _check_uuid

    token = load_token()
    if not token:
        deliver(None, "Sign in to Auphonic before listing production files.")
        return
    try:
        uuid = _check_uuid(entry.uuid)
    except (AuphonicError, AttributeError, TypeError):
        deliver(None, "The Auphonic production identifier is invalid.")
        return

    def worker() -> None:
        from quill.core.publish.auphonic import production_status
        from quill.core.publish.auphonic_run import said

        try:
            status = production_status(token, uuid)
        except Exception as error:  # noqa: BLE001
            _later(deliver, None, f"Could not list production files: {said(error)}")
            return
        _later(deliver, status, "")

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-files").start()


def start_page(store: Path, dest: Path, offset: int, deliver: Any) -> None:
    """Read exactly one requested group of 100; failed requests do not advance it."""
    from quill.apps.converter_auphonic import load_token

    token = load_token()
    if not token:
        deliver(None, "Sign in to Auphonic before loading productions.", False)
        return
    from quill.apps.converter_auphonic_history import _refreshes

    _refreshes[0] += 1
    generation = _refreshes[0]

    def arrived(remote: list[Any]) -> None:
        from quill.apps.converter_auphonic_history import merge_into_history
        from quill.core.publish.auphonic_run import said

        if generation != _refreshes[0]:
            return
        try:
            entries, words = merge_into_history(store, dest, remote)
        except Exception as error:  # noqa: BLE001
            deliver(None, f"The history could not be saved: {said(error)}", False)
            return
        deliver(entries, words, len(remote) == 100)

    def worker() -> None:
        from quill.core.publish.auphonic_account import list_productions
        from quill.core.publish.auphonic_run import said

        try:
            remote = list_productions(token, limit=100, offset=offset)
        except Exception as error:  # noqa: BLE001
            _later(deliver, None, f"Could not load productions: {said(error)}", False)
            return
        _later(arrived, list(remote))

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-page").start()


def start_download(
    entry: Any,
    status: Any,
    indices: list[int],
    cancel: threading.Event,
    progress: Any,
    deliver: Any,
) -> None:
    """Download only the chosen outputs, preserving partial successes on disk."""
    from quill.apps.converter_auphonic import load_token
    from quill.core.publish.auphonic_history_download import DownloadResult

    token = load_token()
    if not token or not entry.out_dir:
        deliver(DownloadResult(error="Sign in and choose a production with a results folder."))
        return
    uuid = entry.uuid
    folder = Path(entry.out_dir)

    def arrived(result: Any) -> None:
        from quill.core.publish.auphonic_history import (
            history_path,
            load_history,
            record_outcome,
        )
        from quill.core.publish.auphonic_run import said

        if result.files:
            try:
                store = history_path()
                current = next((e for e in load_history(store) if e.uuid == uuid), None)
                if current is not None:
                    record_outcome(
                        store,
                        uuid,
                        current.state,
                        f"{len(result.files)} history file(s) saved.",
                        result.files,
                    )
            except Exception as error:  # noqa: BLE001
                result.error += f" Files saved, but history could not be updated: {said(error)}"
        deliver(result)

    def worker() -> None:
        from quill.core.publish.auphonic_history_download import download_files

        result = download_files(
            token,
            status,
            indices,
            folder,
            is_cancelled=cancel.is_set,
            progress=lambda words: _later(progress, words),
        )
        _later(arrived, result)

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-download").start()
