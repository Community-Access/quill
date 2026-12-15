"""The two Quill Weather 3.1.1 fixes, each held where a listener meets it.

* **Ctrl+Comma opens Settings.** In 3.1.0 the keymap gave Weather > Settings...
  Ctrl+, but the shell's label helper read the comma as a two-step chord and
  left the key off the row, so wx never bound it.
* **Each Settings box reads its own name.** In 3.1.0 every row built its
  control before its caption, so on Windows each spin box spoke the previous
  row's caption ("Report style" on Forecast periods to show). The names are
  read back from MSAA, which is what NVDA and JAWS speak.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from typing import Any

import pytest

from quill.core.weather import settings as settings_mod
from tests.unit.ui.test_control_label_order_msw import _acc_name, _edit_of

pytestmark = pytest.mark.machine_global  # builds the Weather shell and its menu bar


def _menu_rows(bar: Any) -> Iterator[Any]:
    def walk(menu: Any) -> Iterator[Any]:
        for item in menu.GetMenuItems():
            sub = item.GetSubMenu()
            if sub is not None:
                yield from walk(sub)
            else:
                yield item

    for index in range(bar.GetMenuCount()):
        yield from walk(bar.GetMenu(index))


def test_weather_settings_row_answers_ctrl_comma(
    wx_session_app, quill_data_dir, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    from quill.apps.weather import WeatherAppFrame

    frame = WeatherAppFrame(safe_mode=True)
    try:
        rows = [
            item
            for item in _menu_rows(frame.frame.GetMenuBar())
            if item.GetItemLabelText().startswith("Settings")
        ]
        assert len(rows) == 1, [r.GetItemLabel() for r in rows]
        label = rows[0].GetItemLabel()
        assert label.endswith("\tCtrl+,"), label
        accel = rows[0].GetAccel()
        assert accel is not None
        assert accel.GetFlags() == wx.ACCEL_CTRL and accel.GetKeyCode() == ord(",")
    finally:
        WeatherAppFrame._weather_app_shutdown(frame)
        frame.frame.Destroy()


def _plain(caption: str) -> str:
    return caption.replace("&", "").rstrip(":").strip()


@pytest.mark.skipif(sys.platform != "win32", reason="reads MSAA names")
def test_every_settings_box_reads_its_own_caption(wx_session_app, tmp_path) -> None:
    from quill.ui.weather.settings_dialog import WeatherSettingsDialog

    dlg = WeatherSettingsDialog(
        None, settings=settings_mod.WeatherSettings(), data_dir=tmp_path, app_options=True
    )
    try:
        spins = {
            "Forecast periods to show": dlg._periods,
            "Hourly forecast (hours, 0 = off)": dlg._hourly_hours,
            "Extended daily outlook (days, 0 = off)": dlg._daily_days,
            "Refresh every (minutes)": dlg._refresh,
            "Play the alert sound this many times": dlg._alert_sound_repeat,
        }
        # A spin box's edit is named only by the caption built just before it.
        heard = {
            caption: _plain(_acc_name(_edit_of(spin)) or "") for caption, spin in spins.items()
        }
        assert heard == {caption: caption for caption in spins}
    finally:
        dlg.dialog.Destroy()
