"""Find speakers' newer model on this computer: where it is, whether it can run,
and what its download does after the files arrive.

The model is :data:`~quill.core.windows_dictation.model_catalog_speakers.SPEAKER_FINDING_NEMOTRON`
(NVIDIA Nemotron-3-Diarization, OpenMDW-1.1), run by
:mod:`quill.core.transcription.sortformer` through Python onnxruntime.

**After the download** (:func:`finish_download`, called by
:func:`~quill.core.windows_dictation.model_store.download`):

* the OpenMDW-1.1 agreement is written beside the files, from
  ``quill/data/notices/nemotron-diarization``, with NVIDIA's model card (one of
  the pinned files) as the notice of origin -- what the licence asks a copy to
  keep;
* where this program has no onnxruntime (the shared QuillVille runtime does not
  carry it), the pinned wheel is fetched within the same Download
  (:mod:`quill.core.speech.onnxruntime_pack`).

Ready means both: the files at their pinned sizes, and onnxruntime importable.
wx-free.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from quill.core.windows_dictation.model_catalog_speakers import SPEAKER_FINDING_NEMOTRON
from quill.core.windows_dictation.model_types import DownloadableModel

__all__ = [
    "LICENCE_FILE",
    "finish_download",
    "nemotron_folder",
    "nemotron_installed",
    "nemotron_ready",
]

#: The agreement's file name beside the model.
LICENCE_FILE = "OpenMDW-1.1.txt"

Progress = Callable[[float, str], None]


def nemotron_folder() -> Path:
    from quill.core.windows_dictation.model_store import model_folder

    return model_folder(SPEAKER_FINDING_NEMOTRON)


def nemotron_installed() -> bool:
    """Every pinned file here at its size."""
    from quill.core.windows_dictation.model_store import installed

    return installed(SPEAKER_FINDING_NEMOTRON)


def nemotron_ready(
    files: Callable[[], bool] = nemotron_installed,
    runtime: Callable[[], bool] | None = None,
) -> bool:
    """The model's files are here and onnxruntime can run them."""
    if not files():
        return False
    if runtime is None:
        from quill.core.speech.onnxruntime_pack import onnxruntime_available

        runtime = onnxruntime_available
    return runtime()


def _licence_text() -> str:
    from importlib import resources

    folder = resources.files("quill.data").joinpath("notices", "nemotron-diarization")
    return folder.joinpath(LICENCE_FILE).read_text(encoding="utf-8")


def finish_download(
    model: DownloadableModel,
    folder: Path,
    progress: Progress | None = None,
    *,
    should_cancel: Callable[[], bool] | None = None,
    runtime_available: Callable[[], bool] | None = None,
    install_runtime: Callable[[Progress | None], object] | None = None,
) -> None:
    """What a finished download of *model* into *folder* still needs. Nothing
    for any model but the Nemotron speaker finder.

    Raises :class:`~quill.core.windows_dictation.model_store.ModelDownloadError`
    with a sentence when onnxruntime cannot be fetched; the model's files stay,
    so Download again only fetches what is missing. *should_cancel* reaches the
    onnxruntime download, so Cancel Download stops it too (``DownloadCancelled``)."""
    if model.id != SPEAKER_FINDING_NEMOTRON.id:
        return
    from quill.core.windows_dictation.model_store import ModelDownloadError

    try:
        (folder / LICENCE_FILE).write_text(_licence_text(), encoding="utf-8")
    except OSError as error:
        raise ModelDownloadError(
            f"{model.name} downloaded, but its licence file could not be saved in {folder}."
        ) from error
    from quill.core.speech import onnxruntime_pack

    available = runtime_available or onnxruntime_pack.onnxruntime_available
    if available():
        return
    install = install_runtime or (
        lambda report: onnxruntime_pack.install_onnxruntime(report, should_cancel=should_cancel)
    )
    try:
        install(progress)
    except onnxruntime_pack.OnnxRuntimeInstallError as error:
        raise ModelDownloadError(
            f"{model.name} downloaded, but onnxruntime, which it needs, did not. {error}"
        ) from error
