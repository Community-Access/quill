"""Explicit local system voice recap export; staging and no overwrite."""

from __future__ import annotations

import os
import tempfile
import wave
from collections.abc import Callable
from pathlib import Path
from threading import Event, Lock

from quill.core.read_aloud import synthesize_to_file_with_sapi5


class StagedRecap:
    """One validated private WAV; only an explicit caller can publish it."""

    def __init__(self, folder: tempfile.TemporaryDirectory[str], destination: Path) -> None:
        self._folder = folder
        self._destination = destination
        self._staged = Path(folder.name) / "recap.wav"
        self._used = False

    def publish(self) -> None:
        if self._used:
            raise RuntimeError("This local recap is no longer available.")
        self._used = True
        try:
            os.link(self._staged, self._destination)  # exclusive publication, never overwrites
        finally:
            self.close()

    def close(self) -> None:
        self._used = True
        self._folder.cleanup()


def stage_recap_wav(
    text: str,
    destination: Path,
    *,
    voice: str,
    synthesize: Callable[..., None] = synthesize_to_file_with_sapi5,
) -> StagedRecap:
    """Synthesize and validate privately; the destination is not created here."""
    if not text.strip() or destination.suffix.casefold() != ".wav":
        raise ValueError("Choose a WAV file for a nonempty recap.")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Choose a new WAV filename.")
    if not destination.parent.is_dir():
        raise FileNotFoundError("Choose an existing destination folder.")
    folder = tempfile.TemporaryDirectory(prefix=".quill-recap-", dir=destination.parent)
    stage = StagedRecap(folder, destination)
    try:
        staged = Path(folder.name) / "recap.wav"
        synthesize(text, staged, voice=voice)
        with wave.open(str(staged), "rb") as stream:
            if stream.getnframes() <= 0 or not stream.readframes(1):
                raise ValueError("The local voice produced no audio.")
    except BaseException:
        stage.close()
        raise
    return stage


def save_recap_wav(
    text: str,
    destination: Path,
    *,
    voice: str,
    synthesize: Callable[..., None] = synthesize_to_file_with_sapi5,
) -> None:
    """Existing synchronous explicit export; no change in overwrite behavior."""
    stage_recap_wav(text, destination, voice=voice, synthesize=synthesize).publish()


class RecapHandoff:
    """Transfer one private stage from worker to owner; never publish on the worker.

    Cancellation during synthesis cannot stop an installed engine already at
    work. Its stage is discarded when it returns; a queued stage is discarded
    immediately on cancellation.
    """

    def __init__(self) -> None:
        self.cancelled = Event()
        self.worker_done = Event()
        self._lock = Lock()
        self._stage: StagedRecap | None = None
        self._offered = False

    def offer(self, stage: StagedRecap) -> None:
        with self._lock:
            accepted = not self.cancelled.is_set() and not self._offered
            if accepted:
                self._stage = stage
                self._offered = True
        if not accepted:
            self._discard(stage)

    def take(self) -> StagedRecap | None:
        with self._lock:
            if self.cancelled.is_set():
                return None
            stage, self._stage = self._stage, None
            return stage

    def cancel(self) -> None:
        with self._lock:
            self.cancelled.set()
            stage, self._stage = self._stage, None
        if stage is not None:
            self._discard(stage)

    def _discard(self, stage: StagedRecap) -> None:
        try:
            stage.close()
        except OSError:
            # A temporarily locked file may be removable at UI retirement.
            # Retain only our private stage for a cleanup retry, never allow
            # a canceled job to take or publish it.
            with self._lock:
                if self.cancelled.is_set() and self._stage is None:
                    self._stage = stage
            raise
