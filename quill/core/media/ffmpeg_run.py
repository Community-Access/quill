"""The one way QUILL runs a short-lived ``ffmpeg`` / ``ffprobe`` process.

Before this module, each audio call site wrapped ``run_subprocess_safely`` in
its own ``except OSError``.  A timeout is ``subprocess.TimeoutExpired``, which
is not an ``OSError``, so it escaped every fallback ("save the WAV instead",
"polish must never sink a book") as a raw exception (#2373, family #3865).

:func:`run_ffmpeg` is the shared contract:

- argv only, never a shell, through :mod:`quill.stability.safe_subprocess`
  (``CREATE_NO_WINDOW``, a timeout on every call);
- a timeout and a launch failure both raise :class:`FfmpegRunError`, one coded
  exception the caller maps to its own error type;
- ``stderr`` is bounded to its tail, because ffmpeg is chatty and a multi-hour
  file must not put megabytes of log into an error message.  The tail is what
  carries the failure reason and the ``loudnorm`` JSON.
"""

from __future__ import annotations

import subprocess
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from quill.core.error_codes import CodedError

#: Default cap on the stderr text kept from a run (the tail is kept).
DEFAULT_STDERR_LIMIT = 256 * 1024


class FfmpegRunError(CodedError):
    """ffmpeg/ffprobe could not be run to completion (timeout or launch failure)."""

    code = "QUILL-MEDIA-FFMPEG-RUN-FAILED"

    def __init__(self, message: str, *, timed_out: bool = False) -> None:
        super().__init__(message)
        self.reason = message
        self.timed_out = timed_out


@dataclass(frozen=True)
class FfmpegRun:
    """The outcome of one finished process."""

    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    def detail(self, limit: int = 300) -> str:
        """The last *limit* characters of stderr, for an error message."""
        return (self.stderr or "").strip()[-limit:]


def _tail(text: str | None, limit: int) -> str:
    if not text:
        return ""
    return text if len(text) <= limit else text[-limit:]


def run_ffmpeg(
    args: Sequence[str],
    *,
    timeout_seconds: float,
    cwd: str | None = None,
    stderr_limit: int = DEFAULT_STDERR_LIMIT,
) -> FfmpegRun:
    """Run *args* and return the finished process, or raise :class:`FfmpegRunError`.

    A non-zero exit is **not** an error here: the caller decides what a failed
    encode means.  Only "could not run" and "took too long" raise.
    """
    from quill.stability.safe_subprocess import run_subprocess_safely

    try:
        if cwd is None:
            completed = run_subprocess_safely(args, timeout_seconds=timeout_seconds)
        else:
            completed = run_subprocess_safely(args, timeout_seconds=timeout_seconds, cwd=cwd)
    except subprocess.TimeoutExpired as exc:
        raise FfmpegRunError(
            f"ffmpeg took longer than {int(timeout_seconds)} seconds and was stopped.",
            timed_out=True,
        ) from exc
    except OSError as exc:
        raise FfmpegRunError(f"Could not run ffmpeg: {exc}") from exc
    return FfmpegRun(
        returncode=getattr(completed, "returncode", 0),
        stdout=getattr(completed, "stdout", None) or "",
        stderr=_tail(getattr(completed, "stderr", None), stderr_limit),
    )


def run_ffmpeg_cancellable(
    args: Sequence[str],
    *,
    timeout_seconds: float,
    cancelled: Callable[[], bool],
    poll_seconds: float = 0.1,
) -> FfmpegRun | None:
    """:func:`run_ffmpeg` that gives up the moment *cancelled* turns true.

    Returns ``None`` when it was cancelled (the process is killed and reaped),
    so a superseded chapter preview stops decoding instead of running on for
    seconds with nobody listening.  Errors are the same as :func:`run_ffmpeg`.
    """
    from quill.stability.safe_subprocess import spawn_subprocess_safely

    try:
        proc = spawn_subprocess_safely(args)
    except (OSError, ValueError) as exc:
        raise FfmpegRunError(f"Could not run ffmpeg: {exc}") from exc
    deadline = time.monotonic() + timeout_seconds
    try:
        while True:
            if cancelled():
                proc.kill()
                proc.communicate()
                return None
            try:
                out, err = proc.communicate(timeout=poll_seconds)
            except subprocess.TimeoutExpired:
                if time.monotonic() >= deadline:
                    proc.kill()
                    proc.communicate()
                    raise FfmpegRunError(
                        f"ffmpeg took longer than {int(timeout_seconds)} seconds and was stopped.",
                        timed_out=True,
                    ) from None
                continue
            return FfmpegRun(
                returncode=proc.returncode,
                stdout=(out or b"").decode("utf-8", "replace"),
                stderr=_tail((err or b"").decode("utf-8", "replace"), DEFAULT_STDERR_LIMIT),
            )
    finally:
        if proc.poll() is None:
            proc.kill()
