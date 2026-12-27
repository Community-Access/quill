"""Explicit local system voice recap export; staging and no overwrite."""

from __future__ import annotations

import os
import tempfile
import wave
from collections.abc import Callable
from pathlib import Path

from quill.core.read_aloud import synthesize_to_file_with_sapi5


def save_recap_wav(
    text: str,
    destination: Path,
    *,
    voice: str,
    synthesize: Callable[..., None] = synthesize_to_file_with_sapi5,
) -> None:
    if not text.strip() or destination.suffix.casefold() != ".wav":
        raise ValueError("Choose a WAV file for a nonempty recap.")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Choose a new WAV filename.")
    if not destination.parent.is_dir():
        raise FileNotFoundError("Choose an existing destination folder.")
    # Render to a unique private staging folder beside the explicitly chosen
    # path. A failed render or collision must not create/overwrite the target.
    with tempfile.TemporaryDirectory(prefix=".quill-recap-", dir=destination.parent) as folder:
        staged = Path(folder) / "recap.wav"
        synthesize(text, staged, voice=voice)
        with wave.open(str(staged), "rb") as stream:
            if stream.getnframes() <= 0 or not stream.readframes(1):
                raise ValueError("The local voice produced no audio.")
        os.link(staged, destination)  # exclusive atomic publication, never replaces a file
