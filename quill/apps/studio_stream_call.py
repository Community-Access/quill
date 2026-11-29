"""Stream a call, from Broadcast live: the call, the soundboard and where each sound goes.

The window is :class:`quill.ui.studio_stream_call.StreamCallDialog` and the
logic is :mod:`quill.core.stream_call`. This mixin only gathers the programs
Windows lists, remembers the presenter's choices in ``studio-stream-call.json``
and plays the one test tone. Studio's own sounds are never a source in the
stream, so the test tone is heard by the presenter only.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from typing import Any

import wx

_FILE = "studio-stream-call.json"


def windows_build() -> int:
    """This Windows' build number, or 0 when it cannot be read."""
    version = getattr(sys, "getwindowsversion", None)
    return int(getattr(version(), "build", 0)) if version else 0


class StudioStreamCallMixin:
    def _call_prefs(self) -> dict[str, Any]:
        from quill.core.paths import app_data_dir
        from quill.core.storage import read_json

        data = read_json(app_data_dir() / _FILE, {})
        return data if isinstance(data, dict) else {}

    def _save_call_prefs(self, plan) -> None:
        from quill.core import storage
        from quill.core.paths import app_data_dir
        from quill.core.reported_save import save_reported

        path = app_data_dir() / _FILE
        document = {
            "version": 1,
            "roles": {p.source_id: p.role for p in plan.programs},
            "callers_hear_sounds": plan.callers_hear_sounds,
            "listen_to_cable": plan.listen_to_cable,
        }
        save_reported(
            "QUILL Studio's Stream a call choices",
            path,
            lambda: storage.write_json_atomic(path, document),
        )

    def _stream_call(self, current, sound: dict):
        """Run the Stream a call window; the new source rows, or None to leave them."""
        from quill.core.stream_call import apply_plan, plan_from_sources
        from quill.ui.studio_stream_call import StreamCallDialog

        saved = self._call_prefs()
        rows = list(current)
        build = windows_build()

        def build_plan(source_rows, plan=None):
            roles = (
                {p.source_id: p.role for p in plan.programs}
                if plan is not None
                else saved.get("roles") or {}
            )
            return plan_from_sources(
                source_rows,
                build=build,
                roles=roles if isinstance(roles, dict) else {},
                callers_hear_sounds=(
                    plan.callers_hear_sounds
                    if plan is not None
                    else bool(saved.get("callers_hear_sounds"))
                ),
                listen_to_cable=(
                    plan.listen_to_cable if plan is not None else bool(saved.get("listen_to_cable"))
                ),
            )

        def refresh(plan):
            fresh, found = self._stream_choices(rows)  # type: ignore[attr-defined]
            sound.update(found)
            rows[:] = fresh
            return replace(build_plan(rows, plan), microphone=plan.microphone)

        dialog = StreamCallDialog(
            self.frame,  # type: ignore[attr-defined]
            build_plan(rows),
            refresh=refresh,
            play_test=self._play_call_test_sound,
        )
        try:
            if self._show_modal_dialog(dialog, "Stream a call") != wx.ID_OK:  # type: ignore[attr-defined]
                return None
            plan = dialog.chosen()
        finally:
            dialog.Destroy()
        self._save_call_prefs(plan)
        chosen = apply_plan(rows, plan)
        names = [p.label for p in plan.programs if p.role != "out" and p.running]
        self._announce(  # type: ignore[attr-defined]
            "In the stream: " + (", ".join(names) if names else "no program") + "."
        )
        return chosen

    def _play_call_test_sound(self) -> None:
        from quill.core.stream_call import tone_wav

        try:
            import winsound

            winsound.PlaySound(tone_wav(), winsound.SND_MEMORY | winsound.SND_ASYNC)
        except Exception:  # noqa: BLE001 - no sound card is a sentence, not a crash
            self._announce("The test sound could not play.")  # type: ignore[attr-defined]
