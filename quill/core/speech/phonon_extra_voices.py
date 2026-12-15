"""Optional, pinned Apache-2.0 voices from Gradium's public catalogue."""

from collections.abc import Callable
from pathlib import Path

REVISION = "48cc4f312168a83651a71485b58640f09ad4bc36"
SOURCE = f"https://huggingface.co/gradium/phonon-voices/tree/{REVISION}"
LICENSE = "https://www.apache.org/licenses/LICENSE-2.0"
PREFIX = "phonon-extra:"
# Marlowe is already present byte-for-byte as the bundled model's Default.
VOICES = {
    "Sterling": (
        "6MFfc37kq0sBjBjy",
        "0447c106505097813fd0101518973934e288341b187adbfb2d0bf9b4c9a0c02e",
    ),
    "Brooklyn": (
        "D6COLz20Hw7uh3UK",
        "b7bf782fc1bc8b4f6200becee34d2b40f97a11bdcea0d0385e0880a3d70fda8f",
    ),
    "Reuben": (
        "CF0NgaMwHMMrHZn0",
        "dc537478eaadc1a5257fcda2e3501ab81e14c111a5d95a5838f350db2afd0f1a",
    ),
    "Tilly": (
        "4rdlkbxRv4m3UQTW",
        "1825368996affd46d115dc77a8e3b0b07dbc375e86109f8e3db44897d842c079",
    ),
}


def _entry(voice_id: str) -> tuple[Path, str]:
    from quill.core.paths import app_data_dir

    name = voice_id.removeprefix(PREFIX)
    if voice_id == name or name not in VOICES:
        raise ValueError("Unknown optional Phonon voice.")
    file_id, checksum = VOICES[name]
    return app_data_dir() / "phonon-voices" / f"{file_id}.safetensors", checksum


def installed_path(voice_id: str) -> Path | None:
    import hashlib

    path, checksum = _entry(voice_id)
    try:
        if (
            path.stat().st_size == 256136
            and hashlib.sha256(path.read_bytes()).hexdigest() == checksum
        ):
            return path
    except OSError:
        pass
    return None


def download(voice_id: str, *, should_cancel: Callable[[], bool] | None = None) -> Path:
    from quill.core.release_assets import download_verified

    path, checksum = _entry(voice_id)
    url = f"https://huggingface.co/gradium/phonon-voices/resolve/{REVISION}/voices/{path.name}"
    return download_verified(url, path, sha256=checksum, should_cancel=should_cancel)
