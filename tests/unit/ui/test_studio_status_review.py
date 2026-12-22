"""Regression tests for the live and recording status review field."""

from quill.ui.studio_status_review import refresh_status_text


class _Status:
    def __init__(self) -> None:
        self.value = "Recording 00:15. Microphone on."
        self.focused = True
        self.selection = (10, 15)
        self.changes = 0

    def HasFocus(self) -> bool:
        return self.focused

    def GetValue(self) -> str:
        return self.value

    def ChangeValue(self, value: str) -> None:
        self.value = value
        self.selection = (0, 0)
        self.changes += 1


def test_ticks_do_not_rewrite_a_focused_status_field() -> None:
    control = _Status()
    refresh_status_text(control, "Recording 00:16. Microphone on.")
    refresh_status_text(control, "Recording 00:17. Microphone on.")

    assert control.value == "Recording 00:15. Microphone on."
    assert control.selection == (10, 15)
    assert control.changes == 0


def test_next_tick_after_leaving_status_shows_latest_value_once() -> None:
    control = _Status()
    refresh_status_text(control, "Recording 00:16. Microphone on.")
    control.focused = False
    latest = "Recording 00:21. Microphone muted."
    refresh_status_text(control, latest)
    refresh_status_text(control, latest)

    assert control.value == latest
    assert control.changes == 1
