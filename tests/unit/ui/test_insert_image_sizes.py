"""Insert Image says when a width or height is not a size (#4698 row 16)."""

from __future__ import annotations

import pytest

pytest.importorskip("wx")

from quill.ui.insert_image_dialog import InsertImageDialog  # noqa: E402


class _Field:
    def __init__(self, value: str) -> None:
        self.value = value
        self.focused = False

    def GetValue(self) -> str:  # noqa: N802
        return self.value

    def SetFocus(self) -> None:  # noqa: N802
        self.focused = True


class _Label:
    def __init__(self) -> None:
        self.text = ""

    def SetLabel(self, text: str) -> None:  # noqa: N802
        self.text = text

    def GetLabel(self) -> str:  # noqa: N802
        return self.text


class _Check:
    def __init__(self, on: bool = False) -> None:
        self.on = on

    def GetValue(self) -> bool:  # noqa: N802
        return self.on


def _dialog(width: str, height: str = "") -> tuple[InsertImageDialog, list[str]]:
    dialog = InsertImageDialog.__new__(InsertImageDialog)
    said: list[str] = []
    dialog._announce = said.append
    dialog._path_ctrl = _Field("C:/pictures/cat.png")
    dialog._alt_ctrl = _Field("A cat asleep on a keyboard")
    dialog._decorative_check = _Check()
    dialog._width_ctrl = _Field(width)
    dialog._height_ctrl = _Field(height)
    dialog._responsive_check = _Check()
    dialog._caption_ctrl = _Field("")
    dialog._status = _Label()
    dialog._result = None
    dialog._request = None
    return dialog, said


@pytest.mark.parametrize("bad", ["0", "-5", "wide", "3.5"])
def test_a_width_that_is_not_a_size_is_said_and_nothing_is_inserted(bad: str) -> None:
    dialog, said = _dialog(bad)
    dialog._on_insert(None)
    assert said == ["Width must be a whole number of pixels above 0, such as 300."]
    assert dialog._request is None
    assert dialog._width_ctrl.focused
    assert dialog._alt_ctrl.GetValue() == "A cat asleep on a keyboard"  # kept


def test_a_bad_height_is_named_as_the_height() -> None:
    dialog, said = _dialog("300", "tall")
    dialog._on_insert(None)
    assert said[0].startswith("Height must be")


def test_pixels_written_with_px_are_understood() -> None:
    dialog, _said = _dialog("300px")
    assert dialog._read_int(dialog._width_ctrl) == 300
    assert dialog._size_problem() == ""
