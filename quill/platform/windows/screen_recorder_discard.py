"""Release a demonstration's writers before removing its working files."""

from __future__ import annotations

import logging
import shutil
import time
from collections.abc import Callable, Iterable
from functools import partial
from pathlib import Path
from typing import Any

from quill.core.demo_recording import DemoRecordingError

logger = logging.getLogger(__name__)


def _attempt(action: Callable[[], object], description: str) -> bool:
    try:
        action()
    except Exception:  # noqa: BLE001 - one failed release must not prevent the others
        logger.exception("Discard: %s failed", description)
        return False
    return True


def _stop_process(process: Any, name: str) -> bool:
    _attempt(process.kill, f"stop {name} capture")
    _attempt(lambda: process.stop(timeout=2), f"wait for {name} capture")
    try:
        return not process.running
    except Exception:  # noqa: BLE001 - unconfirmed exit leaves the files in place
        logger.exception("Discard: could not confirm %s capture stopped", name)
        return False


def discard_work(work: Path, screen: Any, camera: Any, sources: Iterable[Any], faces: Any) -> None:
    pending = [
        name
        for name, process in (("screen", screen), ("camera", camera))
        if process is not None and not _stop_process(process, name)
    ]
    end = time.time()
    for source in sources:
        ended = _attempt(partial(source.end_segment, end), f"finish {source.label}")
        closed = _attempt(source.close, f"release {source.label}")
        if not ended or not closed:
            pending.append(source.label)
    if faces is not None and not _attempt(faces.stop, "stop face watching"):
        pending.append("face watcher")
    if pending:
        raise DemoRecordingError(
            "Cleanup could not be confirmed for "
            + ", ".join(pending)
            + ". The recording files were left in place."
        )

    try:
        shutil.rmtree(work)
    except FileNotFoundError:
        # Python 3.13+ ignores missing descendants, so this means no root.
        return
    except OSError as error:
        logger.exception("Discard: could not remove the recording's working files")
        raise DemoRecordingError(
            "Could not remove the recording files. Some files may remain."
        ) from error
