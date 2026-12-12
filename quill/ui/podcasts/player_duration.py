"""Optional source length for Cast's enhanced audio relay.

The player already polls for duration. Keep one task for the active episode
and read only a completed result. The worker holds no controller, window or
callback, so even a late answer for a reused URL cannot affect playback.
"""

from __future__ import annotations

from collections.abc import Callable

from quill.stability.task_manager import CancellationToken, QuillTask, TaskManager


class EpisodeDuration:
    """Bound concurrent probes and discard the outgoing episode's result."""

    def __init__(self) -> None:
        self.task: QuillTask | None = None
        self._pool: TaskManager | None = None
        self._closed = False

    def request(self, source: str, probe: Callable[[str], int]) -> None:
        if self.task is not None or self._closed:
            return  # seeks and live changes reuse this episode's pending or completed probe

        def measure(cancellation_token: CancellationToken, **_kwargs: object) -> int:
            if cancellation_token.is_cancelled():
                return 0
            try:
                return max(0, probe(source))
            except Exception:  # noqa: BLE001 - optional metadata, never log private source URLs
                return 0

        try:
            if self._pool is None:
                # One slow outgoing source should not stall the next episode.
                # Keep both probes out of the application's shared task pool.
                self._pool = TaskManager(max_workers=2)
            self.task = self._pool.submit("cast-episode-duration", measure)
        except RuntimeError:
            return  # no worker available, the relay can still play

    def milliseconds(self) -> int | None:
        """Use zero while pending and fall back to the engine when unavailable."""
        task = self.task
        if task is None or task.future.cancelled():
            return None
        if not task.future.done():
            return 0  # a previous engine length must never trigger a false finish
        return int(task.future.result()) or None

    def clear(self) -> None:
        previous, self.task = self.task, None
        if previous is not None and self._pool is not None:
            self._pool.cancel(previous.operation_id)

    def shutdown(self) -> None:
        self._closed = True
        self.clear()
        if self._pool is not None:
            self._pool.shutdown(wait=False, cancel_pending=True)
            self._pool = None
