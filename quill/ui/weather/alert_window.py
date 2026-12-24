"""The Weather Alert window: an alert in the issuer's own words, in front of you.

Reported 2026-12-01: Quill Weather started at 06:24 while a Wind Advisory had
been in effect since 02:16, and the only notice was a count ("1 active alert
right now") spoken while the window was opening, so the screen reader talked
over it. The user asked for this instead: "If Weather is open then the alert
should show in a popup window with a close button."

So every alert the watch would announce opens here, whether Quill Weather's
window is shown or tucked in the tray:

* **Modeless and unowned.** It is a top-level ``wx.Frame`` with no parent, so
  it shows while the main window is hidden in the tray (an owned window would
  vanish with a minimised owner) and never restores the main window. It closes
  with the main window when Quill Weather exits.
* **In front, with focus in the text.** ``force_foreground_window`` takes the
  foreground past Windows' focus-stealing prevention; the screen reader then
  says the title ("Weather Alert: Wind Advisory") and the text field, so the
  app says nothing itself (GATE-13). Only a change it alone knows about -- a
  newer alert arriving while the window is open, Next pressed with focus
  already in the field -- is announced, in one short line. Escape is ignored
  for half a second after the window takes the foreground, so a keystroke
  meant for another program cannot close an alert nobody has read.
* **One window.** Several alerts, or alerts arriving while it is open, are
  pages of the same window, newest first, with Previous and Next and "Alert 2
  of 3" as the field's name. A newer alert never swaps the text under the
  caret: it goes first and one line says so. Never a stack of windows.
* **The issuer's words.** The text is built by
  :func:`quill.core.weather.alert_text.window_text`: event, area, severity,
  times, headline, description, instructions, sender. Never paraphrased.
"""

from __future__ import annotations

import logging
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.core.weather import alert_text
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import bind_close_button
from quill.ui.weather import reading_box

_log = logging.getLogger(__name__)

#: The window's title before an alert is in it; every title starts with this,
#: which is how F1 finds its purpose (``surface_help.PREFIX_PURPOSES``).
TITLE = "Weather Alert"

#: The text field holds about this many characters a line, and lines at least.
COLUMNS = 80
LINES = 20
#: Alerts added this soon after the window opened belong to its first batch.
BATCH_SECONDS = 2.0
#: Escape is ignored this soon after the window took the foreground.
ESCAPE_GRACE_SECONDS = 0.5

_HELP_WINDOW = (
    "A weather alert in the issuer's own words. Read it in the text field with "
    "the arrow keys. Previous and Next move between alerts when there is more "
    "than one; Copy puts this alert on the clipboard; Close or Escape closes "
    "the window and the watch keeps running."
)


@dataclass(slots=True)
class AlertPage:
    """One alert in the window, and the watched place it was found for."""

    alert: Any
    place: str = ""
    test: bool = False
    summary: str = ""

    @property
    def text(self) -> str:
        text = alert_text.window_text(self.alert, self.place, test=self.test)
        return f"{self.summary}\n\n{text}" if self.summary else text


def page_title(pages: list[AlertPage], index: int) -> str:
    """'Weather Alert: Wind Advisory'. The position ("Alert 2 of 3") is the text
    field's name rather than the title's, so opening the window does not say it
    twice."""
    if not pages:
        return TITLE
    return f"{TITLE}: {pages[index].alert.event}"


def field_name(pages: list[AlertPage], index: int) -> str:
    """The text field's name: what focus on it says before the text."""
    return f"Alert {index + 1} of {len(pages)}" if len(pages) > 1 else "Alert text"


class WeatherAlertWindow:
    """The one Weather Alert window. Build it, :meth:`add` alerts, :meth:`present`."""

    def __init__(
        self,
        wx: Any,
        *,
        announce: Callable[..., None] | None = None,
        on_closed: Callable[[], None] | None = None,
        owner: Any = None,
    ) -> None:
        from quill.ui.app_context_help import ensure_help_provider, install

        self._wx = wx
        self._announce = announce or (lambda *_a, **_k: None)
        self._on_closed = on_closed
        self._pages: list[AlertPage] = []
        self._index = 0
        self._closed = False
        self._opened_at: float | None = None
        self._presented_at = 0.0
        ensure_help_provider(wx)

        frame = wx.Frame(None, title="Weather Alert", style=wx.DEFAULT_FRAME_STYLE)
        frame.SetHelpText(_HELP_WINDOW)
        self.frame = frame
        panel = wx.Panel(frame)
        panel.SetHelpText(_HELP_WINDOW)
        root = wx.BoxSizer(wx.VERTICAL)

        # Load-bearing order: on Windows the field's name, which NVDA and JAWS
        # say on focus, comes from the static text created just before it
        # (oleacc's previous-label rule), so "Alert 2 of 3" follows SetLabel.
        self._label = wx.StaticText(panel, label="Alert text")
        self._label.SetHelpText("Which alert this is, when there is more than one.")
        root.Add(self._label, 0, wx.LEFT | wx.RIGHT | wx.TOP, frame.FromDIP(10))
        # Plain EDIT, not RichEdit: JAWS shows RichEdit blank in braille
        # (reading_box). Filled after creation, never through the constructor.
        self.text = wx.TextCtrl(panel, style=reading_box.style(wx))
        self.text.SetHelpText(
            "The whole alert as the weather service issued it: event, area, severity, "
            "times, headline, description and instructions. Read it with the arrow keys."
        )
        set_accessible_name(self.text, "Alert text")
        self.text.SetMinSize(self._text_min_size())
        root.Add(self.text, 1, wx.EXPAND | wx.ALL, frame.FromDIP(10))

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.prev_btn = wx.Button(panel, wx.ID_ANY, "&Previous")
        self.prev_btn.SetHelpText(
            "Show the alert before this one, which is the newer one. Available when "
            "there is more than one alert."
        )
        self.next_btn = wx.Button(panel, wx.ID_ANY, "&Next")
        self.next_btn.SetHelpText(
            "Show the next alert. Available when there is more than one alert."
        )
        self.copy_btn = wx.Button(panel, wx.ID_ANY, "&Copy")
        self.copy_btn.SetHelpText("Copy this alert's whole text to the clipboard.")
        self.close_btn = wx.Button(panel, wx.ID_CANCEL, "Close")
        self.close_btn.SetHelpText(
            "Close this window. Escape does the same. Weather keeps watching for alerts."
        )
        gap = frame.FromDIP(6)
        for button in (self.prev_btn, self.next_btn, self.copy_btn):
            row.Add(button, 0, wx.RIGHT, gap)
        row.AddStretchSpacer()
        row.Add(self.close_btn, 0)
        root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, frame.FromDIP(10))
        panel.SetSizer(root)

        self.prev_btn.Bind(wx.EVT_BUTTON, lambda _e: self.go(-1))
        self.next_btn.Bind(wx.EVT_BUTTON, lambda _e: self.go(1))
        self.copy_btn.Bind(wx.EVT_BUTTON, lambda _e: self.copy())
        bind_close_button(frame, self.close_btn, modeless=True)
        # A wx.Frame has no SetEscapeId, so Escape is wired by hand -- the same
        # way out a dialog gives for free.
        frame.Bind(wx.EVT_MENU, lambda _e: self._on_escape(), id=wx.ID_CANCEL)
        frame.SetAcceleratorTable(
            wx.AcceleratorTable([wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_ESCAPE, wx.ID_CANCEL)])
        )
        frame.Bind(wx.EVT_CLOSE, self._on_close)
        install(frame, wx)  # F1: the focused control, then this window's purpose
        self._owner = owner
        if owner is not None:
            # Unowned so it shows from the tray, but it must not outlive the app.
            try:
                owner.Bind(wx.EVT_WINDOW_DESTROY, self._on_owner_destroyed)
            except Exception:  # noqa: BLE001 - a fake owner in a test
                pass
        root.Fit(frame)
        self._fit_to_display()

    # -- size --------------------------------------------------------------------

    def _text_min_size(self) -> Any:
        """About COLUMNS characters by LINES lines of the field's own font, so the
        box grows with a larger system font and with the monitor's scaling."""
        width = self.text.GetCharWidth() * COLUMNS
        height = self.text.GetCharHeight() * LINES
        return self._wx.Size(width, height)

    def _fit_to_display(self) -> None:
        """Never larger than the screen it opens on (a big font on a small display)."""
        wx = self._wx
        try:
            index = wx.Display.GetFromWindow(self.frame)
            area = wx.Display(index if index != wx.NOT_FOUND else 0).GetClientArea()
        except Exception:  # noqa: BLE001 - no display information: keep the fitted size
            return
        size = self.frame.GetSize()
        width = min(size.width, area.width * 9 // 10)
        height = min(size.height, area.height * 9 // 10)
        if (width, height) != (size.width, size.height):
            self.text.SetMinSize(wx.Size(-1, -1))
            self.frame.SetSize(wx.Size(width, height))
        self.frame.CentreOnScreen()

    # -- content -------------------------------------------------------------------

    @property
    def pages(self) -> list[AlertPage]:
        return list(self._pages)

    @property
    def index(self) -> int:
        return self._index

    @property
    def alive(self) -> bool:
        return not self._closed

    def add(
        self,
        alerts: list[Any],
        place: str = "",
        *,
        test: bool = False,
        summaries: dict[str, str] | None = None,
    ) -> list[Any]:
        """Add *alerts* to the window and return the ones that were not in it.

        The first batch is shown from its first alert. Alerts that arrive within
        :data:`BATCH_SECONDS` of the window opening (a second watched place
        answering the same check) join that batch at the end, silently. Later
        alerts are newer: they go first, but the page and caret the person is
        reading stay where they are -- the text is never swapped under them --
        and :meth:`present` says one line about them."""
        known = {getattr(p.alert, "id", "") for p in self._pages}
        fresh = [a for a in alerts if not getattr(a, "id", "") or a.id not in known]
        pages = [
            AlertPage(a, place, test, (summaries or {}).get(getattr(a, "id", ""), ""))
            for a in fresh
        ]
        if not self._pages:
            self._pages, self._index = pages, 0
            self._render_page()
        elif self.in_first_batch():
            self._pages += pages
        else:
            self._pages = pages + self._pages
            self._index += len(pages)
        self._render_frame()
        return fresh

    def in_first_batch(self) -> bool:
        return self._opened_at is None or time.monotonic() - self._opened_at < BATCH_SECONDS

    def go(self, step: int) -> None:
        """Previous (-1) or Next (+1). Focus goes to the text, which then says
        the field's new name and its first line; when focus was already there,
        nothing would be said, so one short line is."""
        if len(self._pages) < 2:
            return
        self._index = (self._index + step) % len(self._pages)
        self._render_page()
        self._render_frame()
        if self._wx.Window.FindFocus() is self.text:
            self._announce(self._position_line())
        else:
            self.text.SetFocus()

    def _position_line(self) -> str:
        page = self._pages[self._index]
        return f"Alert {self._index + 1} of {len(self._pages)}: {page.alert.event}."

    def newer_line(self, fresh: list[Any]) -> str:
        """What is said when newer alerts join a window already being read."""
        events = " and ".join(str(a.event) for a in fresh)
        total = len(self._pages)
        if len(fresh) == 1:
            where = f"alert 1 of {total}"
            lead = f"New alert: {events}"
        else:
            where = f"alerts 1 to {len(fresh)} of {total}"
            lead = f"{len(fresh)} new alerts: {events}"
        return f"{lead}, {where}. Previous, Alt+P, goes back to it."

    def _render_page(self) -> None:
        """The current alert's text, caret at the start."""
        if not self._pages:
            return
        self.text.ChangeValue(self._pages[self._index].text)
        self.text.SetInsertionPoint(0)
        self.text.ShowPosition(0)

    def _render_frame(self) -> None:
        """Title, the field's name and the buttons -- never the text itself."""
        if not self._pages:
            return
        self.frame.SetTitle(page_title(self._pages, self._index))
        name = field_name(self._pages, self._index)
        self._label.SetLabel(name)
        set_accessible_name(self.text, name)
        self._label.GetParent().Layout()  # "Alert 2 of 3" is wider than "Alert text"
        several = len(self._pages) > 1
        self.prev_btn.Enable(several)
        self.next_btn.Enable(several)

    @property
    def current_text(self) -> str:
        return self._pages[self._index].text if self._pages else ""

    def copy(self) -> None:
        wx = self._wx
        clipboard: Any = wx.TheClipboard
        if clipboard.Open():
            try:
                clipboard.SetData(wx.TextDataObject(self.current_text))
            finally:
                clipboard.Close()
            self._announce("Alert copied.")
        else:
            self._announce("Could not open the clipboard.")

    # -- showing -------------------------------------------------------------------

    def present(self, *, newer: list[Any] | None = None, interrupt: bool = False) -> None:
        """Show the window in front with focus in the text.

        ``newer``: alerts that just joined a window already open (see
        :meth:`add`). The page being read is unchanged, so nothing on screen
        would tell the reader; one line says what arrived, wherever focus is,
        interrupting other speech when the alert is urgent (``interrupt``)."""
        frame = self.frame
        first = self._opened_at is None
        if first:
            self._opened_at = time.monotonic()
        self._presented_at = time.monotonic()
        frame.Show()
        if frame.IsIconized():
            frame.Iconize(False)
        frame.Raise()
        if sys.platform.startswith("win"):
            try:
                from quill.platform.windows.foreground import force_foreground_window

                force_foreground_window(int(frame.GetHandle()))
            except Exception:  # noqa: BLE001 - left behind is announced by the caller
                _log.debug("weather alert window could not take the foreground", exc_info=True)
        if first:
            self.text.SetFocus()
        if newer:
            self._announce(self.newer_line(newer), force=interrupt)

    def is_active(self) -> bool:
        """Whether the window is the one in front, system-wide.

        On Windows this asks for the foreground window: ``wx.Frame.IsActive``
        only knows this thread's active window, which stays "active" when
        Windows refused it the foreground -- so the left-behind notice would
        never be said."""
        try:
            if not self.frame.IsShown():
                return False
            if sys.platform.startswith("win"):
                from quill.platform.windows.foreground import foreground_window_info

                return foreground_window_info().hwnd == int(self.frame.GetHandle())
            return bool(self.frame.IsActive())
        except Exception:  # noqa: BLE001 - destroyed
            return False

    def _on_escape(self) -> None:
        """Escape closes -- except in the first moment after the window took the
        foreground, when an Escape meant for the program the person was in would
        close an alert nobody has read."""
        if time.monotonic() - self._presented_at < ESCAPE_GRACE_SECONDS:
            return
        self.frame.Close()

    # -- closing -------------------------------------------------------------------

    def close(self) -> None:
        if not self._closed:
            self.frame.Close()

    def _on_close(self, event: Any) -> None:
        self._closed = True
        callback, self._on_closed = self._on_closed, None
        self.frame.Destroy()
        if callable(callback):
            callback()

    def _on_owner_destroyed(self, event: Any) -> None:
        event.Skip()
        if self._closed or event.GetEventObject() is not self._owner:
            return
        self._closed = True
        self._on_closed = None
        try:
            self.frame.Destroy()
        except Exception:  # noqa: BLE001 - already gone
            pass
