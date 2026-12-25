"""#4690 row 8: hiding the status-bar cell you are on leaves focus somewhere real.

Checked on its own, through ``_hide_statusbar_cell`` (the cell's context menu,
"Hide this item"), not through the job-progress path that
``test_notification_focus.py`` covers. The rule: the hidden cell's button is
destroyed, so before it goes focus moves to the Status Message cell -- the one
cell that cannot be hidden, so it is always there to land on. A cell hidden
while focus is elsewhere moves nothing.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.ui import main_frame_statusbar as status
from quill.ui.main_frame_statusbar import StatusBarMixin

ORDER = ["position", "message", "word_count", "encoding"]


class _Cell:
    def __init__(self, bar: _Host, name: str) -> None:
        self.bar, self.name, self.destroyed = bar, name, False

    def SetHelpText(self, _text: str) -> None:  # noqa: N802
        pass

    def MoveAfterInTabOrder(self, _other: object) -> None:  # noqa: N802
        pass

    def HasFocus(self) -> bool:  # noqa: N802
        return self.bar.focus == self.name

    def SetFocus(self) -> None:  # noqa: N802
        assert not self.destroyed, "focus must never be sent to a destroyed cell"
        self.bar.focus = self.name
        self.bar.focus_moves.append(self.name)

    def Destroy(self) -> None:  # noqa: N802
        assert not self.HasFocus(), "a cell is never destroyed while it holds focus"
        self.destroyed = True


class _Host(StatusBarMixin):
    _STATUS_BAR_LABELS = {"position": "Position", "word_count": "Words", "encoding": "Encoding"}

    def __init__(self) -> None:
        self._wx = SimpleNamespace(EXPAND=1, ALL=2)
        self.statusbar = Mock()
        self._statusbar_sizer = Mock()
        self.settings = SimpleNamespace(status_bar_order=list(ORDER), status_bar_hidden=[])
        self.focus = ""
        self.focus_moves: list[str] = []
        self.said: list[str] = []
        self._active_statusbar_cell_index = 0
        self._build_statusbar_cells()

    def _statusbar_items(self) -> list[str]:
        hidden = set(self.settings.status_bar_hidden)
        return [item for item in self.settings.status_bar_order if item not in hidden]

    def _statusbar_help_text(self, item: str) -> str:
        return item

    def _refresh_statusbar(self) -> None:
        pass

    def _relayout_statusbar(self) -> None:
        pass

    def _set_status(self, message: str) -> None:
        self.said.append(message)

    def cell(self, name: str) -> _Cell:
        return next(c.button for c in self._statusbar_cells if c.item == name)


@pytest.fixture
def host(monkeypatch) -> _Host:
    monkeypatch.setattr(status, "make_status_cell", lambda owner, name, _menu: _Cell(owner, name))
    monkeypatch.setattr(status, "save_settings", lambda _settings: None)
    return _Host()


@pytest.mark.parametrize("hidden", ["position", "word_count", "encoding"])
def test_hiding_the_focused_cell_moves_focus_to_the_message_cell(host: _Host, hidden: str) -> None:
    going = host.cell(hidden)
    going.SetFocus()
    host.focus_moves.clear()

    host._hide_statusbar_cell(hidden)

    assert going.destroyed
    assert host.focus_moves == ["message"], "one move, to the cell that always survives"
    survivors = [cell.item for cell in host._statusbar_cells]
    assert hidden not in survivors and "message" in survivors
    # Arrowing on from here starts from the cell focus is really on.
    assert survivors[host._active_statusbar_cell_index] == "message"
    assert host.cell("message").HasFocus()
    assert host.settings.status_bar_hidden == [hidden]
    assert len(host.said) == 1 and host.said[0].startswith("Hid ")


def test_hiding_a_cell_focus_is_not_on_moves_nothing(host: _Host) -> None:
    host.cell("position").SetFocus()
    host.focus_moves.clear()

    host._hide_statusbar_cell("encoding")

    assert host.focus_moves == [] and host.focus == "position"
    assert [cell.item for cell in host._statusbar_cells][host._active_statusbar_cell_index] == (
        "position"
    )


def test_hiding_a_cell_with_focus_in_the_document_moves_nothing(host: _Host) -> None:
    host.focus = "editor"
    host._hide_statusbar_cell("word_count")
    assert host.focus_moves == [] and host.focus == "editor"


def test_the_message_cell_is_never_hidden_so_there_is_always_somewhere_to_land(
    host: _Host,
) -> None:
    host.cell("message").SetFocus()
    host.focus_moves.clear()
    host._hide_statusbar_cell("message")
    assert host.said == ["Status Message cannot be hidden"]
    assert host.focus_moves == [] and host.cell("message").HasFocus()
    assert host.settings.status_bar_hidden == []
