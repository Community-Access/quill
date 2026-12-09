"""Describe from Camera in QuillBeacon (Ctrl+Alt+C, Assist menu; issue #2285).

Hold a letter, a parcel label or a packet up to the camera and hear what it
says. The order is the family's, and nothing reaches the camera until every
step has said yes:

1. Safe Mode and AI Off (``_ai_switched_on``): the camera never turns on.
2. The capability gate: a connection that cannot see is offered the switch
   (codex.md 10A.8), and nothing else happens.
3. The first-picture consent for the connection (10B.4), once.
4. Which camera, then the question asked **every** time, No the default
   (:func:`quill.ui.camera_describe.ask_to_take`).
5. The spoken capture cue, the time limits, the shutter sound and the picture,
   from :mod:`quill.ui.camera_describe` -- the same code QUILL Studio runs.

The picture goes through Describe a Saved Picture's own request
(``_beacon_describe_bytes``) with the camera's question, and the answer opens
in the AI Result window with **Save the Picture...**. It is not attached to a
beacon and not offered as a note: it was taken to be read, not filed. Nothing
is written to disk unless that button is pressed.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["BeaconCameraMixin"]


class BeaconCameraMixin:
    """Describe from Camera. Mixed in through ``BeaconAiFeaturesMixin``."""

    def cmd_beacon_describe_camera(self) -> None:
        """Describe from Camera (Ctrl+Alt+C): one picture from the camera, described."""
        if not self._ai_switched_on():  # type: ignore[attr-defined]  # Safe Mode, AI Off
            return
        if not self._ai_capable("pictures"):  # type: ignore[attr-defined]
            return  # nothing taken or sent; the switch was offered (10A.8)
        if not self._ai_ready():  # type: ignore[attr-defined]
            return
        from quill.core.ai.picture_consent import receiver
        from quill.ui import camera_describe
        from quill.ui.hosted_ai_picture_consent import ask_picture_consent

        service = self._ai_service()  # type: ignore[attr-defined]
        connection = str(service.connection_in_use or "")
        if not ask_picture_consent(self, connection):
            self._announce("Nothing was sent.")  # type: ignore[attr-defined]
            return
        camera = camera_describe.choose_camera(self)
        if camera is None:
            return
        provider = str(getattr(service, "own_key_provider", "") or "openai")
        if not camera_describe.ask_to_take(self, camera.label, receiver(connection, provider)):
            self._announce("The camera stayed off. Nothing was sent.")  # type: ignore[attr-defined]
            return
        camera_describe.take_in_background(
            self,
            camera,
            submit=self._beacon_camera_submit,
            call_after=self._beacon_ai_call_after,  # type: ignore[attr-defined]
            on_picture=lambda data: self._beacon_describe_camera_picture(data, connection),
        )

    def _beacon_describe_camera_picture(self, data: bytes, connection: str) -> None:
        """The picture is in memory: ask about it with the camera's question."""
        if not self:  # the window closed while the camera was on
            return
        from quill.core.ai.app_requests import camera_picture_question
        from quill.ui import camera_describe

        self._beacon_describe_bytes(  # type: ignore[attr-defined]
            "",
            data,
            "",
            connection,
            question=camera_picture_question(),
            deliver=lambda answer: camera_describe.show_camera_answer(self, answer, data),
        )

    def _beacon_camera_submit(
        self,
        name: str,
        work: Callable[..., bytes],
        on_success: Callable[[bytes], None],
        on_failure: Callable[[BaseException], None],
    ) -> None:
        """The camera's work on Beacon's daemon job, each answer back on the UI thread."""
        call_after: Any = self._beacon_ai_call_after  # type: ignore[attr-defined]

        def took(_name: str, data: Any) -> None:
            call_after(self._beacon_camera_alive, on_success, data)

        def failed(_name: str, error: BaseException) -> None:
            call_after(self._beacon_camera_alive, on_failure, error)

        self._beacon_ai_submit(name, work, took, failed)  # type: ignore[attr-defined]

    def _beacon_camera_alive(self, func: Callable[[Any], None], value: Any) -> None:
        if self:  # nothing to say into a window that has closed
            func(value)
