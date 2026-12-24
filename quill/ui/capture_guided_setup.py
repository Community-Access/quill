"""QUILL Capture's Guided Setup: four short steps to a first good recording.

The owner, 2026-12-14: "should we make this more of a wizard like interface?
... this needs to be more magical." The main window stays; this walks a new
person through it once, and is always on the Help menu and offered on first
run:

1. **What to record** -- sound, picture or both, and which screen;
2. **Sources** -- apps and running screen readers; Space records one, and
   the row says so;
3. **Microphone** -- include it, which one, and Hear my microphone to check
   how it sounds;
4. **Test** -- a one-line summary, then a five-second test recording.

Every choice applies to the main window as it is made, so there is nothing
to cancel: Close leaves what you chose, and the main window shows it. Each
step's first control carries "Step 2 of 4" in its name, so arriving there
says where you are without anything being announced.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.ui.app_context_help import ensure_help_provider
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.spoken_name import set_spoken_name

__all__ = ["GuidedSetupDialog", "MODES"]

#: What the first step offers, and the Recording mode index each one means.
MODES = (("Screen and sound", 2), ("Sound only", 0), ("Screen only", 1))
_STEPS = 4


class GuidedSetupDialog(wx.Dialog):
    """*host* is the Capture frame's guided-setup adapter (capture_guided.py)."""

    def __init__(self, parent: wx.Window | None, host: Any) -> None:
        ensure_help_provider()
        super().__init__(parent, title="Guided Setup")
        self.SetHelpText(
            "Four short steps: what to record, the apps and screen readers, the "
            "microphone, then a test recording. Your choices apply as you make them."
        )
        self.host = host
        self.test_requested = False
        outer = wx.BoxSizer(wx.VERTICAL)
        self.book = wx.Simplebook(self)
        self.book.SetHelpText(
            "Guided Setup's four steps, one at a time. Next and Back move between "
            "them, and your choices apply as you make them."
        )
        outer.Add(self.book, 1, wx.EXPAND | wx.ALL, 8)
        self._first: list[wx.Window] = []

        # 1. What to record
        page, sizer = self._new_page()
        self.mode = wx.Choice(page, choices=[text for text, _ in MODES])
        self.mode.SetHelpText(
            "Choose sound only, the screen only, or both. The next steps ask only "
            "about what this records."
        )
        self._labelled(page, sizer, "&Record", "Step 1 of 4, record", self.mode)
        self.mode.SetSelection(
            next((i for i, (_, m) in enumerate(MODES) if m == host.guided_mode()), 0)
        )
        self.mode.Bind(wx.EVT_CHOICE, self._mode_changed)
        self.screen = wx.Choice(page, choices=host.guided_screens())
        self.screen.SetHelpText(
            "Choose the display to record, or no screen. Anything shown on the "
            "chosen display can be recorded."
        )
        self._labelled(page, sizer, "Scr&een", "Screen", self.screen)
        self.screen.SetSelection(max(0, host.guided_screen()))
        self.screen.Bind(
            wx.EVT_CHOICE, lambda _e: host.guided_set_screen(self.screen.GetSelection())
        )

        # 2. Apps and screen reader
        page, sizer = self._new_page()
        self.apps = wx.ListBox(page, style=wx.LB_SINGLE)
        self.apps.SetHelpText(
            "Every app that has made sound and every running screen reader. Press "
            "Space to record the selected one, or to leave it out; each row says "
            "whether it is recorded."
        )
        self._labelled(
            page, sizer, "&Sources to record", "Step 2 of 4, sources to record", self.apps
        )
        self.apps.Bind(wx.EVT_KEY_DOWN, self._apps_key)
        self.apps.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self._toggle_app())

        # 3. Microphone
        page, sizer = self._new_page()
        self.mic = wx.CheckBox(page, label="&Include my microphone")
        set_spoken_name(self.mic, "Step 3 of 4, include my microphone")
        self.mic.SetHelpText(
            "Record what your microphone hears, beside the apps and screen readers you "
            "chose. Clear it to record without the microphone."
        )
        self.mic.SetValue(host.guided_mic())
        self.mic.Bind(wx.EVT_CHECKBOX, self._mic_changed)
        sizer.Add(self.mic, 0, wx.ALL, 5)
        self._first.append(self.mic)
        self.mic_device = wx.Choice(page, choices=host.guided_microphones())
        self.mic_device.SetHelpText(
            "Choose which microphone to record. Capture never switches microphones on its own."
        )
        self._labelled(page, sizer, "&Microphone", "Microphone", self.mic_device)
        self.mic_device.SetSelection(max(0, host.guided_microphone()))
        self.mic_device.Bind(
            wx.EVT_CHOICE, lambda _e: host.guided_set_microphone(self.mic_device.GetSelection())
        )
        self.hear = wx.CheckBox(page, label="&Hear my microphone")
        self.hear.SetHelpText(
            "Play your microphone live so you can hear how it sounds. Use headphones: "
            "through speakers it howls."
        )
        self.hear.SetValue(host.guided_hearing())
        self.hear.Bind(wx.EVT_CHECKBOX, self._hear_changed)
        sizer.Add(self.hear, 0, wx.ALL, 5)

        # 4. Test
        page, sizer = self._new_page()
        self.summary = wx.TextCtrl(page, style=wx.TE_READONLY)
        self.summary.SetHelpText(
            "A one-line summary of your choices, to read with the arrow keys. Back "
            "returns to any step to change it."
        )
        self._labelled(
            page,
            sizer,
            "&What will be recorded",
            "Step 4 of 4, what will be recorded",
            self.summary,
        )
        self.test = wx.Button(page, label="Make a &test recording")
        self.test.SetHelpText(
            "Close this and record five seconds with these choices. Then use Play "
            "last file to hear it."
        )
        self.test.Bind(wx.EVT_BUTTON, self._test)
        sizer.Add(self.test, 0, wx.ALL, 5)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.back = wx.Button(self, label="&Back")
        self.back.SetHelpText("Go to the previous step.")
        self.back.Bind(wx.EVT_BUTTON, lambda _e: self._go(-1))
        self.next = wx.Button(self, label="&Next")
        self.next.SetHelpText("Go to the next step.")
        self.next.Bind(wx.EVT_BUTTON, lambda _e: self._go(1))
        self.close = wx.Button(self, wx.ID_CANCEL, label="Close")
        self.close.SetHelpText("Close Guided Setup. The choices you made stay.")
        bind_close_button(self, self.close, modeless=False)
        for button in (self.back, self.next, self.close):
            buttons.Add(button, 0, wx.ALL, 5)
        outer.Add(buttons, 0, wx.EXPAND)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close", escape_id=wx.ID_CANCEL)
        self.SetSizerAndFit(outer)
        self._fill_apps()
        self._mic_shown()
        self._show(0)

    # -- building ----------------------------------------------------------------

    def _new_page(self) -> tuple[wx.Panel, wx.BoxSizer]:
        page = wx.Panel(self.book)
        sizer = wx.BoxSizer(wx.VERTICAL)
        page.SetSizer(sizer)
        self.book.AddPage(page, "")
        return page, sizer

    def _labelled(
        self,
        page: wx.Window,
        sizer: wx.Sizer,
        caption: str,
        name: str,
        control: wx.Window,
    ) -> Any:
        sizer.Add(wx.StaticText(page, label=caption), 0, wx.LEFT | wx.RIGHT | wx.TOP, 5)
        set_spoken_name(control, name)
        sizer.Add(control, 0, wx.EXPAND | wx.ALL, 5)
        if name.startswith("Step "):
            self._first.append(control)
        return control

    # -- moving between steps ---------------------------------------------------------

    def _show(self, step: int) -> None:
        self.book.SetSelection(step)
        self.back.Enable(step > 0)
        self.next.Show(step < _STEPS - 1)
        if step == _STEPS - 1:
            self.summary.ChangeValue(self.host.guided_summary())
        self.Layout()
        self._first[step].SetFocus()

    def _go(self, step: int) -> None:
        target = min(_STEPS - 1, max(0, self.book.GetSelection() + step))
        if target == 2 and not self._sound():
            # Screen only: every microphone choice is off, so the step would open
            # on nothing focusable and "Step 3 of 4" would never be heard.
            target += step
        self._show(min(_STEPS - 1, max(0, target)))

    def _sound(self) -> bool:
        return MODES[self.mode.GetSelection()][1] != 1

    # -- choices -------------------------------------------------------------------

    def _mode_changed(self, _event: wx.Event) -> None:
        self.host.guided_set_mode(MODES[self.mode.GetSelection()][1])
        self._mic_shown()

    def _fill_apps(self, keep: int = 0) -> None:
        rows = self.host.guided_apps()
        if rows:
            self.apps.Set([f"{name}, {'recorded' if on else 'not recorded'}" for name, on in rows])
            self.apps.SetSelection(min(keep, len(rows) - 1))
        else:
            self.apps.Set(["No app has made sound yet. Play something, then refresh."])
            self.apps.SetSelection(0)

    def _apps_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_SPACE and not event.HasAnyModifiers():
            self._toggle_app()
            return
        event.Skip()

    def _toggle_app(self) -> None:
        position = self.apps.GetSelection()
        if position < 0 or not self.host.guided_apps():
            return
        self.host.guided_toggle_app(position)
        # The row's text changes in place (Capture says the new state, since a
        # reader does not reread a changed row); the list is not rebuilt.
        name, on = self.host.guided_apps()[position]
        self.apps.SetString(position, f"{name}, {'recorded' if on else 'not recorded'}")

    def _mic_changed(self, _event: wx.Event) -> None:
        self.host.guided_set_mic(self.mic.GetValue())
        self._mic_shown()

    def _mic_shown(self) -> None:
        sound = self._sound()
        self.screen.Enable(MODES[self.mode.GetSelection()][1] != 0)
        self.mic.Enable(sound)
        self.mic_device.Enable(sound and self.mic.GetValue())
        self.hear.Enable(sound)

    def _hear_changed(self, _event: wx.Event) -> None:
        self.hear.SetValue(self.host.guided_set_hearing(self.hear.GetValue()))

    def _test(self, _event: wx.Event) -> None:
        self.test_requested = True
        self.EndModal(wx.ID_OK)
