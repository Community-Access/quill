"""Whisper with names: transcribing a recording with a hint (speaker finding T12).

The models in :mod:`~quill.core.windows_dictation.model_catalog_hinted` are
CTranslate2 Whisper models (``kind == "whisper_ct2"``). They transcribe
recordings, never live dictation: they hear a phrase at a time with a prompt,
and on a processor the larger ones are far too slow to keep up with a talker.

The **hint** is the words a recording is likely to contain that a model would
otherwise guess: in QUILL Cast the show's title, the episode's title and the
people its feed credits (``podcast:person``); everywhere, the person's own My
Words and Phrases. Only these models use it. Every other engine ignores it, and
nothing is ever said about it: the hint is a quiet help, not a setting.

Running one needs ctranslate2 (:mod:`quill.core.speech.ctranslate2_pack`), which
the model's Download fetches with it where the program has none.

wx-free.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from quill.core.windows_dictation.model_types import DownloadableModel

__all__ = [
    "HINTED_KIND",
    "episode_hint",
    "finish_download",
    "hinted_recogniser",
    "job_hint",
    "takes_names",
    "threads",
]

HINTED_KIND = "whisper_ct2"
#: Characters of hint kept: the prompt holds about 220 tokens, and the earlier
#: sentence needs room beside it.
_HINT_CHARS = 400

Progress = Callable[[float, str], None]


def takes_names(model_id: str) -> bool:
    """Whether *model_id* is one of the models that take a hint."""
    from quill.core.windows_dictation.model_catalog import downloadable

    model = downloadable(model_id)
    return model is not None and model.kind == HINTED_KIND


def _clean(text: object) -> str:
    return " ".join(str(text or "").split())


def episode_hint(show: str, episode: str, people: Sequence[str] = ()) -> str:
    """A podcast episode's hint, such as
    ``"Talking Scripture. Micah; Nahum. With Mike Day and Bryce Dunford."``"""
    parts = [_clean(show), _clean(episode)]
    names = [_clean(name) for name in people if _clean(name)]
    if names:
        joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        parts.append(f"With {joined}")
    sentences = [part.rstrip(".") + "." for part in parts if part]
    return " ".join(sentences)


def job_hint(model_id: str, hint: str = "", words: Sequence[str] = ()) -> str:
    """The hint a job carries: *hint* (an episode's), then My Words and Phrases.
    Empty for any model that does not take one."""
    if not takes_names(model_id):
        return ""
    vocabulary = [_clean(word) for word in words if _clean(word)]
    text = " ".join(filter(None, [_clean(hint), ", ".join(vocabulary) + "." if vocabulary else ""]))
    return text[:_HINT_CHARS].rsplit(" ", 1)[0] if len(text) > _HINT_CHARS else text


def threads() -> int:
    """Processor threads for one recording: half the computer's, between 2 and 8,
    so the screen reader and the rest of the computer stay responsive."""
    return max(2, min(8, (os.cpu_count() or 4) // 2))


def hinted_recogniser(
    model: DownloadableModel, language: str, hint: str, *, task: str = "transcribe"
) -> Callable[[Any], str]:
    """A recogniser for one recording with *model*, carrying *hint*.

    Raises ``FileTranscribeError`` with a sentence when the files or ctranslate2
    are missing."""
    from quill.core.speech.ctranslate2_pack import ctranslate2_available
    from quill.core.windows_dictation.file_transcribe import FileTranscribeError
    from quill.core.windows_dictation.model_store import installed, model_folder

    if not installed(model):
        raise FileTranscribeError(
            f"{model.name} is not downloaded. Download it in Speech Models, "
            "or choose another model."
        )
    if not ctranslate2_available():
        raise FileTranscribeError(
            f"{model.name} needs ctranslate2, which has not been downloaded. In Speech "
            f"Models, choose {model.name} and press Download again to add ctranslate2."
        )
    from quill.core.transcription.whisper_ct2 import HintedRun, open_whisper

    try:
        whisper = open_whisper(model_folder(model), threads=threads(), language=language, task=task)
    except Exception as error:  # noqa: BLE001 - said as one sentence; the log has the type
        raise FileTranscribeError(
            f"{model.name} could not be loaded. Remove it in Speech Models and download it again."
        ) from error
    return HintedRun(whisper, hint)


def finish_download(
    model: DownloadableModel,
    folder: Path,
    progress: Progress | None = None,
    *,
    should_cancel: Callable[[], bool] | None = None,
    runtime_available: Callable[[], bool] | None = None,
    install_runtime: Callable[[Progress | None], object] | None = None,
) -> None:
    """After *model*'s files: ctranslate2, where it is missing. Nothing for any
    other kind of model. The files stay if ctranslate2 fails, so Download again
    fetches only what is missing; *should_cancel* reaches its download too."""
    del folder
    if getattr(model, "kind", "") != HINTED_KIND:
        return
    from quill.core.speech import ctranslate2_pack
    from quill.core.windows_dictation.model_store import ModelDownloadError

    available = runtime_available or ctranslate2_pack.ctranslate2_available
    if available():
        return
    install = install_runtime or (
        lambda report: ctranslate2_pack.install_ctranslate2(report, should_cancel=should_cancel)
    )
    try:
        install(progress)
    except ctranslate2_pack.CTranslate2InstallError as error:
        raise ModelDownloadError(
            f"{model.name} downloaded, but ctranslate2, which it needs, did not. {error} "
            "Choose Download again; only ctranslate2 will be fetched."
        ) from error
