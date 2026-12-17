"""Encode a verified HWND feed; fallback to any broader source is forbidden."""

from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path

from quill.core.capture_window_group import WindowIdentity
from quill.core.demo_recording import DemoPlan, DemoRecordingError
from quill.core.demo_recording_ffmpeg import _encode_args, _video_filters
from quill.platform.windows.demo_media import FFmpegProcess
from quill.platform.windows.isolated_capture import IsolatedWindowFeed


def isolated_capture_command(
    ffmpeg: str, plan: DemoPlan, output: Path, *, width: int, height: int, encoder: str
) -> list[str]:
    """No HWND or desktop is passed to FFmpeg: it encodes only our raw pipe."""
    return [
        ffmpeg,
        "-hide_banner",
        "-y",
        "-nostdin",
        "-loglevel",
        "info",
        "-stats_period",
        "0.5",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgra",
        "-video_size",
        f"{width}x{height}",
        "-framerate",
        str(plan.fps),
        "-i",
        "pipe:0",
        "-vf",
        _video_filters(plan, hw_download=False),
        *_encode_args(plan, encoder, preset="ultrafast"),
        "-an",
        "-f",
        "matroska",
        str(output),
    ]


class IsolatedWindowEncoder(FFmpegProcess):
    """FFmpegProcess-compatible writer with a one-frame source buffer.

    A monotonic recording clock fixes the output cadence. If encoding falls
    behind, the source still holds at most the latest frame; missed ticks are
    counted rather than queued in memory. A resized or closed handle ends the
    segment and closes the input so FFmpeg can keep the captured video.
    """

    def __init__(
        self,
        ffmpeg: str,
        plan: DemoPlan,
        output: Path,
        *,
        identity: WindowIdentity,
        encoder: str,
        log_path: Path | None = None,
        feed: IsolatedWindowFeed | None = None,
    ) -> None:
        super().__init__([], log_path=log_path)
        self.ffmpeg = ffmpeg
        self.plan = plan
        self.output = output
        self.encoder = encoder
        self.feed = feed if feed is not None else IsolatedWindowFeed(identity)
        self.stop_feed = threading.Event()
        self.writer: threading.Thread | None = None
        self.missed_ticks = 0

    def launch(self) -> None:
        self.feed.start()
        deadline = time.monotonic() + 3.0
        try:
            while (first := self.feed.latest()) is None:
                if time.monotonic() >= deadline or self.feed.closed.wait(0.025):
                    raise DemoRecordingError(
                        "The selected window did not supply an isolated frame."
                    )
            self.command = isolated_capture_command(
                self.ffmpeg,
                self.plan,
                self.output,
                width=first.width,
                height=first.height,
                encoder=self.encoder,
            )
            super().launch()
            self.writer = threading.Thread(
                target=self._write_frames,
                args=(first.width, first.height),
                daemon=True,
                name="quill-isolated-frame-encoder",
            )
            self.writer.start()
        except Exception:
            self.feed.stop()
            if self.child is not None:
                self.child.kill()
                self.child.wait()
            raise

    def _write_frames(self, width: int, height: int) -> None:
        child = self.child
        assert child is not None and child.stdin is not None
        interval = 1 / self.plan.fps
        next_frame = time.monotonic()
        try:
            while not self.stop_feed.is_set():
                frame = self.feed.latest()
                if frame is None:
                    self.tail.append(
                        "The selected window closed or stopped supplying isolated video."
                    )
                    break
                if (frame.width, frame.height) != (width, height):
                    self.tail.append(
                        "The selected window resized; recording ended without changing sources."
                    )
                    break
                child.stdin.write(frame.pixels)
                child.stdin.flush()
                next_frame += interval
                now = time.monotonic()
                if next_frame < now:
                    missed = int((now - next_frame) / interval) + 1
                    self.missed_ticks += missed
                    next_frame += missed * interval
                self.stop_feed.wait(max(0.0, next_frame - now))
        except (OSError, ValueError):
            self.tail.append("The isolated video encoder stopped accepting frames.")
        finally:
            try:
                child.stdin.close()
            except OSError:
                pass
            self.feed.stop()

    def stop(self, timeout: float = 10.0) -> int | None:
        self._stopping = True
        self.stop_feed.set()
        if self.child is None:
            self.feed.stop()
            return None
        child = self.child
        try:
            child.wait(timeout)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(3)
        if self.writer is not None:
            self.writer.join(1)
        for reader in self._threads:
            reader.join(1)
        # The stderr reader owns the log and closes it when FFmpeg's last
        # diagnostics are written (#3421); closing it here raced that reader.
        return child.poll()

    def kill(self) -> None:
        self.stop_feed.set()
        super().kill()
