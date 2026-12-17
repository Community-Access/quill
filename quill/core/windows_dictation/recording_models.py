"""Recording-model inventory. Check files and runtime on the discovery worker.

Loading a recognizer here would allocate its full working set. Check the same
directories, file sets and runtime entry points as the real loader, then
recheck the chosen files on Transcribe. The worker still reports load errors.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from quill.core.windows_dictation import engines, model_store
from quill.core.windows_dictation.model_catalog import CATALOGUE, DownloadableModel, offered
from quill.core.windows_dictation.speech_language import SPEECH_LANGUAGES

_REPAIR = "Repair or reinstall this app, or extract a fresh portable copy."
_BUILT_INS = {"en": ("whisper", "moonshine"), "es": ("whisper",)}


def _complete(path: Path | None) -> bool:
    try:
        return path is not None and path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def bundled(language: str) -> tuple[str, ...]:
    """English Whisper and multilingual Whisper have different payloads."""
    return tuple(name for name in _BUILT_INS.get(language, ()) if present(name, language))


def present(model_id: str, language: str) -> bool:
    """Never accept the engine loader's automatic language substitution."""
    if model_id not in _BUILT_INS.get(language, ()):
        model = next((m for m in CATALOGUE if m.id == model_id), None)
        return bool(model and language in model.languages and model_store.installed(model))
    directory = engines.model_dir(model_id, language)
    if directory is None:
        return False
    return all(_complete(directory / f.name) for f in engines.model_for(model_id, language).files)


@dataclass(frozen=True)
class Inventory:
    built_in: dict[str, tuple[str, ...]]
    installed: tuple[DownloadableModel, ...]
    problem: str = ""
    supported: frozenset[str] = frozenset()

    def catalogue(self, language: str) -> tuple[DownloadableModel, ...]:
        """Show every compatible download and keep already installed older models usable."""
        if self.problem or language not in _BUILT_INS:
            return ()
        return tuple(
            row
            for row in CATALOGUE
            if language in row.languages
            and row.id in self.supported
            and offered(row, installed=row in self.installed)
        )

    def download(self, language: str, preferred: str = "") -> DownloadableModel | None:
        """Recover the requested model, otherwise offer the smallest compatible download."""
        choices = (row for row in self.catalogue(language) if row not in self.installed)
        return min(choices, key=lambda row: (row.id != preferred, row.download_bytes), default=None)


def runtime() -> tuple[str, frozenset[str]]:
    """OpenAI also uses the local voice detector. Whole-file services do not."""
    if not _complete(engines.vad_model_path()):
        return f"The voice detector is missing. {_REPAIR}", frozenset()
    try:
        import numpy  # noqa: F401 - required by the audio pipeline

        from quill.core.windows_dictation.local_recognizer import _import_sherpa

        library = _import_sherpa()
        if not all(hasattr(library, name) for name in ("VadModelConfig", "VoiceActivityDetector")):
            return f"The voice detector runtime is incomplete. {_REPAIR}", frozenset()
        offline = library.OfflineRecognizer
        available = {
            "whisper": hasattr(offline, "from_whisper"),
            "moonshine": hasattr(offline, "from_moonshine"),
            "moonshine_v2": hasattr(offline, "from_moonshine_v2"),
            "nemo_transducer": hasattr(offline, "from_transducer"),
            "nemotron": hasattr(getattr(library, "OnlineRecognizer", None), "from_transducer"),
        }
    except Exception:  # noqa: BLE001 - native imports can also fail with an OS or ABI error
        return f"The local speech runtime could not start. {_REPAIR}", frozenset()
    ids = {name for name in ("whisper", "moonshine") if available[name]}
    ids.update(m.id for m in CATALOGUE if available.get(m.kind))
    if not ids:
        return f"The local speech runtime is incomplete. {_REPAIR}", frozenset()
    return "", frozenset(ids)


def inventory() -> Inventory:
    issue, supported = runtime()
    if issue:
        return Inventory({}, (), issue)
    built_in = {
        language: tuple(name for name in bundled(language) if name in supported)
        for language, _ in SPEECH_LANGUAGES
    }
    installed = tuple(m for m in model_store.installed_models() if m.id in supported)
    return Inventory(built_in, installed, supported=supported)
