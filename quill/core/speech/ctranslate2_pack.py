"""ctranslate2 for Whisper that takes names, where the app has none.

The Whisper models that take a hint (:mod:`quill.core.transcription.whisper_ct2`,
speaker finding T12) run through CTranslate2 (MIT, OpenNMT). No QuillVille
installer carries it: the shared runtime and the QUILL installer leave it out
on purpose (``standalone/runtime/quillville-runtime.spec``: a frozen copy
shadows an engine pack and the old ``faster_whisper`` pack could never import
there, for want of PyAV), and the shared runtime has no pip.

So, as :mod:`quill.core.speech.onnxruntime_pack` does for the speaker model,
downloading one of those models also fetches **one pinned wheel**: ctranslate2
4.8.2 for this Python, from PyPI's file host, verified by size and SHA-256
through :func:`quill.core.release_assets.download_verified`. Only the
``ctranslate2/`` package and its ``.dist-info`` are unzipped, into
``<app data>/engine-packs/ctranslate2``, which
:func:`quill.core.speech.engine_install.activate_engine_packs` puts on the
import path at every start. Its declared dependencies are numpy, which every
runtime has, and PyYAML, which only its model converters import: checked on
2026-12-17 by recognising speech from the unzipped wheel with PyYAML,
faster-whisper, PyAV, ``tokenizers``, Hugging Face's client and torch all
blocked.

Explicit user action only (the model's Download), blocked in Safe Mode, CPU
only, never torch. wx-free.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.speech.onnxruntime_pack import PinnedWheel

__all__ = [
    "CTRANSLATE2_VERSION",
    "CTRANSLATE2_WHEELS",
    "CTranslate2InstallError",
    "ctranslate2_available",
    "ctranslate2_pack_dir",
    "install_ctranslate2",
    "wheel_for_this_python",
]

CTRANSLATE2_VERSION = "4.8.2"
_PACK = _MODULE = _DIST = "ctranslate2"

Progress = Callable[[float, str], None]

_HOST = "https://files.pythonhosted.org/packages/"
#: The Windows x64 wheels, pinned from https://pypi.org/pypi/ctranslate2/4.8.2/json
#: on 2026-12-17 (the cp314 one downloaded whole, matched, and recognised speech).
CTRANSLATE2_WHEELS: dict[str, PinnedWheel] = {
    "cp311": PinnedWheel(
        "ctranslate2-4.8.2-cp311-cp311-win_amd64.whl",
        _HOST + "7e/86/21926da682103a20d4f4833b389131b801c71e6b8d6047be5f0a28fe673a/"
        "ctranslate2-4.8.2-cp311-cp311-win_amd64.whl",
        19_220_522,
        "995938fcd24a1174a7abf9765e7fa216b5b91a1d8e8c4c8f383c7a186e8bab2e",
    ),
    "cp312": PinnedWheel(
        "ctranslate2-4.8.2-cp312-cp312-win_amd64.whl",
        _HOST + "4e/23/e3b5322ff7368fcbed181ea4c209149416e7940b5b04971d5ee4084afe1a/"
        "ctranslate2-4.8.2-cp312-cp312-win_amd64.whl",
        19_222_069,
        "d94421d565d0de61c032998f737a18942b0f2bef40c0424b1846ec6f67300105",
    ),
    "cp313": PinnedWheel(
        "ctranslate2-4.8.2-cp313-cp313-win_amd64.whl",
        _HOST + "c2/fc/a9e9e0ce1c0a29bc4c17bf56ccb4274293c0bbb2b8aae561727d82fcb0ca/"
        "ctranslate2-4.8.2-cp313-cp313-win_amd64.whl",
        19_222_061,
        "399c20a7336b6358f69ce3c615e090eabc08f29735a079fd1ac1e464119e0861",
    ),
    "cp314": PinnedWheel(
        "ctranslate2-4.8.2-cp314-cp314-win_amd64.whl",
        _HOST + "f2/86/03386a60b634a34c820e00f82bec808d38841cc2c007ec6b797892a9a5b5/"
        "ctranslate2-4.8.2-cp314-cp314-win_amd64.whl",
        19_478_465,
        "00bc9f44172d05bd2becefe757d2397ab3292fad1695169f9ebb9c16eb497ce2",
    ),
}


class CTranslate2InstallError(CodedError):
    """ctranslate2 could not be fetched or set up. The message is a sentence."""

    code = "QUILL-SPEECH-CTRANSLATE2-INSTALL"


def ctranslate2_pack_dir() -> Path:
    """Where the fetched ctranslate2 lives (an engine pack)."""
    from quill.core.speech.engine_install import engine_packs_dir

    return engine_packs_dir() / _PACK


def ctranslate2_available() -> bool:
    """Whether ``import ctranslate2`` would find it (installed, or fetched)."""
    try:
        return importlib.util.find_spec(_MODULE) is not None
    except (ImportError, ValueError):
        return False


def wheel_for_this_python(
    version: tuple[int, int] | None = None, platform: str | None = None, bits64: bool | None = None
) -> PinnedWheel | None:
    """The pinned wheel for this interpreter, or None where none fits."""
    major, minor = version or (sys.version_info.major, sys.version_info.minor)
    if (platform or sys.platform) != "win32":
        return None
    if not (bits64 if bits64 is not None else sys.maxsize > 2**32):
        return None
    return CTRANSLATE2_WHEELS.get(f"cp{major}{minor}")


def _verified(should_cancel: Callable[[], bool] | None) -> Callable[..., None]:
    def fetch(url: str, dest: Path, sha256: str, progress: Progress | None) -> None:
        from quill.core.release_assets import download_verified

        download_verified(
            url,
            dest,
            sha256=sha256,
            progress=progress,
            should_cancel=should_cancel,
            label="Downloading ctranslate2",
        )

    return fetch


def install_ctranslate2(
    progress: Progress | None = None,
    *,
    dest: Path | None = None,
    download: Callable[[str, Path, str, Progress | None], None] | None = None,
    wheel: PinnedWheel | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> Path:
    """Fetch, verify and unzip the pinned ctranslate2 into its engine pack, and
    put it on the import path. Returns the pack folder.

    Raises :class:`CTranslate2InstallError` with a sentence: Safe Mode, no wheel
    for this Python, a failed or mismatched download, or a package that will
    not import afterwards. A cancel through *should_cancel* is raised as the
    download's own ``DownloadCancelled``, never turned into a failure."""
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        raise CTranslate2InstallError("Downloading components is turned off in Safe Mode.")
    chosen = wheel or wheel_for_this_python()
    if chosen is None:
        raise CTranslate2InstallError(
            "Whisper with names needs ctranslate2, and there is no copy QUILL can fetch "
            "for this version of Windows or Python."
        )
    target = dest or ctranslate2_pack_dir()
    fetch = download or _verified(should_cancel)
    from quill.core.release_assets import DownloadCancelled
    from quill.core.speech.yt_dlp_update import YtDlpRepairError, _install_wheel

    try:
        target.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".ctranslate2-", dir=target) as folder:
            wheel_file = Path(folder) / chosen.filename
            if progress is not None:
                progress(0.0, "Downloading ctranslate2")
            fetch(chosen.url, wheel_file, chosen.sha256, progress)
            if not wheel_file.is_file() or wheel_file.stat().st_size != chosen.size:
                raise CTranslate2InstallError("ctranslate2 did not download correctly. Try again.")
            _install_wheel(wheel_file, target, _MODULE, _DIST)
    except (CTranslate2InstallError, DownloadCancelled):
        raise
    except YtDlpRepairError as error:
        raise CTranslate2InstallError(
            "ctranslate2 downloaded but could not be set up. Try again."
        ) from error
    except Exception as error:  # noqa: BLE001 - said as one sentence; the log has the type
        raise CTranslate2InstallError(
            "ctranslate2 could not be downloaded. Check the internet connection and try again."
        ) from error
    entry = str(target)
    if entry not in sys.path:
        sys.path.insert(0, entry)
    importlib.invalidate_caches()
    if not ctranslate2_available():
        raise CTranslate2InstallError(
            "ctranslate2 was set up but could not be loaded. Close and reopen the program."
        )
    if progress is not None:
        progress(1.0, "ctranslate2 is ready")
    return target
