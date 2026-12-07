"""whisper.cpp speech-to-text provider (#617 section 4.1).

The default offline provider. It drives a whisper.cpp command-line executable
(``whisper-cli`` / ``main``) as a subprocess via
:func:`quill.stability.safe_subprocess.run_subprocess_safely`, and downloads GGML
models over HTTPS from QUILL's own SHA-256-verified ``assets-v1`` release — no
Hugging Face, and no ``huggingface_hub`` dependency.

Design rules (#617 section 8.2 / section 17):

- Lazy: nothing here is imported at QUILL startup; the registry constructs the
  provider, and heavy work happens only on an explicit user action.
- Safe: the executable basename must be on a narrow allowlist; downloads are
  HTTPS-only with a verified TLS context, run only on an explicit user action,
  are blocked in Safe Mode, and are tracked by the network-egress audit.
- Honest: failures raise :class:`SpeechError` with a clear, speakable message.

The pure helpers (:func:`parse_whisper_json`, :func:`build_whisper_command`,
:func:`resolve_whisper_executable`) are unit-tested directly; the subprocess and
download paths are thin wrappers over them.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
from datetime import UTC, datetime
from pathlib import Path

from quill.core.speech import catalog, models
from quill.core.speech.provider import (
    InstalledSpeechModel,
    ProgressCallback,
    ProviderInstallStatus,
    SizeEstimate,
    SpeechCancelledError,
    SpeechError,
    SpeechModelInfo,
    TranscriptionRequest,
    TranscriptionResult,
    TranscriptionSegment,
)

PROVIDER_ID = "whispercpp"


def _run_cancellable(
    args: list[str], cancel: threading.Event, *, timeout_seconds: float
) -> subprocess.CompletedProcess[str]:
    """Run *args* to completion, but kill the child as soon as *cancel* is set.

    Raises ``SpeechCancelledError`` on cancel and ``subprocess.TimeoutExpired``
    past ``timeout_seconds``; the child is always reaped.
    """
    import time

    from quill.stability.safe_subprocess import spawn_subprocess_safely

    proc = spawn_subprocess_safely(args)
    deadline = time.monotonic() + timeout_seconds
    try:
        while True:
            if cancel.is_set():
                raise SpeechCancelledError("Transcription cancelled.")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(args, timeout_seconds)
            try:
                out, err = proc.communicate(timeout=min(0.2, remaining))
                break
            except subprocess.TimeoutExpired:
                continue
    except BaseException:
        proc.kill()
        proc.communicate()
        raise
    return subprocess.CompletedProcess(
        args,
        proc.returncode,
        stdout=(out or b"").decode("utf-8", errors="replace"),
        stderr=(err or b"").decode("utf-8", errors="replace"),
    )


# Narrow security allowlist for the whisper.cpp CLI basename (with/without the
# Windows .exe suffix). QUILL never runs an arbitrary executable for speech.
#
# Note: the bare ``whisper`` / ``whisper.exe`` name is deliberately EXCLUDED. It
# belongs to the openai-whisper PyPI package CLI (``pip install openai-whisper``),
# which is a *different* program with an incompatible flag dialect (--model /
# --output_format / --output_dir, not whisper.cpp's -m / -f / -oj / -of).
# Accepting it made QUILL find ``whisper.EXE`` on PATH when a user had the
# Python package installed but not whisper.cpp, then feed it whisper.cpp flags
# that its argparse rejected with exit code 2 ("Transcription failed (code 2)",
# issue #931). whisper.cpp ships as ``whisper-cli`` (newer) or ``main`` (older).
_ALLOWED_BASENAMES = frozenset({
    "whisper-cli",
    "main",
    "whisper-cli.exe",
    "main.exe",
})

_DOWNLOAD_TIMEOUT_S = 30.0
_TRANSCRIBE_TIMEOUT_S = 1800.0  # 30 min ceiling for a long file


# --------------------------------------------------------------------------- #
# Pure helpers (unit-tested directly)
# --------------------------------------------------------------------------- #


def parse_whisper_json(text: str) -> TranscriptionResult:
    """Parse whisper.cpp ``-oj`` JSON output into a TranscriptionResult."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SpeechError(f"Could not read the transcription output: {exc}") from exc
    if not isinstance(data, dict):
        raise SpeechError("Transcription output was not in the expected format.")
    raw_items = [item for item in (data.get("transcription") or []) if isinstance(item, dict)]
    # whisper.cpp tinydiarize (-tdrz) appends "[SPEAKER_TURN]" at each turn change.
    # Only label speakers when such markers are present (i.e. diarization ran).
    diarized = any("[SPEAKER_TURN]" in str(item.get("text", "")) for item in raw_items)
    segments: list[TranscriptionSegment] = []
    speaker_number = 1
    for item in raw_items:
        offsets = item.get("offsets", {}) if isinstance(item.get("offsets"), dict) else {}
        raw_text = str(item.get("text", ""))
        turn_after = "[SPEAKER_TURN]" in raw_text
        seg_text = raw_text.replace("[SPEAKER_TURN]", "").strip()
        speaker = f"Speaker {speaker_number}" if diarized else ""
        try:
            segments.append(
                TranscriptionSegment(
                    float(offsets.get("from", 0)) / 1000.0,
                    float(offsets.get("to", 0)) / 1000.0,
                    seg_text,
                    speaker=speaker,
                )
            )
        except (TypeError, ValueError):
            continue
        if turn_after:
            speaker_number += 1
    full_text = " ".join(seg.text for seg in segments if seg.text).strip()
    language = None
    result_block = data.get("result")
    if isinstance(result_block, dict):
        language = result_block.get("language")
    duration = segments[-1].end_seconds if segments else None
    return TranscriptionResult(
        full_text=full_text,
        segments=tuple(segments),
        provider_id=PROVIDER_ID,
        language=language,
        duration_seconds=duration,
    )


def build_whisper_command(
    executable: str,
    model_path: Path,
    audio_path: Path,
    output_base: Path,
    request: TranscriptionRequest,
) -> list[str]:
    """Build the whisper.cpp argv for a transcription (JSON output)."""
    args = [
        executable,
        "-m",
        str(model_path),
        "-f",
        str(audio_path),
        "-oj",
        "-of",
        str(output_base),
    ]
    if request.language:
        args += ["-l", request.language]
    if request.translate_to_english:
        args.append("-tr")
    if request.diarize:
        args.append("-tdrz")  # whisper.cpp tinydiarize: mark speaker turns
    if request.initial_prompt:
        # Bias recognition toward the user's vocabulary (dictation profile).
        args += ["--prompt", request.initial_prompt]
    return args


def engine_search_dirs() -> list[Path]:
    """QUILL-managed locations where a bundled/downloaded whisper.cpp may live.

    1. ``{QUILL_APP_ROOT}/tools/speech/whispercpp`` — the optional installer
       component (InnoSetup) / portable bundle, mirroring the DECtalk/Piper layout.
    2. ``<data>/speech-engine`` — an engine downloaded at runtime.
    """
    dirs: list[Path] = []
    app_root = os.environ.get("QUILL_APP_ROOT", "").strip()
    if app_root:
        dirs.append(Path(app_root) / "tools" / "speech" / "whispercpp")
    dirs.append(models.app_data_dir() / "speech-engine")
    return dirs


def resolve_whisper_executable(configured_path: str | None = None) -> str | None:
    """Find an allowed whisper.cpp executable, or None if not installed.

    Resolution order: a configured path, then the QUILL-managed engine locations
    (installer component / portable bundle / downloaded engine), then the system
    PATH. In every case the basename must be on the security allowlist, so QUILL
    only ever launches a known whisper.cpp executable.
    """
    if configured_path:
        candidate = Path(configured_path)
        if candidate.name.lower() in _ALLOWED_BASENAMES and candidate.is_file():
            return str(candidate)
    bundled_names = (
        "whisper-cli.exe",
        "whisper-cli",
        "main.exe",
        "main",
    )
    for directory in engine_search_dirs():
        for name in bundled_names:
            probe = directory / name
            if probe.is_file() and probe.name.lower() in _ALLOWED_BASENAMES:
                return str(probe)
    for name in ("whisper-cli", "main"):
        found = shutil.which(name)
        if found and Path(found).name.lower() in _ALLOWED_BASENAMES:
            return found
    return None


def _downloaded_model_path(model_id: str) -> Path:
    """Where a user-downloaded copy of *model_id* lives (the app-data dir).

    Write/remove operations always target this path specifically -- never the
    bundled copy below, which :func:`download_model`/:func:`remove_model` must
    never overwrite or delete (it is shipped with the app, not user data).
    """
    return models.models_root() / PROVIDER_ID / f"ggml-{model_id}.bin"


def _bundled_whisper_model_path(model_id: str) -> Path | None:
    """A bundled GGML model shipped with the app, if present for *model_id*.

    The Offline Edition build stages the default model (see
    ``_stage_whisper_model`` in ``scripts/build_windows_distribution.py``)
    under ``{app}/speech-models-bundled/whispercpp/``, mirroring
    ``quill.core.read_aloud._bundled_kokoro_model_dir`` -- so whisper.cpp, the
    default/required offline engine, transcribes with zero network access and
    no download step, not even the smallest "tiny" model. Returns None when no
    bundled copy of this specific model exists (the common case: regular
    installer, portable, and source runs never stage one).
    """
    app_root = os.environ.get("QUILL_APP_ROOT", "").strip()
    if not app_root:
        return None
    candidate = Path(app_root) / "speech-models-bundled" / PROVIDER_ID / f"ggml-{model_id}.bin"
    return candidate if candidate.is_file() else None


def _model_path(model_id: str) -> Path:
    """Where to *read* model_id's GGML file from for transcription: a
    user-downloaded copy if present, else the bundled copy shipped with the
    app, else the (download target) data dir path. Never use this for
    writes/removal -- see :func:`_downloaded_model_path`.
    """
    downloaded = _downloaded_model_path(model_id)
    if downloaded.is_file():
        return downloaded
    bundled = _bundled_whisper_model_path(model_id)
    return bundled if bundled is not None else downloaded


# --------------------------------------------------------------------------- #
# Provider
# --------------------------------------------------------------------------- #


class WhisperCppProvider:
    """The default offline whisper.cpp provider."""

    id = PROVIDER_ID
    display_name = "Whisper (offline)"
    description = "Local, private transcription using whisper.cpp. No audio leaves your computer."

    def __init__(self, executable_path: str | None = None) -> None:
        self._configured = executable_path
        self._cancel = threading.Event()

    # -- availability ----------------------------------------------------- #

    def executable(self) -> str | None:
        return resolve_whisper_executable(self._configured)

    def is_available(self) -> bool:
        return self.executable() is not None

    def get_install_status(self) -> ProviderInstallStatus:
        exe = self.executable()
        if exe is None:
            return ProviderInstallStatus(
                installed=False,
                detail=(
                    "The offline speech engine is not installed yet. Use "
                    "Help > Download Optional Components to fetch it "
                    "(about 8 MB, verified), or place whisper-cli under "
                    "tools/speech/whispercpp."
                ),
            )
        return ProviderInstallStatus(installed=True, detail=exe)

    # -- models ----------------------------------------------------------- #

    def list_supported_models(self) -> list[SpeechModelInfo]:
        # offered() filters de-supported entries (large-v3: unmirrorable at
        # ~3.1 GB); an installed copy still resolves via model_by_id.
        return catalog.offered(catalog.WHISPER_CPP_MODELS)

    def list_installed_models(self) -> list[InstalledSpeechModel]:
        recorded = [m for m in models.load_installed_models() if m.provider_id == PROVIDER_ID]
        # A bundled model (Offline Edition) has no download-time record in the
        # JSON store -- it shipped with the app, nothing was ever "downloaded".
        # Synthesize a matching entry so Manage Speech Models shows it as
        # installed too, same as a real download would, without ever writing
        # it to the store (a synthesized entry disappears the moment the
        # bundled file does; a real download's record does not).
        recorded_ids = {m.id for m in recorded}
        for info in catalog.WHISPER_CPP_MODELS:
            if info.id in recorded_ids:
                continue
            bundled = _bundled_whisper_model_path(info.id)
            if bundled is None:
                continue
            recorded.append(
                InstalledSpeechModel(
                    id=info.id,
                    display_name=info.display_name,
                    path=bundled,
                    size_mb=info.approximate_size_mb,
                    provider_id=PROVIDER_ID,
                    sha256=info.sha256,
                    installed_at="",
                )
            )
        return recorded

    def estimate_model_size(self, model_id: str) -> SizeEstimate:
        info = catalog.model_by_id(model_id)
        size = info.approximate_size_mb if info else 0
        return SizeEstimate(download_mb=size, on_disk_mb=size)

    def download_model(
        self, model_id: str, progress: ProgressCallback | None = None
    ) -> InstalledSpeechModel:
        # H-SAFE-1: refuse network model downloads in Safe Mode (same process-level
        # QUILL_SAFE_MODE flag the assistant network calls check).
        if os.environ.get("QUILL_SAFE_MODE") == "1":
            raise SpeechError("Downloading speech models is disabled in Safe Mode.")
        info = catalog.model_by_id(model_id)
        if info is None or not info.download_url:
            raise SpeechError(f"No download is available for the '{model_id}' model.")
        target = _downloaded_model_path(model_id)
        target.parent.mkdir(parents=True, exist_ok=True)
        _download_to_file(info, target, progress)
        installed = InstalledSpeechModel(
            id=model_id,
            display_name=info.display_name,
            path=target,
            size_mb=info.approximate_size_mb,
            provider_id=PROVIDER_ID,
            sha256=info.sha256,
            installed_at=datetime.now(UTC).replace(microsecond=0).isoformat(),
        )
        models.record_installed_model(installed)
        return installed

    def remove_model(self, model_id: str) -> None:
        # Only the user-downloaded copy is ever removable -- never the bundled
        # copy shipped with the Offline Edition (see _downloaded_model_path).
        # If only a bundled copy exists, this is a safe no-op: the model stays
        # available (list_installed_models still reports it via the bundled
        # fallback), matching how Kokoro's Remove never touches its bundled copy.
        target = _downloaded_model_path(model_id)
        if target.exists():
            target.unlink()
        models.remove_installed_model(model_id, PROVIDER_ID)

    # -- transcription ---------------------------------------------------- #

    def _prepare_audio(
        self, source: Path, tmp_dir: Path, progress: ProgressCallback | None
    ) -> Path:
        """Return an audio path whisper.cpp can read (16 kHz mono WAV).

        whisper.cpp only reliably reads 16 kHz mono WAV. When ffmpeg is available
        we transcode any input (mp3, m4a, mp4, stereo/48k WAV, ...) into the temp
        dir; the caller's ``TemporaryDirectory`` cleans it up. Without ffmpeg we
        pass a ``.wav`` straight through (best effort) but refuse other formats
        with a clear, actionable message instead of letting whisper.cpp fail.
        """
        from quill.core.speech import ffmpeg as ffmpeg_tools

        if ffmpeg_tools.ffmpeg_available():
            try:
                return ffmpeg_tools.transcode_to_wav(source, out_dir=tmp_dir, progress=progress)
            except ffmpeg_tools.TranscodeError as exc:
                raise SpeechError(f"Could not prepare the audio for transcription: {exc}") from exc
        if source.suffix.lower() != ".wav":
            raise SpeechError(
                f"This audio format ({source.suffix or 'unknown'}) needs ffmpeg to convert "
                f"it first. {ffmpeg_tools.INSTALL_HINT} Or provide a 16 kHz mono WAV file."
            )
        return source

    def transcribe_file(
        self, request: TranscriptionRequest, progress: ProgressCallback | None = None
    ) -> TranscriptionResult:
        self._cancel.clear()
        exe = self.executable()
        if exe is None:
            raise SpeechError(
                "The whisper.cpp program was not found. Install it before transcribing."
            )
        model_path = _model_path(request.model_id)
        if not model_path.is_file():
            raise SpeechError(
                f"The '{request.model_id}' speech model is not installed. "
                "Download it from Manage Speech Models first."
            )
        if not request.source_path.is_file():
            raise SpeechError(f"The audio file was not found: {request.source_path}")
        with tempfile.TemporaryDirectory() as tmp:
            audio_path = self._prepare_audio(request.source_path, Path(tmp), progress)
            if progress is not None:
                progress(0.05, "Transcribing...")
            output_base = Path(tmp) / "transcript"
            args = build_whisper_command(exe, model_path, audio_path, output_base, request)
            try:
                completed = _run_cancellable(
                    args, self._cancel, timeout_seconds=_TRANSCRIBE_TIMEOUT_S
                )
            except OSError as exc:
                raise SpeechError(f"Could not run whisper.cpp: {exc}") from exc
            if completed.returncode != 0:
                detail = (completed.stderr or "").strip()[:300]
                raise SpeechError(f"Transcription failed (code {completed.returncode}). {detail}")
            json_path = output_base.with_suffix(".json")
            if not json_path.is_file():
                raise SpeechError("Transcription produced no output.")
            result = parse_whisper_json(json_path.read_text(encoding="utf-8", errors="replace"))
        if progress is not None:
            progress(1.0, "Done.")
        return TranscriptionResult(
            full_text=result.full_text,
            segments=result.segments,
            provider_id=PROVIDER_ID,
            model_id=request.model_id,
            language=result.language,
            duration_seconds=result.duration_seconds,
            warnings=result.warnings,
        )

    def cancel(self) -> None:
        # Ends the in-flight whisper.cpp process (#3356): Cancel must stop the
        # CPU-heavy child, not merely hide the dialog.
        self._cancel.set()

    def unload(self) -> None:
        return None


# Both #1 and the checksum-mismatch case mean the same thing to a user: the
# pin QUILL shipped with no longer matches what's published, and retrying
# won't help -- only a QUILL update will. The error code differs so support
# can tell which check caught it.
_STALE_MODEL_MESSAGE = "This QUILL build's model reference is out of date. Please update QUILL."


class WhisperModelReferenceStaleError(SpeechError):
    """The pinned Hugging Face revision/file for a whisper.cpp model is gone."""

    code = "QUILL-SPEECH-WHISPER-DL-404"


class WhisperModelChecksumError(SpeechError):
    """The downloaded whisper.cpp model file did not match its pinned sha256."""

    code = "QUILL-SPEECH-WHISPER-DL-CHK"


class WhisperModelDownloadNetworkError(SpeechError):
    """A whisper.cpp model download failed for a network/connectivity reason."""

    code = "QUILL-SPEECH-WHISPER-DL-NET"


def _download_to_file(
    info: SpeechModelInfo, target: Path, progress: ProgressCallback | None
) -> None:
    """Fetch a whisper.cpp GGML file from QUILL's own assets-v1 mirror.

    QUILL no longer contacts Hugging Face: every offered model is re-hosted on the
    ``assets-v1`` release and downloaded + SHA-256-verified through the shared
    download core. The only unmirrored model is ``large-v3`` (~3 GB, above
    GitHub's 2 GiB/file release-asset limit); selecting it raises a clear
    manual-install message instead of a network call.

    GATE-9 / network-egress: the only outbound call is the shared, verified
    ``release_assets`` download; it runs only on an explicit user "download model"
    action and is blocked in Safe Mode by the caller.
    """
    from quill.core.release_assets import ReleaseAssetError
    from quill.core.speech import model_mirrors

    mirror = model_mirrors.mirror_for(PROVIDER_ID, info.id)
    if mirror is None:
        raise WhisperModelReferenceStaleError(_manual_install_message(info, target))
    try:
        model_mirrors.fetch_mirror_file(
            mirror, target, progress=progress, label=f"Downloading {info.display_name}..."
        )
    except ReleaseAssetError as exc:
        raise WhisperModelDownloadNetworkError(
            f"The model download failed: check your connection and retry. ({exc})"
        ) from exc


def _manual_install_message(info: SpeechModelInfo, target: Path) -> str:
    """Guidance for a model too large to auto-download (only ``large-v3`` today)."""
    return (
        f"The '{info.display_name}' model is too large to download automatically "
        f"(about {info.approximate_size_mb} MB, over the hosting size limit). "
        f"To use it, obtain the file '{target.name}' from the whisper.cpp model "
        f"distribution and place it in:\n  {target.parent}\n"
        "Smaller models (Tiny through Medium) download automatically."
    )


def _make_progress_tqdm(info: SpeechModelInfo, progress: ProgressCallback) -> type | None:
    """Build a tqdm subclass forwarding Hugging Face byte progress to *progress*.

    Mirrors :func:`quill.core.speech.providers.fasterwhisper._make_progress_tqdm`
    for this provider's single-file downloads.
    """
    try:
        from tqdm.auto import tqdm as _BaseTqdm  # type: ignore[import-untyped]
    except Exception:  # noqa: BLE001 - no tqdm means we simply skip byte progress
        return None

    total_bytes = max(1, int(info.approximate_size_mb) * 1024 * 1024)
    shared = {"done": 0}

    class _ProgressTqdm(_BaseTqdm):  # type: ignore[misc, valid-type]
        def __init__(self, *args: object, **kwargs: object) -> None:
            # QUILL's bundled quill.exe is a windowed pythonw.exe with no
            # console, so sys.stderr is None there -- tqdm's own default
            # write target for its bar rendering. We report progress
            # ourselves via progress() below and never need tqdm's own bar,
            # so give it a real sink instead of crashing on "'NoneType'
            # object has no attribute 'write'" (the whisper.cpp download
            # failure this guards against).
            kwargs.setdefault("file", io.StringIO())
            super().__init__(*args, **kwargs)  # type: ignore[no-untyped-call]

        def update(self, n: float | None = 1) -> bool | None:
            shared["done"] += int(n or 0)
            fraction = 0.02 + 0.95 * min(shared["done"] / total_bytes, 1.0)
            progress(min(fraction, 0.99), f"Downloading {info.display_name}...")
            return super().update(n)  # type: ignore[no-any-return]

    return _ProgressTqdm
