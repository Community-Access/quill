"""Progress for long-running AI operations in QUILL."""

from __future__ import annotations

from collections.abc import Callable

from quill.ui.dialog_contract import apply_modal_ids, dialog_alive, set_accessible_name
from quill.ui.dpi import dip_size


class AIProgressDialog:
    """Simple non-modal progress indicator for long-running AI operations."""

    def __init__(
        self,
        parent: object,
        title: str,
        message: str,
        on_cancel: Callable[[], None] | None = None,
        status_fn: Callable[[str], None] | None = None,
        announce_fn: Callable[[str], None] | None = None,
        stay_open_until_done: bool = False,
    ) -> None:
        import wx

        self._wx = wx
        self._on_cancel = on_cancel
        # Opt-in (#2379): the close box and Alt+F4 then behave exactly like Cancel
        # and Escape -- ask the work to stop and keep the window, so its controls
        # live until the work itself calls close() or switch_to_ok().
        self._stay_open_until_done = stay_open_until_done and on_cancel is not None
        # When provided, a "Minimize to status bar" button lets the user dismiss
        # the dialog while the download keeps running, with progress mirrored to
        # the status bar.
        self._status_fn = status_fn
        # Opt-in spoken milestones: when a long install passes its screen-reader
        # announcer, the dialog speaks a periodic "<title> 50 percent" so the
        # wait is not silent between the start and completion announcements.
        self._announce_fn = announce_fn
        self._milestone: object | None = None
        if announce_fn is not None:
            from quill.ui.spoken_progress import MilestoneSpeaker

            self._milestone = MilestoneSpeaker(label=title)
        self._title = title
        self._minimized = False
        # Set only once switch_to_ok() has run -- the caller's reopen-the-hub
        # follow-up. Dismissing the completed dialog via the window's own close
        # box, Alt+F4, or Escape doesn't fire the relabeled button's click event,
        # so _on_dialog_close below is the fallback that still runs it (#kokoro-focus).
        self._completion_on_ok: Callable[[], None] | None = None
        # The work finished (switch_to_ok) or was already told to stop, so
        # closing the window must not ask it to stop (again) (#4694 row 59).
        self._finished = False
        self._cancel_requested = False

        self.dialog = wx.Dialog(
            parent,
            title=title,
            style=wx.DEFAULT_DIALOG_STYLE,
        )
        self.dialog.SetSize(dip_size(self.dialog, 480, 180))
        root = wx.BoxSizer(wx.VERTICAL)
        self._label = wx.StaticText(self.dialog, label=message)
        self._label.Wrap(self.dialog.FromDIP(440))
        root.Add(self._label, 0, wx.ALL, 12)
        self._gauge = wx.Gauge(self.dialog, style=wx.GA_HORIZONTAL | wx.GA_SMOOTH)
        set_accessible_name(self._gauge, str(message))
        self._gauge.Pulse()
        root.Add(self._gauge, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self._cancel_btn: object = None
        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        btn_row.AddStretchSpacer()
        if status_fn is not None:
            min_btn = wx.Button(self.dialog, label="&Minimize to status bar")
            min_btn.SetName("Minimize to status bar")
            min_btn.Bind(wx.EVT_BUTTON, lambda _e: self._minimize())
            btn_row.Add(min_btn, 0, wx.RIGHT, 8)
        if on_cancel is not None:
            cancel_btn = wx.Button(self.dialog, id=wx.ID_CANCEL, label="&Cancel")
            cancel_btn.Bind(wx.EVT_BUTTON, lambda _e: self._request_cancel())
            btn_row.Add(cancel_btn, 0)
            self._cancel_btn = cancel_btn
        btn_row.AddStretchSpacer()
        root.Add(btn_row, 0, wx.EXPAND | wx.BOTTOM, 8)
        self._btn_sizer_item_count = root.GetItemCount()
        self.dialog.SetSizer(root)

        apply_modal_ids(self.dialog, escape_id=wx.ID_CANCEL)
        self.dialog.Bind(wx.EVT_CLOSE, self._on_dialog_close)

    def _on_dialog_close(self, event: object) -> None:
        """Destroy the dialog, running the completion follow-up if one is due.

        Handles the window's own close box, Alt+F4, and (on some platforms)
        Escape -- none of which fire the relabeled OK button's click event, so
        without this the caller's on_ok (e.g. reopening the Download Optional
        Components hub) was silently skipped.
        """
        if (
            self._stay_open_until_done
            and not self._finished
            and getattr(event, "CanVeto", lambda: False)()
        ):
            # One lifecycle with Cancel and Escape: ask the work to stop and keep
            # the window; the work closes it once it has really stopped (#2379).
            event.Veto()  # type: ignore[attr-defined]
            self._request_cancel()
            return
        on_ok = self._completion_on_ok
        self._completion_on_ok = None
        if not self._finished:
            # Closed while the work runs: stop it, as Cancel would, so no worker
            # is left posting into a window that is gone (#4694 row 59).
            self._request_cancel()
        try:
            self.dialog.Destroy()
        except Exception:  # noqa: BLE001
            pass
        if on_ok is not None:
            on_ok()

    def _request_cancel(self) -> None:
        """Ask the work to stop, once, however many ways the person asked."""
        if self._cancel_requested or self._on_cancel is None:
            return
        self._cancel_requested = True
        self._on_cancel()

    def _when_alive(self, apply: Callable[[], None]) -> None:
        """Run *apply* on the UI thread, unless the dialog has been closed by then."""

        def _guarded() -> None:
            if dialog_alive(self.dialog):
                apply()

        self._wx.CallAfter(_guarded)

    def _minimize(self) -> None:
        """Hide the dialog and continue showing progress in the status bar."""
        self._minimized = True
        try:
            self.dialog.Hide()
        except Exception:  # noqa: BLE001
            pass
        if self._status_fn is not None:
            self._status_fn(f"{self._title} continues in the status bar.")

    def update_message(self, message: str) -> None:
        self._when_alive(lambda: self._label.SetLabel(message))

    def set_progress(self, percent: int, message: str | None = None) -> None:
        """Switch the gauge to a determinate value (0-100) and optionally relabel.

        Safe to call from a worker thread; the widget update is marshalled to the
        UI thread. Negative ``percent`` leaves the gauge pulsing (indeterminate).
        """

        def _apply() -> None:
            if message is not None:
                self._label.SetLabel(message)
            if percent < 0:
                self._gauge.Pulse()
            else:
                self._gauge.SetValue(max(0, min(100, int(percent))))

        self._when_alive(_apply)
        # Progress as audio (audio identity): a short rising blip at every
        # 5-percent step. A sound never interrupts what the screen reader is
        # saying the way a spoken percentage does; the spoken 25/50/75
        # milestones below stay as the coarse narration.
        if percent >= 0:
            from quill.core.sound_events import progress_sound_event
            from quill.ui.sound_manager import post_sound

            step_event = progress_sound_event(int(percent))
            if step_event and step_event != getattr(self, "_last_progress_step", ""):
                self._last_progress_step = step_event
                post_sound(step_event)
        # When minimized, the dialog is hidden, so mirror progress to the status bar.
        if self._minimized and self._status_fn is not None and message is not None:
            pct = f" ({max(0, min(100, int(percent)))}%)" if percent >= 0 else ""
            self._wx.CallAfter(self._status_fn, f"{self._title}: {message}{pct}")
        # Speak a periodic milestone (25/50/75%) so a long install is not silent
        # for a screen-reader user between its start and completion announcements.
        if self._milestone is not None and self._announce_fn is not None:
            phrase = self._milestone.phrase_for(int(percent))  # type: ignore[attr-defined]
            if phrase:
                self._wx.CallAfter(self._announce_fn, phrase)

    def switch_to_ok(
        self,
        message: str,
        on_ok: Callable[[], None] | None = None,
    ) -> None:
        """Thread-safe: complete the download — fill gauge, relabel button to OK.

        Replaces the Cancel button (if any) with an OK button that closes the
        dialog and optionally runs *on_ok* (e.g. reopening the voice browser).
        If no cancel button was created, adds a new OK button to the sizer.
        """
        wx = self._wx
        self._finished = True

        # If the user minimized the dialog, it is hidden — don't pop an OK button
        # they can't see. Report completion on the status bar and close. The
        # caller's on_ok follow-up (which would open another dialog) is skipped
        # so a minimized download never surprises the user with a popup.
        if self._minimized:
            if self._status_fn is not None:
                self._wx.CallAfter(self._status_fn, message)
            self.close()
            return

        self._completion_on_ok = on_ok

        def _apply() -> None:
            self._label.SetLabel(message)
            self._label.Wrap(self.dialog.FromDIP(440))
            self._gauge.SetValue(100)

            def _on_click(_e: object) -> None:
                self._completion_on_ok = None
                try:
                    self.dialog.Destroy()
                except Exception:  # noqa: BLE001
                    pass
                if on_ok is not None:
                    on_ok()

            btn = self._cancel_btn
            if btn is not None:
                btn.SetLabel("&OK")  # type: ignore[attr-defined]
                btn.Unbind(wx.EVT_BUTTON)  # type: ignore[attr-defined]
                btn.Bind(wx.EVT_BUTTON, _on_click)  # type: ignore[attr-defined]
            else:
                ok_btn = wx.Button(self.dialog, id=wx.ID_OK, label="&OK")
                ok_btn.Bind(wx.EVT_BUTTON, _on_click)
                sizer = self.dialog.GetSizer()
                sizer.Add(ok_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 8)
                sizer.Layout()
                self.dialog.Fit()
            self.dialog.SetTitle(self.dialog.GetTitle() + " — Done")

        self._when_alive(_apply)

    def close(self) -> None:
        self._finished = True  # the caller is done with it: closing is not a cancel
        self._when_alive(self.dialog.Destroy)

    def show(self) -> None:
        # Center, raise, and focus so the dialog actually presents itself: a
        # screen reader announces it and a sighted user sees it on top, instead
        # of it appearing silently off to the side (or never being perceived).
        try:
            self.dialog.Centre()
        except Exception:  # noqa: BLE001
            pass
        self.dialog.Show()
        try:
            self.dialog.Raise()
            self.dialog.SetFocus()
        except Exception:  # noqa: BLE001
            pass
