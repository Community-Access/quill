"""The Player's guarded transport; Studio retains its existing PlayerPanel."""

from __future__ import annotations

import sys
import time
from typing import Any

from quill.apps.player_output_recovery import OutputRecovery, saved_policy
from quill.ui.audio_studio.player_panel import PlayerPanel
from quill.ui.off_thread import run_off_thread


class PlayerOutputPanel(PlayerPanel):
    """Use the normal transport with a non-blocking selected-output check."""

    def __init__(self, *args: Any, before_output_pause: Any = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._output_probe_pending = False
        self._output_probe_after = 0.0
        self._before_output_pause = before_output_pause
        self.output_recovery = OutputRecovery(
            self._output_device,
            engine=self.output_engine,
            pause=self._pause_for_output,
            announce=self._announce,
            policy=saved_policy(),
        )
        import wx

        panel_id = self.GetId()

        def retiring(event: Any) -> None:
            event.Skip()
            if event.GetId() == panel_id:
                self.output_recovery.close()

        self.Bind(wx.EVT_WINDOW_DESTROY, retiring)
        self._start_output_probe()

    def _pause_for_output(self) -> None:
        if self.is_playing():
            self.pause()
        if callable(self._before_output_pause):
            self._before_output_pause()

    def _start_output_probe(self) -> None:
        recovery = self.output_recovery
        if self._output_probe_pending or (sys.platform != "win32" and not recovery.preferred):
            return
        now = time.monotonic()
        if now < self._output_probe_after:
            return
        self._output_probe_after = now + 2.0
        self._output_probe_pending = True
        ticket = recovery.probe_ticket()
        preferred = recovery.preferred

        def work() -> tuple[set[str] | None, str]:
            # Fresh Windows endpoint enumeration rather than the cached picker
            # or a newly created libmpv handle. A failed/empty answer is unknown.
            default = ""
            if sys.platform == "win32":
                from quill.ui.audio.winrt_engine import list_audio_devices

                try:
                    from winrt.windows.media.devices import AudioDeviceRole, MediaDevice

                    default = str(
                        MediaDevice.get_default_audio_render_id(AudioDeviceRole.DEFAULT) or ""
                    )
                except Exception:  # noqa: BLE001 - unavailable default is not authorization
                    pass
            else:
                from quill.ui.radio.mpv_radio_engine import list_audio_devices
            rows = list_audio_devices() if preferred else []
            return ({name for name, _label in rows} if rows else None, default)

        def done(result: tuple[set[str] | None, str]) -> None:
            self._output_probe_pending = False
            devices, default = result
            if ticket == recovery.probe_ticket():
                recovery.observe_default(default or "")
                recovery.observe(devices, ticket=ticket, default_available=bool(default))

        try:
            run_off_thread(
                work,
                done,
                failed=lambda _error: done((None, "")),
                name="player-output-recovery",
                alive=lambda: not recovery.closed,
            )
        except Exception:  # noqa: BLE001 - keep the selected route unverified on worker failure
            done((None, ""))

    def apply_output_choice(self, name: str, completed: Any) -> None:
        self.output_recovery.select(name, completed)

    def output_device(self) -> str:
        recovery = getattr(self, "output_recovery", None)
        return recovery.preferred if recovery is not None else super().output_device()

    def _on_tick(self) -> None:
        self._start_output_probe()
        super()._on_tick()

    def play(self) -> None:
        if self.output_recovery.may_play():
            super().play()
        else:
            self._start_output_probe()

    def play_pause(self) -> None:
        if self.is_playing():
            self.pause()
        else:
            self.play()

    def play_chapter(self, index: int) -> None:
        if self.output_recovery.may_play():
            super().play_chapter(index)
        else:
            self._start_output_probe()

    def _on_engine_finished(self) -> None:
        # A backend reaching its end while a known route recovery is pending
        # must not move the playlist or start the following file.
        if self.output_recovery.may_play():
            super()._on_engine_finished()

    def shutdown(self) -> None:
        self.output_recovery.close()
        super().shutdown()
