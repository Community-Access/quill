"""Quill Weather's menu accelerators (``APP_KEYMAPS["weather"]``).

Extracted from ``quill/core/app_keymaps.py`` under GATE-11 when Weather on a
Past Date and Weather History arrived: extract, never rebaseline.
``app_keymaps`` still owns the table; this module only holds Weather's rows and
the reasons for them.

Quill Radio carries this same Weather menu in its own window, so every key here
must be free in Radio too (``tests/unit/ui/test_menu_accelerators.py``).
"""

from __future__ import annotations

from quill.core.app_keymaps_ai import SMALL_APP_AI_KEYMAPS

WEATHER_KEYMAPS: dict[str, str] = {
    # Quill Weather drove its whole Weather menu from bound menu items and
    # had no command ids at all, so the Command Palette could not reach a
    # single weather verb and a tutorial step could not name one. These are
    # the ids, and their bindings are the keys those menu labels already
    # advertise -- the menu is unchanged; it simply has names now.
    "weather.now": "Ctrl+Shift+W",
    "weather.quick": "Ctrl+Shift+Q",
    "weather.alerts": "Ctrl+Shift+Alt+A",
    "weather.add_location": "Ctrl+Alt+Shift+L",
    # Browse Weather Alerts... (the alert browser) had no key and no letter
    # (2026-12-22). B for Browse, beside Active Alerts' Ctrl+Shift+Alt+A; free
    # on this bar (Ctrl+Alt+B is background checks, Ctrl+Shift+B the Brief).
    "weather.alert_browser": "Ctrl+Alt+Shift+B",
    # Settings on Ctrl+, -- the key that opens settings in every app in the
    # family (qc.md X-01). It was Ctrl+Alt+Shift+F until 2026-12-01. Free on
    # this bar, and only Quill Weather builds the Weather menu now.
    "weather.settings": "Ctrl+,",
    "weather.test_alert": "Ctrl+Alt+Shift+T",
    # Alert Feed Status. Not H: the shared Show and Hide Key item in the File menu owns
    # Ctrl+Alt+Shift+H in every app, and a chord claimed twice in one menu bar means one of
    # the pair never fires. Every Ctrl+Alt+Shift letter is taken somewhere in the family (R, Q
    # and F12 are the show/hide keys, F11 opens QUILL Transcribe), and a once-a-year report
    # gets *a* key, not a short one (rule 9): Ctrl+Alt+8 is free everywhere.
    "weather.feed_status": "Ctrl+Alt+8",
    "weather.alert_choices": "Ctrl+Alt+Shift+C",
    "weather.watch_place": "Ctrl+Alt+Shift+U",
    "weather.monitor_toggle": "Ctrl+Alt+Shift+M",
    "weather.monitor_pause": "Ctrl+Alt+Shift+P",
    "weather.noaa_listen": "Ctrl+Alt+N",
    "weather.noaa_update": "Ctrl+Alt+Shift+N",
    # The guided lessons. Ctrl+Alt+F1 is the family key for them -- the same
    # chord opens the lessons in Quill Radio, QUILL Cast and QUILL -- and it
    # sits in the F1 family, which is where help lives everywhere.
    "weather.tutorials": "Ctrl+Alt+F1",
    # Weather on a Past Date: D for date. Ctrl+Shift+D is Radio's Output Device,
    # and Ctrl+Shift+P is the family's Command Palette, so it is Ctrl+Alt.
    "weather.past_date": "Ctrl+Alt+D",
    # Weather History: Ctrl+Shift, like Weather Now and Quick Weather, T for
    # past times. Radio's Ctrl+Shift+D and H are taken (Output Device, Song
    # History), and T is free in both.
    "weather.history": "Ctrl+Shift+T",
    # Next Few Hours: U for upcoming.
    "weather.next_hours": "Ctrl+Shift+U",
    # The keyless sources, on request: Ctrl+Alt+Shift, the Weather app's own tier,
    # with a letter that says the thing: O for observation, D for discussion, Z
    # for hazardous zones, V for UV, E for expected-for-the-date, S for severe, G
    # for gales. K is Privacy Agreement in the hosted-AI rows below.
    "weather.right_now": "Ctrl+Alt+Shift+O",
    "weather.forecast_discussion": "Ctrl+Alt+Shift+D",
    "weather.hazard_outlook": "Ctrl+Alt+Shift+Z",
    "weather.uv_index": "Ctrl+Alt+Shift+V",
    "weather.usual_temperature": "Ctrl+Alt+Shift+E",
    "weather.severe_outlook": "Ctrl+Alt+Shift+S",
    "weather.tropical_storms": "Ctrl+Alt+Shift+G",
    # Report Fields: E for extra fields; once-a-year, so any free key (rule 9).
    "weather.report_fields": "Ctrl+Shift+E",
    # Weather Around Me, the spoken stand-in for radar: R for radar.
    "weather.around": "Ctrl+Shift+R",
    # View > Compact Report (Weather 3.0.1), the report-style switch. C is Open in
    # Weather Center, so K, the hard sound of compact; free on this bar.
    "weather.report_style": "Ctrl+Shift+K",
    # File > Back Up Family Settings and Restore Family Settings: the keys Quill
    # Radio, QUILL Cast, QUILL Player and QUILL Scan give the same two rows (rule 2),
    # once-a-year commands on a long key (rule 9). Free on this bar.
    "weather.family_backup": "Ctrl+Shift+F10",
    "weather.family_restore": "Ctrl+Shift+F11",
    **SMALL_APP_AI_KEYMAPS["weather"],  # AI rows, rule-11 comments: app_keymaps_ai.py
}
