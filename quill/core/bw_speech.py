from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.paths import app_data_dir

FAST_WHISPER_REQUIREMENT = "faster-whisper>=1.2.1,<2"

_ProgressCallback = Callable[[int, int], None]


@dataclass(frozen=True, slots=True)
class SpeechModelSpec:
    id: str
    name: str
    family: str
    repo_id: str
    approx_size_gb: float
    min_ram_gb: int
    min_vram_gb: int
    description: str
    phased: bool = True


_WHISPER_MODELS: tuple[SpeechModelSpec, ...] = (
    SpeechModelSpec(
        id="whisper-tiny",
        name="Whisper Tiny",
        family="whisper",
        repo_id="Systran/faster-whisper-tiny",
        approx_size_gb=0.08,
        min_ram_gb=2,
        min_vram_gb=0,
        description="Fastest startup and lowest hardware demand.",
    ),
    SpeechModelSpec(
        id="whisper-base",
        name="Whisper Base",
        family="whisper",
        repo_id="Systran/faster-whisper-base",
        approx_size_gb=0.15,
        min_ram_gb=2,
        min_vram_gb=0,
        description="Balanced default for most systems.",
    ),
    SpeechModelSpec(
        id="whisper-small",
        name="Whisper Small",
        family="whisper",
        repo_id="Systran/faster-whisper-small",
        approx_size_gb=0.48,
        min_ram_gb=4,
        min_vram_gb=2,
        description="Higher accuracy on modern laptops and desktops.",
    ),
    SpeechModelSpec(
        id="whisper-large-v3-turbo",
        name="Whisper Large v3 Turbo",
        family="whisper",
        repo_id="Systran/faster-whisper-large-v3-turbo",
        approx_size_gb=1.7,
        min_ram_gb=8,
        min_vram_gb=4,
        description="Best quality-speed tradeoff for strong hardware.",
    ),
)


def speech_models_dir() -> Path:
    path = app_data_dir() / "speech-models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def whisper_cache_dir() -> Path:
    path = speech_models_dir() / "faster-whisper-cache"
    path.mkdir(parents=True, exist_ok=True)
    return path


def list_models() -> list[SpeechModelSpec]:
    return list(_WHISPER_MODELS)


def get_model(model_id: str) -> SpeechModelSpec | None:
    for spec in list_models():
        if spec.id == model_id:
            return spec
    return None


def model_path(spec: SpeechModelSpec) -> Path:
    if spec.family == "whisper":
        cache_key = spec.repo_id.replace("/", "--")
        return whisper_cache_dir() / f"models--{cache_key}"
    return speech_models_dir() / spec.id


def is_downloaded(spec: SpeechModelSpec) -> bool:
    path = model_path(spec)
    if not path.exists():
        return False
    if spec.family == "whisper":
        snapshots_dir = path / "snapshots"
        if not snapshots_dir.exists():
            return False
        # A snapshot folder appears as soon as a download *starts*; only a
        # non-empty weight file says it finished (#4694 row 10).
        try:
            return any(
                child.is_dir() and _has_weights(child / "model.bin")
                for child in snapshots_dir.iterdir()
            )
        except OSError:
            return False
    return path.exists() and path.is_dir()


def _has_weights(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def downloaded_model_ids() -> set[str]:
    return {spec.id for spec in list_models() if is_downloaded(spec)}


def _windows_memory_status() -> tuple[int, int]:
    """``(total, available)`` physical memory in bytes, from GlobalMemoryStatusEx."""
    import ctypes

    class _MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    stat = _MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
        raise OSError("GlobalMemoryStatusEx failed")
    return int(stat.ullTotalPhys), int(stat.ullAvailPhys)


def available_ram_gb() -> float | None:
    """Physical memory free right now, in GB, or ``None`` where it is not read.

    Total memory says what a computer *has*; this says what dictation can have
    *now*, beside Windows, the screen reader and whatever else is open -- on an
    8 GB laptop that is often two or three (2026-10-22). Windows only; other
    platforms answer ``None`` and the advice falls back to the total.
    """
    if not sys.platform.startswith("win"):
        return None
    try:
        return float(_windows_memory_status()[1]) / (1024**3)
    except (OSError, AttributeError, ValueError):
        return None


def total_ram_gb() -> float:
    if sys.platform.startswith("win"):
        try:
            total = float(_windows_memory_status()[0]) / (1024**3)
        except (OSError, AttributeError, ValueError):
            total = 0.0
        # A failed or zeroed probe falls through to the conservative default.
        return total if total > 0 else 8.0
    if sys.platform == "darwin":
        # macOS: query total physical memory via sysctl. Falling through to the
        # flat 8.0 default fed every Mac wrong Whisper model recommendations
        # regardless of actual RAM.
        from quill.stability.safe_subprocess import run_subprocess_safely

        try:
            result = run_subprocess_safely(["sysctl", "-n", "hw.memsize"], timeout_seconds=5.0)
            bytes_total = int(result.stdout.strip())
            return float(bytes_total) / (1024**3)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            pass
    # Unknown platform: fall back to a conservative 8.0 GB estimate rather than
    # guessing, so model recommendations stay on the small side.
    return 8.0


_gpu_probe_cache: bool | None = None


def _resolve_nvidia_smi() -> str | None:
    """Resolve ``nvidia-smi`` to an absolute path, never a CWD-relative one.

    On Windows ``shutil.which`` searches the current directory, so a planted
    ``nvidia-smi.exe`` in the working directory could be launched. Prefer the
    real System32 binary; otherwise accept a PATH hit only when it is absolute
    (``shutil.which`` returns a relative ``.\\nvidia-smi.exe`` for a CWD match,
    which is rejected here).
    """
    if sys.platform.startswith("win"):
        system_root = os.environ.get("SystemRoot") or os.environ.get("windir") or r"C:\Windows"
        candidate = Path(system_root) / "System32" / "nvidia-smi.exe"
        if candidate.exists():
            return str(candidate)
    found = shutil.which("nvidia-smi")
    if found is None:
        return None
    return found if Path(found).is_absolute() else None


def has_nvidia_gpu() -> bool:
    """Detect an NVIDIA GPU via ``nvidia-smi``.

    #866/#870: this used to call bare ``subprocess.run`` with no timeout on
    every Speech Hub open, which could hang the UI thread indefinitely if
    ``nvidia-smi`` ever stalled (a stuck driver/service). It now goes through
    the project's timeout-enforcing ``run_subprocess_safely`` and caches the
    result for the process lifetime, since GPU presence can't change mid-session.
    """
    global _gpu_probe_cache
    if _gpu_probe_cache is not None:
        return _gpu_probe_cache
    cmd = _resolve_nvidia_smi()
    if not cmd:
        _gpu_probe_cache = False
        return _gpu_probe_cache
    from quill.stability.safe_subprocess import run_subprocess_safely

    try:
        result = run_subprocess_safely([cmd, "-L"], timeout_seconds=5.0)
    except (subprocess.TimeoutExpired, OSError):
        _gpu_probe_cache = False
        return _gpu_probe_cache
    _gpu_probe_cache = result.returncode == 0 and bool(result.stdout.strip())
    return _gpu_probe_cache


def _reset_gpu_probe_cache_for_tests() -> None:
    global _gpu_probe_cache
    _gpu_probe_cache = None


def recommended_model_id() -> str:
    ram = total_ram_gb()
    gpu = has_nvidia_gpu()
    if ram < 6:
        return "whisper-tiny"
    if ram < 10:
        return "whisper-base"
    if ram < 16:
        return "whisper-small"
    if gpu:
        return "whisper-large-v3-turbo"
    return "whisper-small"


def machine_guidance() -> str:
    ram = total_ram_gb()
    gpu = has_nvidia_gpu()
    return f"Detected RAM: {ram:.1f} GB. NVIDIA GPU detected: {'Yes' if gpu else 'No'}."


def free_disk_gb() -> float:
    usage = shutil.disk_usage(speech_models_dir())
    return usage.free / (1024**3)


def has_disk_capacity(spec: SpeechModelSpec, *, extra_buffer_gb: float = 1.0) -> bool:
    return free_disk_gb() >= (spec.approx_size_gb + extra_buffer_gb)


def faster_whisper_status() -> tuple[bool, str]:
    installed = importlib.util.find_spec("faster_whisper") is not None
    if installed:
        return True, "faster-whisper engine is installed and available."
    return (
        False,
        "faster-whisper engine is not installed. Install it in your active environment with "
        f"{FAST_WHISPER_REQUIREMENT}.",
    )


def _download_whisper_model(
    spec: SpeechModelSpec, progress: _ProgressCallback | None = None
) -> Path:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is required to acquire whisper models in this phase. "
            f"Install {FAST_WHISPER_REQUIREMENT} first."
        ) from exc

    if progress is not None:
        progress(0, 0)

    # Creating the model object triggers download into download_root if absent.
    # This is intentionally phase-1 infra only and does not run transcription.
    _ = WhisperModel(
        spec.repo_id,
        device="cpu",
        compute_type="int8",
        download_root=str(whisper_cache_dir()),
    )

    if progress is not None:
        progress(1, 1)

    path = model_path(spec)
    if not is_downloaded(spec):
        raise RuntimeError(
            "Whisper model download did not produce the expected local cache layout."
        )
    return path


def download_model(spec: SpeechModelSpec, progress: _ProgressCallback | None = None) -> Path:
    if spec.family != "whisper":
        raise RuntimeError("Only whisper model acquisition is supported.")
    if is_downloaded(spec):
        return model_path(spec)
    return _download_whisper_model(spec, progress=progress)


def remove_model(spec: SpeechModelSpec) -> bool:
    path = model_path(spec)
    if not path.exists():
        return False
    shutil.rmtree(path, ignore_errors=True)
    # ignore_errors hides a locked file; only a folder that is gone is removed (#2643).
    return not path.exists()


def remove_model_status(spec: SpeechModelSpec) -> str:
    """Remove *spec*'s download and say what happened, including a partial removal."""
    if not model_path(spec).exists():
        return f"Model was not downloaded: {spec.name}"
    if remove_model(spec):
        return f"Removed downloaded model {spec.name}"
    return (
        f"Could not remove all of {spec.name}: a file in it is in use. "
        "Close any program using it, then remove it again."
    )
