"""Drive Progress from the editor on a clean UIA profile. No speech trace required."""

from __future__ import annotations

import pytest

from tests.uia.a11y_scan import (
    focus_in,
    scan_window,
    summarize,
    unnamed_focusable,
    wait_focus,
)

pytestmark = pytest.mark.uia


def _open_progress(app, attempts: int = 3):
    """Ctrl+Shift+PageUp, retried: a freshly launched window can lose its first
    accelerator to a foreground race (seen on CI runners, and the reason
    ``_open_dialog_via_keys`` retries). The window must still open by key."""
    from pywinauto import Desktop

    window = Desktop(backend="uia").window(
        process=app.process.pid, title_re="Progress - .*", control_type="Window"
    )
    last: Exception | None = None
    for _ in range(attempts):
        gone = app.exit_status()
        if gone:
            raise AssertionError(f"{gone}, so Ctrl+Shift+PageUp has nothing to type into")
        if not window.exists(timeout=0):
            # Not opened by an earlier, slow attempt: press it (again).
            app.main_window.set_focus()
            app.main_window.type_keys("^+{PGUP}")
        try:
            window.wait("visible enabled ready", timeout=10)
            return window
        except Exception as exc:  # noqa: BLE001 - retry the keystroke
            last = exc
    raise AssertionError(f"Progress never opened via Ctrl+Shift+PageUp: {last}")


def test_progress_keyboard_round_trip(quill_app) -> None:
    from pywinauto.timings import wait_until

    main = quill_app.main_window
    window = _open_progress(quill_app)
    records = scan_window(window)
    assert records
    offenders = unnamed_focusable(records)
    assert not offenders, "; ".join(summarize(offenders))
    assert all(record.control_type for record in records if record.focusable)

    def focused(parent) -> str:
        return focus_in(parent)

    # An empty queue has only one placeholder. Native list controls may put
    # UIA focus on the item or on the list itself.
    empty_list = {"Jobs", "Nothing is running in the background."}
    wait_focus(lambda: focused(window) in empty_list, "the Jobs list")
    for label in ("Details", "Minimize to Status Bar", "Settings", "Show this window", "Close"):
        window.type_keys("{TAB}", set_foreground=False)
        wait_focus(lambda prefix=label: focused(window).startswith(prefix), label, timeout=4)
    window.type_keys("{ESC}", set_foreground=False)
    window.wait_not("visible", timeout=5)
    wait_until(5, 0.1, lambda: any(c.has_keyboard_focus() for c in main.descendants()))


@pytest.mark.parametrize("fixture", ["recording_app", "lite_recording_app"])
def test_progress_settings_go_back_without_changing_accounts(request, fixture):
    """Open both nested dialogs by keyboard with no access to a real key store."""
    from pywinauto.timings import wait_until

    app = request.getfixturevalue(fixture)
    main = app.main_window
    window = _open_progress(app)
    settings = window.child_window(control_type="Button", title_re="^Settings.*")
    settings.wait("visible enabled", timeout=5)
    wait_focus(
        lambda: focus_in(window) in {"Jobs", "Nothing is running in the background."},
        "the Jobs list",
    )
    # Work from the empty list. The unavailable actions should be skipped.
    for name in ("Details", "Minimize to Status Bar", "Settings"):
        window.type_keys("{TAB}", set_foreground=False)
        wait_until(
            5,
            0.1,
            lambda name=name: any(
                c.has_keyboard_focus() and (c.element_info.name or "").startswith(name)
                for c in window.descendants()
            ),
        )

    def owner_title(owner) -> str:
        try:
            return owner.window_text()
        except Exception:  # noqa: BLE001 - diagnostics only
            return "(unknown)"

    def help_on(owner):
        owner.type_keys("{F1}", set_foreground=False)
        help_window = owner.child_window(title_re="^Help: .*", control_type="Window")
        help_window.wait("enabled visible", timeout=5)
        text = help_window.child_window(title="Help text")
        try:
            text.wait("visible enabled", timeout=5)
        except Exception as exc:  # noqa: BLE001 - say what the help window holds
            held = "; ".join(summarize(scan_window(help_window)))
            raise AssertionError(
                f"'Help text' not visible and enabled in {owner_title(owner)} help "
                f"({_state(text)}): {held}"
            ) from exc
        wait_until(5, 0.1, text.has_keyboard_focus)
        help_window.type_keys("{ESC}", set_foreground=False)
        help_window.wait_not("visible", timeout=5)

    picker = window.child_window(title="Progress Settings", control_type="Window")
    choices = picker.child_window(control_type="List")
    first = choices.child_window(title="App settings", control_type="ListItem")
    window.type_keys("{SPACE}", set_foreground=False)
    picker.wait("visible enabled", timeout=5)
    records = scan_window(picker)
    assert records
    offenders = unnamed_focusable(records)
    assert not offenders, "; ".join(summarize(offenders))
    assert all(row.control_type for row in records if row.focusable)
    choices.wait("visible enabled", timeout=5)
    wait_focus(
        lambda: choices.has_keyboard_focus() or first.has_keyboard_focus(),
        "the Progress Settings choices",
    )
    wait_until(5, 0.1, first.is_selected)
    help_on(picker)
    wait_until(5, 0.1, lambda: choices.has_keyboard_focus() or first.has_keyboard_focus())
    for button in ("OK", "Cancel"):
        picker.type_keys("{TAB}", set_foreground=False)
        control = picker.child_window(title=button, control_type="Button")
        wait_until(5, 0.1, control.has_keyboard_focus)
    picker.type_keys("{ESC}", set_foreground=False)
    picker.wait_not("visible", timeout=5)
    wait_until(5, 0.1, settings.has_keyboard_focus)

    # Re-open by mnemonic. Use fresh specifications after the first dialog is destroyed.
    window.type_keys("%t", set_foreground=False)
    picker.wait("visible enabled", timeout=5)
    cloud = picker.child_window(title="Set Up Cloud Transcription", control_type="ListItem")
    picker.type_keys("{END}", set_foreground=False)
    wait_until(5, 0.1, cloud.is_selected)
    picker.type_keys("{ENTER}", set_foreground=False)
    picker.wait_not("visible", timeout=5)
    setup = window.child_window(title="Set Up Cloud Transcription", control_type="Window")
    setup.wait("visible enabled", timeout=5)
    service = setup.child_window(title_re="^Service:?$", control_type="ComboBox")
    wait_until(5, 0.1, service.has_keyboard_focus)
    help_on(setup)
    wait_until(5, 0.1, service.has_keyboard_focus)
    setup.type_keys("{ESC}", set_foreground=False)
    setup.wait_not("visible", timeout=5)
    wait_until(5, 0.1, settings.has_keyboard_focus)
    window.type_keys("{ESC}", set_foreground=False)
    window.wait_not("visible", timeout=5)
    wait_until(5, 0.1, lambda: any(c.has_keyboard_focus() for c in main.descendants()))


def _state(spec) -> str:
    """Which of exists, visible and enabled a window specification fails."""
    try:
        if not spec.exists(timeout=0):
            return "not found"
        control = spec.wrapper_object()
        return (
            f"exists, visible={control.is_visible()}, enabled={control.is_enabled()}, "
            f"rect={control.rectangle()}"
        )
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        return f"unknown: {exc}"
