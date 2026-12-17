"""#4467. Exercise the language setting without retrieving any dictionary."""

from __future__ import annotations

import json

import pytest

from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable
from tests.uia.test_dialog_accessibility import _open_dialog_via_keys

pytestmark = pytest.mark.uia


def test_lite_language_access_key_tab_help_decline_and_focus(lite_recording_app) -> None:
    from pywinauto.timings import wait_until

    app = lite_recording_app
    main = app.main_window

    def open_language():
        prefs = _open_dialog_via_keys(app, "^,", "Preferences")
        prefs.type_keys("%l", set_foreground=False)
        lang = prefs.child_window(
            control_type="ComboBox", title_re="^Spelling and document language:?$"
        )
        lang.wait("enabled visible", timeout=5)
        wait_until(5, 0.1, lang.has_keyboard_focus)
        return prefs, lang

    def editor_focus():
        return any(
            c.has_keyboard_focus() and c.element_info.control_type in {"Edit", "Document"}
            for c in main.descendants()
        )

    prefs, lang = open_language()
    records = scan_window(prefs)
    assert records
    offenders = unnamed_focusable(records)
    assert not offenders, summarize(offenders)
    assert all(row.control_type for row in records if row.focusable)
    prefs.type_keys("+{TAB}", set_foreground=False)
    spelling = prefs.child_window(control_type="CheckBox", title="Check spelling as I type")
    wait_until(5, 0.1, spelling.has_keyboard_focus)
    prefs.type_keys("{TAB}{TAB}", set_foreground=False)
    quotes = prefs.child_window(control_type="CheckBox", title="Curl quotes as I type")
    wait_until(5, 0.1, quotes.has_keyboard_focus)
    prefs.type_keys("+{TAB}", set_foreground=False)
    wait_until(5, 0.1, lang.has_keyboard_focus)

    prefs.type_keys("{F1}", set_foreground=False)
    help_window = prefs.child_window(title_re="^Help: .*", control_type="Window")
    help_window.wait("enabled visible", timeout=5)
    help_body = help_window.child_window(title="Help text")
    help_body.wait("enabled visible", timeout=5)
    wait_until(5, 0.1, help_body.has_keyboard_focus)
    assert help_body.element_info.control_type in {"Edit", "Document"}
    help_window.type_keys("{ESC}", set_foreground=False)
    help_window.wait_not("visible", timeout=5)
    wait_until(5, 0.1, lang.has_keyboard_focus)
    prefs.type_keys("{END}{ESC}", set_foreground=False)
    prefs.wait_not("visible", timeout=5)
    wait_until(5, 0.1, editor_focus)

    # Cancel left the original selection in force. The same new choice should
    # still ask on OK. French is the only optional item on this test host.
    prefs, lang = open_language()
    prefs.type_keys("{END}{ENTER}", set_foreground=False)
    confirm = main.child_window(title="Spell Check Language", control_type="Window")
    confirm.wait("enabled visible", timeout=5)
    decline = confirm.child_window(control_type="Button", title="No")
    wait_until(5, 0.1, decline.has_keyboard_focus)
    confirm.type_keys("{SPACE}", set_foreground=False)
    confirm.wait_not("visible", timeout=5)
    wait_until(5, 0.1, editor_focus)
    settings = app.data_dir / "lite" / "settings.json"
    assert json.loads(settings.read_text(encoding="utf-8"))["spellcheck_language"] == "fr_FR"
