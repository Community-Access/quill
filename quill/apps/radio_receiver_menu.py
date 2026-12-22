"""Radio Receiver menu row, kept out of the large menu-bar module."""

from __future__ import annotations

from typing import Any

import wx


def append_receiver_item(station_menu: Any, host: Any) -> tuple[Any, ...]:
    """Add the rows and return their ids so the caller can keep them."""
    from quill.ui.pinned_playback_ui import open_pinned_playback
    from quill.ui.radio.live_moment_commands import mark_live_moment
    from quill.ui.radio.receiver_dialog import open_radio_receiver_dialog
    from quill.ui.radio.receiver_listening import session_for

    receiver_id = wx.NewIdRef()
    station_menu.Append(
        receiver_id,
        host._menu_label("&Radio Receivers...", "radio.receivers"),
    )
    host.frame.Bind(
        wx.EVT_MENU,
        lambda _event: open_radio_receiver_dialog(
            host.frame,
            host._task_manager,
            host._announce,
            session=session_for(host),
        ),
        id=receiver_id,
    )
    pinned_id = wx.NewIdRef()
    station_menu.Append(
        pinned_id,
        host._menu_label("Pinned &Listening...", "radio.pinned_playback"),
    )
    host.frame.Bind(
        wx.EVT_MENU,
        lambda _event: open_pinned_playback(host.frame, announce=host._announce),
        id=pinned_id,
    )
    moment_id = wx.NewIdRef()
    station_menu.Append(
        moment_id,
        host._menu_label("Mark &Live Moment", "radio.mark_live_moment"),
    )
    host.frame.Bind(
        wx.EVT_MENU,
        lambda _event: mark_live_moment(host),
        id=moment_id,
    )
    dial_ids = _append_dial_menu(station_menu, host)
    return (receiver_id, pinned_id, moment_id, *dial_ids)


def _append_dial_menu(station_menu: Any, host: Any) -> tuple[Any, ...]:
    """Receiver Dial submenu (#5028): tune the receiver Radio is playing; scan; find."""
    from quill.ui.radio.receiver_listening import session_for
    from quill.ui.radio.receiver_scan import scanner_for

    def session() -> Any:
        return session_for(host)

    def scanner() -> Any:
        return scanner_for(host)

    # Scan Band sends repeated remote tunes, so it is bounded (receiver_scan.py);
    # it still has a key, because every enabled menu row advertises one. Stop
    # Scan gave its "c" to Scan Band: every letter of "Scan Band" was taken.
    rows: tuple[tuple[str, str, Any], ...] = (
        ("Tune &Up", "radio.receiver_tune_up", lambda: session().step(1)),
        ("Tune &Down", "radio.receiver_tune_down", lambda: session().step(-1)),
        ("Big Ste&p Up", "radio.receiver_tune_big_up", lambda: session().step(1, big=True)),
        ("Big Step Do&wn", "radio.receiver_tune_big_down", lambda: session().step(-1, big=True)),
        ("&Lowest Frequency", "radio.receiver_band_low", lambda: session().edge(high=False)),
        ("&Highest Frequency", "radio.receiver_band_high", lambda: session().edge(high=True)),
        ("Tune to &Frequency...", "radio.receiver_tune_to", lambda: session().tune_to_prompt()),
        ("&Next Preset", "radio.receiver_preset_next", lambda: session().preset_step(1)),
        ("P&revious Preset", "radio.receiver_preset_previous", lambda: session().preset_step(-1)),
        ("Next &Mode", "radio.receiver_mode_next", lambda: session().mode_step(1)),
        ("Previous Mod&e", "radio.receiver_mode_previous", lambda: session().mode_step(-1)),
        ("Next &Band", "radio.receiver_band_next", lambda: session().band_step(1)),
        ("Pre&vious Band", "radio.receiver_band_previous", lambda: session().band_step(-1)),
        ("&AM Step, 9 or 10 kHz", "radio.receiver_am_step", lambda: session().toggle_am_step()),
        ("&Scan Presets", "radio.receiver_scan", lambda: scanner().scan()),
        ("S&can Band", "radio.receiver_scan_band", lambda: scanner().scan(band=True)),
        ("S&top Scan", "radio.receiver_scan_stop", lambda: scanner().stop()),
        (
            "Find This Stat&ion Elsewhere...",
            "radio.receiver_find_elsewhere",
            lambda: scanner().find_prompt(),
        ),
    )
    dial_menu = wx.Menu()
    ids: list[Any] = []
    for title, command_id, action in rows:
        item_id = wx.NewIdRef()
        dial_menu.Append(item_id, host._menu_label(title, command_id))
        host.frame.Bind(wx.EVT_MENU, lambda _event, run=action: run(), id=item_id)
        ids.append(item_id)
    station_menu.AppendSubMenu(dial_menu, "Receiver &Dial")
    return tuple(ids)
