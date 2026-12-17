"""onnxruntime for Find speakers' newer model, where the app has none.

Nemotron-3 speaker finding (``quill.core.transcription.sortformer``) runs its
graph through Python onnxruntime. The full QUILL installer already carries it
(the ``ocr`` group). The shared QuillVille runtime that Cast, Transcribe and
QUILL Lite run in deliberately does not (``standalone/runtime/
quillville-runtime.spec``), and neither it nor the portable bundle carries pip
(:mod:`quill.core.speech.yt_dlp_update` explains why), so an engine-pack
``pip install`` cannot work there.

So, when ``import onnxruntime`` fails, the speaker model's download also
fetches **one pinned wheel**: onnxruntime 1.32.0 for this Python, from PyPI's
file host, verified by size and SHA-256 through the hardened
:func:`quill.core.release_assets.download_verified` path. Only the
``onnxruntime/`` package and its ``.dist-info`` are unzipped, into
``<app data>/engine-packs/onnxruntime``, which
:func:`quill.core.speech.engine_install.activate_engine_packs` puts on the
import path at every start. Its other declared dependencies (flatbuffers,
packaging, protobuf, sympy) are not needed to run a graph: checked on
2026-12-16 by importing the unzipped wheel with all four blocked and loading
the speaker model; numpy, which it does need, is in every runtime.

Explicit user action only (the speaker model's Download), blocked in Safe
Mode, CPU only, never torch. onnxruntime is MIT-licensed (Microsoft).
wx-free.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.error_codes import CodedError

__all__ = [
    "ONNXRUNTIME_VERSION",
    "ONNXRUNTIME_WHEELS",
    "OnnxRuntimeInstallError",
    "install_onnxruntime",
    "onnxruntime_available",
    "onnxruntime_pack_dir",
    "wheel_for_this_python",
]

ONNXRUNTIME_VERSION = "1.32.0"
_PACK = "onnxruntime"
_MODULE = "onnxruntime"
_DIST = "onnxruntime"

Progress = Callable[[float, str], None]


@dataclass(frozen=True, slots=True)
class PinnedWheel:
    filename: str
    url: str
    size: int
    sha256: str


#: The Windows x64 wheels, pinned from https://pypi.org/pypi/onnxruntime/1.32.0/json
#: on 2026-12-16 (the cp314 one downloaded whole and matched).
ONNXRUNTIME_WHEELS: dict[str, PinnedWheel] = {
    "cp311": PinnedWheel(
        "onnxruntime-1.32.0-cp311-cp311-win_amd64.whl",
        "https://files.pythonhosted.org/packages/07/ff/"
        "c797464da311c580ec477077a5c65d7841599a46c35392b5978c0a5ae9a4/"
        "onnxruntime-1.32.0-cp311-cp311-win_amd64.whl",
        16_695_880,
        "d7e0c45cc5f456ad7805e6dd256a7662736cda9c2fd17becae194eb3c2f6df72",
    ),
    "cp312": PinnedWheel(
        "onnxruntime-1.32.0-cp312-cp312-win_amd64.whl",
        "https://files.pythonhosted.org/packages/a9/3e/"
        "27039badc39a1b01628b6b40b1ff1bf4a886e6dfb2f311c483606b7c86f7/"
        "onnxruntime-1.32.0-cp312-cp312-win_amd64.whl",
        16_698_767,
        "efe7456952c243a05a53d5b8732953625144642c2f3989094277f6217f0c0c40",
    ),
    "cp313": PinnedWheel(
        "onnxruntime-1.32.0-cp313-cp313-win_amd64.whl",
        "https://files.pythonhosted.org/packages/6f/ee/"
        "a776ccc71ba54de3739c20c7c815d9695c55db1d08e2b3c621452676c23f/"
        "onnxruntime-1.32.0-cp313-cp313-win_amd64.whl",
        16_697_937,
        "c7f9aa98036ba2a47aa041a4a8c6d0a1f7bfe1bde44c131dcd15ce334f2f148d",
    ),
    "cp314": PinnedWheel(
        "onnxruntime-1.32.0-cp314-cp314-win_amd64.whl",
        "https://files.pythonhosted.org/packages/da/50/"
        "bcc038601b4c044f07925ac11dc04e8ad4bbea87db9b4b3a2ac0823c6ddb/"
        "onnxruntime-1.32.0-cp314-cp314-win_amd64.whl",
        17_123_630,
        "2b08ee990d00ab2ee129c5e039f7339963335a4d76f5bd22bfb4f896ae1cec0a",
    ),
}


class OnnxRuntimeInstallError(CodedError):
    """onnxruntime could not be fetched or set up. The message is a sentence."""

    code = "QUILL-SPEECH-ONNXRUNTIME-INSTALL"


def onnxruntime_pack_dir() -> Path:
    """Where the fetched onnxruntime lives (an engine pack)."""
    from quill.core.speech.engine_install import engine_packs_dir

    return engine_packs_dir() / _PACK


def onnxruntime_available() -> bool:
    """Whether ``import onnxruntime`` would find it (bundled, or fetched)."""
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
    return ONNXRUNTIME_WHEELS.get(f"cp{major}{minor}")


def _verified(should_cancel: Callable[[], bool] | None) -> Callable[..., None]:
    def fetch(url: str, dest: Path, sha256: str, progress: Progress | None) -> None:
        from quill.core.release_assets import download_verified

        download_verified(
            url,
            dest,
            sha256=sha256,
            progress=progress,
            should_cancel=should_cancel,
            label="Downloading onnxruntime",
        )

    return fetch


def install_onnxruntime(
    progress: Progress | None = None,
    *,
    dest: Path | None = None,
    download: Callable[[str, Path, str, Progress | None], None] | None = None,
    wheel: PinnedWheel | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> Path:
    """Fetch, verify and unzip the pinned onnxruntime into its engine pack,
    and put it on the import path. Returns the pack folder.

    Raises :class:`OnnxRuntimeInstallError` with a sentence: Safe Mode, no
    wheel for this Python, a failed or mismatched download, or a package that
    will not import afterwards. A cancel through *should_cancel* is raised as
    the download's own ``DownloadCancelled``, never turned into a failure."""
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        raise OnnxRuntimeInstallError("Downloading components is turned off in Safe Mode.")
    chosen = wheel or wheel_for_this_python()
    if chosen is None:
        raise OnnxRuntimeInstallError(
            "Speaker finding needs onnxruntime, and there is no copy QUILL can fetch for "
            "this version of Windows or Python."
        )
    target = dest or onnxruntime_pack_dir()
    fetch = download or _verified(should_cancel)
    from quill.core.release_assets import DownloadCancelled
    from quill.core.speech.yt_dlp_update import YtDlpRepairError, _install_wheel

    try:
        target.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".onnxruntime-", dir=target) as folder:
            wheel_file = Path(folder) / chosen.filename
            if progress is not None:
                progress(0.0, "Downloading onnxruntime")
            fetch(chosen.url, wheel_file, chosen.sha256, progress)
            if not wheel_file.is_file() or wheel_file.stat().st_size != chosen.size:
                raise OnnxRuntimeInstallError("onnxruntime did not download correctly. Try again.")
            _install_wheel(wheel_file, target, _MODULE, _DIST)
    except (OnnxRuntimeInstallError, DownloadCancelled):
        raise
    except YtDlpRepairError as error:
        raise OnnxRuntimeInstallError(
            "onnxruntime downloaded but could not be set up. Try again."
        ) from error
    except Exception as error:  # noqa: BLE001 - said as one sentence; the log has the type
        raise OnnxRuntimeInstallError(
            "onnxruntime could not be downloaded. Check the internet connection and try again."
        ) from error
    entry = str(target)
    if entry not in sys.path:
        sys.path.insert(0, entry)
    importlib.invalidate_caches()
    if not onnxruntime_available():
        raise OnnxRuntimeInstallError(
            "onnxruntime was set up but could not be loaded. Close and reopen the program."
        )
    if progress is not None:
        progress(1.0, "onnxruntime is ready")
    return target
