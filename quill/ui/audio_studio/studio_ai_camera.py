"""Describe from Camera in QUILL Studio (Ctrl+Alt+C, AI menu; issue #2285).

Hold a letter, a parcel label or a packet up to the camera and hear what it
says. Nothing reaches the camera until every step has said yes: Safe Mode and
AI Off, the capability gate and the first-picture consent
(``_choose_vision_connection``, as Describe a Picture), then which camera and
the question asked **every** time, No the default. The capture cue, the time
limits, the shutter sound and the Save the Picture button come from
:mod:`quill.ui.camera_describe`, the same code QuillBeacon runs.

The picture is described through Describe a Picture's own request
(``_studio_describe_bytes``) with the camera's question, and kept in memory as
the last picture described, so Describe Again (Ctrl+Alt+F5) can ask about it in
another style. It reaches the disk only through Save the Picture.

Mixed into ``StudioAiMixin`` beside :mod:`studio_ai_features`, so the adapter
keeps having no command of its own.
"""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

__all__ = ["StudioCameraMixin"]


class StudioCameraMixin:
    """Describe from Camera. Mixed in through ``StudioAiMixin``."""

    def cmd_studio_describe_camera(self) -> None:
        """Describe from Camera (Ctrl+Alt+C): one picture from the camera, described."""
        route = self._choose_vision_connection()  # type: ignore[attr-defined]
        if route is None:
            return  # Safe Mode, AI Off, a connection that cannot see, or no consent
        from quill.ui import camera_describe

        camera = camera_describe.choose_camera(self)
        if camera is None:
            return
        if not camera_describe.ask_to_take(self, camera.label, route.host or route.name):
            self._announce("The camera stayed off. Nothing was sent.")  # type: ignore[attr-defined]
            return
        camera_describe.take_in_background(
            self,
            camera,
            submit=self._studio_camera_submit,
            call_after=_call_after,
            on_picture=lambda data: self._studio_describe_camera_picture(data, route),
        )

    def _studio_describe_camera_picture(self, data: bytes, route: Any) -> None:
        """The picture is in memory: ask about it with the camera's question."""
        from quill.core.ai.app_requests import camera_picture_question
        from quill.ui import camera_describe

        if self._safe_mode or self._studio_picture_route() != route:  # type: ignore[attr-defined]
            self._announce(  # type: ignore[attr-defined]
                "Permission or the selected connection changed. Nothing was sent."
            )
            return
        # Kept for Describe Again (studio_ai_pictures), in memory, this session only.
        self._studio_last_picture = (data, None, camera_describe.CAMERA_TITLE)
        self._studio_last_answers = []
        scratch = Path(tempfile.mkdtemp(prefix="quill-studio-camera-"))
        try:
            self._studio_describe_bytes(  # type: ignore[attr-defined]
                data,
                scratch,
                None,
                route,
                question=camera_picture_question(),
                deliver=lambda answer: self._studio_camera_answer(answer, data),
            )
        except Exception:
            shutil.rmtree(scratch, ignore_errors=True)
            raise

    def _studio_camera_answer(self, answer: str, data: bytes) -> None:
        from quill.core.ai.connection_caps import CONNECTION_NAMES
        from quill.ui import camera_describe

        connection = str(getattr(self._ai_service(), "connection_in_use", "") or "")  # type: ignore[attr-defined]
        name = CONNECTION_NAMES.get(connection, connection)
        self._studio_last_answers = [(f"Describe from Camera, {name}", answer)]
        camera_describe.show_camera_answer(self, answer, data)

    def _studio_camera_submit(
        self,
        name: str,
        work: Callable[..., bytes],
        on_success: Callable[[bytes], None],
        on_failure: Callable[[BaseException], None],
    ) -> None:
        """The camera's work on Studio's task manager, answered on the UI thread."""
        del name  # the task manager names the task in words
        self._task_manager.submit(  # type: ignore[attr-defined]
            "Take a picture with the camera",
            work,
            on_success=lambda _task, data: on_success(data),
            on_failure=lambda _task, error: on_failure(error),
            ui_lifetime=self._demo_lifetime(),  # type: ignore[attr-defined]
        )


def _call_after(func: Any, *args: Any) -> None:
    """Back to the UI thread from the camera's worker (straight through with no app)."""
    import wx

    if wx.GetApp() is not None:
        wx.CallAfter(func, *args)
    else:
        func(*args)
