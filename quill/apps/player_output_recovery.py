"""Player-only output recovery over the family's existing device policy.

An explicit output is a preference, not permission to start on a different
card. Route requests settle before playback can start. A device-loss response
never seeks, changes the queue, or resumes by itself. Hardware detection is a
best-effort observation; this does not promise an OS will never briefly reroute.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.audio_device_policy import DeviceFallbackPolicy, device_transition
from quill.ui.audio.output_routing import set_engine_output_device

POLICY_KEY = "output_loss_policy"
POLICIES = ("pause", "wait", "fallback")


def saved_policy() -> str:
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

    value = read_device_pref(MEDIA_PLAYER_PREFS, POLICY_KEY)
    return value if value in POLICIES else "pause"


def choose_policy(host: Any) -> None:
    import wx

    from quill.ui.dialog_contract import _install_context_help
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref
    from quill.ui.modal_stack import parent_window

    labels = [
        "Pause and let me choose or retry the output",
        "Wait for the selected device, then let me press Play",
        "Use the system default if available, then let me press Play",
    ]
    with wx.SingleChoiceDialog(  # dialog_button_contract: exempt
        parent_window(host.frame),
        "When the selected output device becomes unavailable, what should Player do?",
        "Audio Output Recovery",
        labels,
    ) as dialog:
        dialog.SetHelpText(
            "Choose Pause, Wait for the selected device, or explicitly permit the system "
            "default as a fallback. Recovery never starts playback on its own."
        )
        _install_context_help(dialog)
        dialog.SetSelection(POLICIES.index(saved_policy()))
        if dialog.ShowModal() != wx.ID_OK:
            return
        value = POLICIES[dialog.GetSelection()]
    save_device_pref(MEDIA_PLAYER_PREFS, POLICY_KEY, value)
    host._player.output_recovery.policy = value
    host._announce("Audio output recovery: " + labels[POLICIES.index(value)] + ".")


def _engine_device(engine: Any) -> str | None:
    reader = getattr(engine, "audio_device", None)
    try:
        return str(reader() if callable(reader) else reader) if reader is not None else None
    except Exception:  # noqa: BLE001 - a failed device readback is not proof of routing
        return None


class OutputRecovery:
    """A small UI-thread state machine with injected transport and device IO."""

    def __init__(
        self,
        preferred: str,
        *,
        engine: Callable[[], Any],
        pause: Callable[[], None],
        announce: Callable[[str], None],
        policy: str = "pause",
    ) -> None:
        self.preferred = preferred.strip()
        self.policy = policy if policy in POLICIES else "pause"
        self.active = ""
        self.state = "checking" if self.preferred else "ready"
        self._engine = engine
        self._pause = pause
        self._announce = announce
        self._generation = 0
        self._closed = False
        self._last_message = ""
        self._routed_engine: Any = None
        self._default_id = ""

    @property
    def closed(self) -> bool:
        return self._closed

    def probe_ticket(self) -> int:
        return self._generation

    def close(self) -> None:
        self._closed = True
        self._generation += 1

    def report(self, message: str) -> None:
        if message != self._last_message:
            self._last_message = message
            self._announce(message)

    def status(self) -> str:
        return {
            "checking": "Checking selected output",
            "routing": "Changing output; playback held",
            "ready": "",
            "missing": "Selected output unavailable; press Audio Output Device to retry",
            "waiting": "Waiting for selected output",
            "fallback": "System default output; preferred device unavailable",
            "unverified": "Could not verify selected output",
        }[self.state]

    def may_play(self) -> bool:
        if self._closed:
            return False
        if not self.preferred and self.state == "ready":
            return True  # explicitly OS-managed route, as before
        if self.state in ("ready", "fallback") and self._routed_engine is self._engine():
            if _engine_device(self._engine()) == self.active:
                return True
        self.report(self.status() or "Selected output not verified. Retry Audio Output Device.")
        return False

    def select(self, device: str, completed: Callable[[bool], None]) -> None:
        """Explicit picker selection wins over every previous pending recovery."""
        if not self._hold_playback():
            completed(False)
            return
        self._request(device, "ready", completed=lambda ok: self._selected(ok, device, completed))

    def _hold_playback(self) -> bool:
        try:
            self._pause()
            return True
        except Exception:  # noqa: BLE001 - do not move audio if it could not be paused
            self.state = "unverified"
            self.report(
                "Could not pause playback safely. Stop playback before changing the output."
            )
            return False

    def _selected(self, ok: bool, device: str, completed: Callable[[bool], None]) -> None:
        if ok:
            self.preferred = device
        completed(ok)

    def _request(
        self, device: str, success_state: str, completed: Callable[[bool], None] | None = None
    ) -> None:
        if self._closed:
            return
        self._generation += 1
        generation = self._generation
        engine = self._engine()
        self.state = "routing"

        def done(ok: bool) -> None:
            if self._closed or generation != self._generation or engine is not self._engine():
                return
            ok = ok and _engine_device(engine) == device
            self.state = success_state if ok else "missing"
            if ok:
                self.active = device
                self._routed_engine = engine
                self._last_message = ""
                self._default_id = ""
            if completed is not None:
                completed(ok)
            elif ok:
                self.report(
                    "Output is ready. Press Play to continue."
                    if success_state == "ready"
                    else "System default output is ready. Press Play to continue."
                )
            else:
                self.report("Could not verify the selected output. Playback remains paused.")

        try:
            request = getattr(engine, "request_audio_device", None)
            if callable(request):
                request(device, done)
            else:
                done(set_engine_output_device(engine, device))
        except Exception:  # noqa: BLE001 - an unavailable backend must not authorize playback
            done(False)

    def observe_default(self, endpoint: str) -> None:
        """Notice Windows' default-role changes; do not claim the per-app route."""
        if self._closed or not endpoint or (self.preferred and self.state != "fallback"):
            return
        changed = bool(self._default_id and self._default_id != endpoint)
        self._default_id = endpoint
        if changed:
            if self._hold_playback():
                self._last_message = ""
                self.report("Windows default output changed. Press Play to continue.")

    def observe(
        self,
        devices: set[str] | None,
        *,
        ticket: int | None = None,
        default_available: bool = False,
    ) -> None:
        """Use a fresh endpoint list; None means the query failed, not all devices lost."""
        if (
            self._closed
            or not self.preferred
            or self.state == "routing"
            or (ticket is not None and ticket != self._generation)
        ):
            return
        if self.state == "fallback":
            # Fallback was explicitly selected by policy. Do not move a listener
            # back from it without a new explicit command.
            if self._routed_engine is self._engine():
                return
            if not self._hold_playback():
                return
            self.state = "checking"
        if devices is None:
            if self.state != "unverified" and self._hold_playback():
                self.state = "unverified"
                self.report("Could not verify the selected output. Playback paused.")
            return
        available = self.preferred.casefold() in {name.casefold() for name in devices}
        if available:
            if self.state == "ready":
                if (
                    self._routed_engine is self._engine()
                    and _engine_device(self._engine()) == self.active
                ):
                    return
                if not self._hold_playback():
                    return
            if self.state == "missing" and self.policy == "pause":
                self.report(
                    "Selected output is available again. Choose Audio Output Device to retry."
                )
                return
            self._request(self.preferred, "ready")
            return
        if self.state in ("missing", "waiting"):
            return
        if not self._hold_playback():
            return
        policy = DeviceFallbackPolicy(
            missing_device=self.policy, wait_on_original=self.policy == "wait"
        )
        action, message = device_transition(
            policy,
            route_kind="output",
            original_available=False,
            fallback_available=default_available,
        )
        self.state = "waiting" if action == "wait" else "missing"
        if action == "fallback":
            self.report("Selected output unavailable; playback paused while trying system default.")
            self._request("", "fallback")
        else:
            self.report(message)
