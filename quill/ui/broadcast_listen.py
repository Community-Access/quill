"""Broadcast live: Who is listening, and Hear the broadcast (drop.md G10 and G3).

Shared by QUILL Studio and QUILL Capture, beside :mod:`quill.ui.broadcast_live`.

* **Who is listening** asks every server still live for its public listener
  count -- Icecast's status page, SHOUTcast's ``7.html`` -- and says the total
  and, with several servers, each one. No password goes with the question.
* **Hear the broadcast** plays exactly what listeners hear on the output chosen
  under *Hear the broadcast on* in the Go Live window (headphones; speakers
  next to the microphone feed back). It follows Mute everything public, and
  pressing it again stops it.
"""

from __future__ import annotations

from typing import Any

__all__ = ["BroadcastListenMixin"]

_NOTHING = "Nothing is being broadcast."


class BroadcastListenMixin:
    """The two commands; the host supplies ``_live``, ``_announce`` and ``_task_manager``."""

    def who_is_listening(self) -> None:
        stream = getattr(self, "_live", None)
        if stream is None:
            self._announce(_NOTHING)  # type: ignore[attr-defined]
            return
        from quill.core.streaming_targets import describe_target

        live = [
            (c.settings, c.name or describe_target(c.settings, index))
            for index, c in enumerate(stream.connections)
            if not c.ended
        ]
        if not live:
            self._announce("No server is taking the show right now.")  # type: ignore[attr-defined]
            return

        if getattr(self, "_asking_listeners", False):
            return  # one question at a time: a second press would answer twice
        self._asking_listeners = True
        # The wait can be seconds; the status bar says so, quietly (GATE-13).
        self._broadcast_status("Asking who is listening...")  # type: ignore[attr-defined]

        def work(**_kwargs: Any) -> str:
            from quill.core.streaming_listeners import listeners_sentence
            from quill.platform.windows.live_listeners import fetch_listeners

            return listeners_sentence([fetch_listeners(target, name) for target, name in live])

        def done(sentence: str) -> None:
            self._asking_listeners = False
            self._announce(sentence)  # type: ignore[attr-defined]

        self._task_manager.submit(  # type: ignore[attr-defined]
            "Ask who is listening",
            work,
            on_success=lambda _task, sentence: done(sentence),
            on_failure=lambda _task, error: done(f"Could not ask who is listening: {error}"),
            ui_lifetime=self._broadcast_lifetime(),  # type: ignore[attr-defined]
        )

    def hear_broadcast(self, *, from_button: bool = False) -> None:
        stream = getattr(self, "_live", None)
        if stream is None:
            self._announce(_NOTHING)  # type: ignore[attr-defined]
            return
        if getattr(self, "_switching_hearing", False):
            return  # the last press is still opening or closing the device
        stopping = bool(stream.monitoring)
        device = "" if stopping else stream.settings.monitor_device
        if not stopping and not device:
            self._announce(  # type: ignore[attr-defined]
                "Choose your headphones under Hear the broadcast on, in the Go Live window, "
                "before going live. Speakers next to the microphone would echo."
            )
            return
        self._switching_hearing = True

        def work(**_kwargs: Any) -> str:
            # Opening or closing a sound device can take seconds (a Bluetooth
            # headset), so never on the UI thread, where the reader is waiting.
            return stream.set_monitor(device) or ""

        def done(problem: str) -> None:
            self._switching_hearing = False
            if problem:
                self._announce(f"The broadcast cannot be heard on {device}: {problem}")  # type: ignore[attr-defined]
                return
            status = getattr(self, "_live_status", None)
            if status:
                status.set_hearing(not stopping)
            if not from_button:
                self._announce(  # type: ignore[attr-defined]
                    "Stopped hearing the broadcast."
                    if stopping
                    else f"Hearing the broadcast on {device}."
                )

        self._task_manager.submit(  # type: ignore[attr-defined]
            "Hear the broadcast",
            work,
            on_success=lambda _task, problem: done(problem),
            on_failure=lambda _task, error: done(str(error) or "it did not open."),
            ui_lifetime=self._broadcast_lifetime(),  # type: ignore[attr-defined]
        )
