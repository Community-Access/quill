"""QUILL Capture goes live: the Broadcast menu, on Studio's shared commands (2026-12-10).

Capture records on this computer; Broadcast sends the same kind of sound to
Icecast and SHOUTcast servers instead, to one server or several at once, with
a saved copy on this computer and titles for listeners. Everything is the
family's shared implementation (:class:`quill.ui.broadcast_live.BroadcastLiveMixin`,
the one QUILL Studio uses), so the Go Live window, its check, the live window,
the passwords in Windows Credential Manager and every spoken sentence are the
same in both apps. Only these hooks are Capture's:

* **Settings** live in ``capture-streams.json``, apart from Studio's, so each
  app remembers its own show; a server's password is shared, because it is
  kept by server and mount.
* **Recording or broadcasting, one at a time.** Both use the microphone and the
  same sounds, and the broadcast saves its own copy, so Capture refuses to go
  live while it records and its recording controls rest while it is live.
* **The saved copy** goes to Capture's save folder unless the window says
  otherwise.
* **Closing Capture while live** asks first, then ends the broadcast properly.

The menu sits before AI and Help. Its keys are Studio's (family rule 2):
Ctrl+Alt+Shift+G to go live, Z to mute everything public, E to end,
Ctrl+Alt+Shift+A for Who is listening and Alt+Shift+H to Hear the broadcast.
The stream's microphone starts as the one chosen in Capture's window, with its
channels and sound (drop.md B3).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.ui.broadcast_live import BroadcastLiveMixin

__all__ = ["BROADCAST_ROWS", "CaptureBroadcastMixin"]

#: The Broadcast menu: command id, label, handler name. Letters are unique (G S M T W H).
BROADCAST_ROWS: tuple[tuple[str, str, str], ...] = (
    ("capture.broadcast", "&Go live...", "broadcast_live"),
    ("capture.broadcast_window", "&Show the live window", "show_live_window"),
    ("capture.broadcast_mute", "&Mute everything public", "mute_broadcast"),
    ("capture.broadcast_stop", "S&top the live broadcast", "stop_broadcast"),
    ("capture.broadcast_listeners", "&Who is listening", "who_is_listening"),
    ("capture.broadcast_hear", "&Hear the broadcast", "hear_broadcast"),
)


class CaptureBroadcastMixin(BroadcastLiveMixin):
    """Broadcast live in QUILL Capture."""

    _broadcast_app_name = "Capture"
    _broadcast_file = "capture-streams.json"
    _broadcast_needs_ffmpeg = (
        "Broadcasting needs FFmpeg, which was not found. Reinstall QUILL Capture to restore it."
    )

    def _broadcast_default_microphone(self) -> tuple[str, str]:
        """The microphone chosen in Capture's window, so the show starts with it (B3)."""
        mic = self._chosen_microphone()  # type: ignore[attr-defined]
        return (mic.label, mic.identity) if mic is not None else ("", "")

    def _broadcast_mic_options(self) -> dict[str, Any]:
        """The microphone's channels and sound, as chosen in Capture's window."""
        return getattr(self, "_capture_mic_options", lambda: {})()

    def _broadcast_folder(self) -> Path:
        return Path(self._folder)  # type: ignore[attr-defined]

    def _broadcast_status(self, text: str) -> None:
        self._set_status(text)  # type: ignore[attr-defined]

    def _broadcast_refusal(self) -> str:
        if (mix := getattr(self, "_mix_rehearsal", None)) and not mix.before_take():
            return "Stop rehearsal before starting a broadcast."
        if (
            getattr(self, "_session", None) is not None
            or getattr(self, "_busy", False)
            or getattr(self, "_record_starting", False)
        ):
            return (
                "Capture is recording. Stop and save first; a broadcast can keep its own "
                "copy while it is live."
            )
        return ""

    def _broadcast_changed(self) -> None:
        self._enable_controls()  # type: ignore[attr-defined]

    def _broadcasting(self) -> bool:
        """Live, or going live: recording rests until it ends."""
        return getattr(self, "_live", None) is not None or bool(
            getattr(self, "_live_starting", False)
        )

    def _insert_capture_broadcast_menu(self, menu_bar: Any) -> None:
        """Broadcast, before AI and Help."""
        import wx

        menu = wx.Menu()
        frame = self.frame  # type: ignore[attr-defined]
        refs = []
        for command_id, label, handler_name in BROADCAST_ROWS:
            item_id = wx.NewIdRef()
            refs.append(item_id)
            menu.Append(item_id, self._menu_label(label, command_id))  # type: ignore[attr-defined]
            handler = getattr(self, handler_name)
            frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=item_id)
            self.commands.try_register(  # type: ignore[attr-defined]
                command_id,
                label.replace("&", "").replace("...", ""),
                handler,
                keybinding=self._binding_for(command_id) or None,  # type: ignore[attr-defined]
                feature_id="core.accessibility",
            )
        keep = getattr(self, "_keep_menu_ids", None)
        if callable(keep):
            keep(*refs)
        menu_bar.Insert(menu_bar.GetMenuCount() - 1, menu, "&Broadcast")

    def _close_confirm(self) -> str | None:
        """Live first (end the show?), then an unsaved take (save it?)."""
        if self._broadcasting() and self._broadcast_close_confirm() is None:
            return None
        return self._unsaved_close_confirm()  # type: ignore[attr-defined]

    def _broadcast_close_confirm(self) -> str | None:
        """Closing while live: "exit" ends the show and closes, ``None`` keeps Capture open.

        Run deferred by the shared close flow (``AppShellFrame.handle_app_close``),
        never from inside EVT_CLOSE: on wxMSW a modal shown there can return
        without ever appearing while a screen reader's keyboard hook is active,
        so Alt+F4 would silently do nothing (Quill Radio's old bug).
        """
        if not self._broadcasting():
            return "exit"  # the show ended while the question waited
        import wx

        answer = self._show_message_box(  # type: ignore[attr-defined]
            "QUILL Capture is broadcasting live. End the broadcast and close?",
            "Broadcasting live",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        )
        return "exit" if answer in (wx.YES, wx.ID_YES) else None

    def _capture_close(self, event: Any) -> None:
        """EVT_CLOSE: ask about a running save; while live, the shared deferred question."""
        if (mix := getattr(self, "_mix_rehearsal", None)) and not mix.before_take():
            if event.CanVeto():
                event.Veto()
                return
        if self._session is None and getattr(self, "_saving_now", lambda: False)():
            if event.CanVeto():
                # Ask outside EVT_CLOSE (see handle_app_close): stop and close,
                # or keep saving.
                event.Veto()
                import wx

                wx.CallAfter(self._ask_close_while_saving)  # type: ignore[attr-defined]
                return
            self._cancel_save()  # Windows is shutting down: stop FFmpeg, keep the take
        if self._session is not None or self._busy:
            if event.CanVeto():
                event.Veto()
                self._set_message("Finish saving before closing QUILL Capture.")
                return
        # The shared close flow: while live it vetoes and asks deferred, never
        # from inside EVT_CLOSE (see _broadcast_close_confirm).
        self.handle_app_close(
            event,
            close_action="ask",
            protected=self._broadcasting() or self._unsaved_take(),  # type: ignore[attr-defined]
            confirm=self._close_confirm,
            shutdown=self._capture_shutdown,
        )

    def _capture_shutdown(self) -> None:
        """Teardown just before the window closes."""
        self._stream_shutdown()
        self._unregister_global_hotkeys()
        self._devices_closed = True
        for timer in ("_devices_timer", "_clock"):
            if getattr(self, timer, None):
                getattr(self, timer).Stop()
        self._capture_tray.dispose()
