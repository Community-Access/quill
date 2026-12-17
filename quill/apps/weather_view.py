"""Quill Weather's View menu: how the home report is written.

One item for now, **Compact Report** (Ctrl+Shift+K), a switch between the two
report styles (``WeatherSettings.report_style``). Sentences, the default, is
the report as it always read. Compact gives each section a heading line and
one "Label: value" line per figure -- asked for by a braille reader on a
40-cell display, where a figure in its own short line pans once and a figure
inside a sentence takes several pans to find. The same choice is Settings >
Report > Report style; the two stay in step.

Switching redraws the report with the caret at its top -- the same caret
number would land mid-line in a differently laid-out report -- and says the
one thing the screen reader cannot: which style it is now in, and where.
"""

from __future__ import annotations

from typing import Any

__all__ = ["REPORT_STYLE_COMMAND", "WeatherViewMixin"]

#: The command id (``APP_KEYMAPS["weather"]``, the palette, the menu label).
REPORT_STYLE_COMMAND = "weather.report_style"


class WeatherViewMixin:
    """The View menu on Quill Weather's frame. Host: ``WeatherAppFrame``."""

    frame: Any

    def _home_after_weather_menu(self, menu_bar: Any) -> None:
        """After the Weather menu: drop the "..." from Weather Now and Active
        Alerts (they move focus here), then add the View menu beside it."""
        from quill.ui.weather import home_brief, home_context, home_hazards, home_weather_radio

        self._home_relabel_weather_menu(menu_bar)  # type: ignore[attr-defined]
        home_brief.append_menu(self, menu_bar)
        home_hazards.append_menu(self, menu_bar)
        home_context.append_menu(self, menu_bar)
        home_weather_radio.append_menu(self, menu_bar)
        self._append_view_menu(menu_bar)

    def _append_view_menu(self, menu_bar: Any) -> None:
        import wx

        from quill.core.weather import settings as settings_mod

        menu = wx.Menu()
        self._report_style_item_id = wx.NewIdRef()
        label = self._menu_label("&Compact Report", REPORT_STYLE_COMMAND)  # type: ignore[attr-defined]
        menu.AppendCheckItem(self._report_style_item_id, label)
        settings = settings_mod.load_settings(self._weather_data_dir())  # type: ignore[attr-defined]
        menu.Check(self._report_style_item_id, settings.report_style == "compact")
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.toggle_report_style(), id=self._report_style_item_id
        )
        self._keep_menu_ids(self._report_style_item_id)  # type: ignore[attr-defined]
        menu_bar.Append(menu, "&View")

    def _sync_report_style_item(self) -> None:
        """Check Compact Report when the saved style is compact (after Settings)."""
        item_id = getattr(self, "_report_style_item_id", None)
        menu_bar = self.frame.GetMenuBar()
        if item_id is None or menu_bar is None:
            return
        item = menu_bar.FindItemById(item_id)
        if item is not None:
            item.Check(self._home_settings().report_style == "compact")  # type: ignore[attr-defined]

    def toggle_report_style(self) -> None:
        """View > Compact Report: switch between compact and sentences, and redraw."""
        from quill.core.weather import settings as settings_mod

        data_dir = self._weather_data_dir()  # type: ignore[attr-defined]
        settings = settings_mod.load_settings(data_dir)
        settings.report_style = "sentences" if settings.report_style == "compact" else "compact"
        try:
            settings_mod.save_settings(data_dir, settings)
        except OSError as exc:
            self._sync_report_style_item()  # the menu shows what is saved, not the wish
            del exc  # the reason is long on a braille display; the style is unchanged
            self._announce("Could not save the report style. It is unchanged.")  # type: ignore[attr-defined]
            return
        self._sync_report_style_item()
        self._home_text_place = ""  # a new layout: start at the top, not mid-line
        self._home_redraw()  # type: ignore[attr-defined]
        self._announce(  # type: ignore[attr-defined]
            "Compact report, one figure to a line. At the top of the report."
            if settings.report_style == "compact"
            else "Report in sentences. At the top of the report."
        )
