"""What Shapes the AI: the read-only window, and its route from both editors (#2538)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import wx

from quill.core.ai import shaping_inventory as inventory
from quill.core.ai.shaping_inventory import AVAILABLE, LOADED, ShapingRow
from quill.ui.ai_shaping_window import NO_FILE, NOT_EDITABLE, ShapingFrame, ShapingHooks


@pytest.fixture
def world(wx_session_app: Any, tmp_path: Path):
    notes = tmp_path / "AGENTS.md"
    notes.write_text("Run pytest.\n", encoding="utf-8")
    store = tmp_path / "store.json"
    store.write_text("{}", encoding="utf-8")
    said: list[str] = []
    opened: list[Path] = []
    revealed: list[Path] = []
    available = [
        ShapingRow(AVAILABLE, "connection", "AI in use: GitHub Copilot.", "Change it in Choose."),
        ShapingRow(
            AVAILABLE, "project_note", "Instruction file AGENTS.md.", "Run pytest.", notes, True
        ),
        ShapingRow(AVAILABLE, "custom_instruction", "Custom instruction for Rewrite.", "", store),
    ]
    loaded = [ShapingRow(LOADED, "loaded_note", "Sent this turn: AGENTS.md.", "", notes, True)]
    hooks = ShapingHooks(
        announce=said.append,
        available=lambda: list(available),
        loaded=lambda: list(loaded),
        open_file=opened.append,
        reveal=revealed.append,
    )
    frames: list[ShapingFrame] = []

    def make(**kwargs: Any) -> ShapingFrame:
        frame = ShapingFrame(None, hooks, **kwargs)
        frames.append(frame)
        return frame

    yield make, said, opened, revealed, available, loaded, notes
    for frame in frames:
        if frame:
            frame.Destroy()


def _select(frame: ShapingFrame, control: wx.ListBox, index: int) -> None:
    control.SetSelection(index)
    scope = LOADED if control is frame.loaded else AVAILABLE
    frame._chosen(scope)


def test_the_two_scopes_are_two_named_lists_of_sentences(world) -> None:
    make, said, *_rest = world
    frame = make()

    assert frame.available.GetStrings() == [
        "AI in use: GitHub Copilot.",
        "Instruction file AGENTS.md.",
        "Custom instruction for Rewrite.",
    ]
    assert frame.loaded.GetStrings() == ["Sent this turn: AGENTS.md."]
    assert frame.available.GetName() == inventory.SCOPE_LABELS[AVAILABLE]
    assert frame.loaded.GetName() == inventory.SCOPE_LABELS[LOADED]
    assert said == []  # opening says nothing: the reader reads the window


def test_a_setting_row_has_no_file_and_both_buttons_are_dimmed(world) -> None:
    make, said, opened, revealed, *_rest = world
    frame = make()
    _select(frame, frame.available, 0)

    assert not frame.edit_button.IsEnabled() and not frame.folder_button.IsEnabled()
    assert frame.details.GetValue().startswith("Change it in Choose.")
    frame.edit()
    frame.show_in_folder()
    assert said == [NO_FILE, NO_FILE] and opened == [] and revealed == []


def test_edit_opens_the_file_as_a_document_and_writes_nothing(world) -> None:
    make, said, opened, _revealed, _available, _loaded, notes = world
    frame = make()
    _select(frame, frame.available, 1)
    before = notes.read_bytes()

    assert frame.edit_button.IsEnabled()
    assert f"File: {notes}" in frame.details.GetValue()
    frame.edit()

    assert opened == [notes] and said == []  # the document taking focus is the telling
    assert notes.read_bytes() == before


def test_a_store_quill_keeps_is_shown_in_its_folder_but_not_edited(world) -> None:
    make, said, opened, revealed, *_rest = world
    frame = make()
    _select(frame, frame.available, 2)

    assert not frame.edit_button.IsEnabled() and frame.folder_button.IsEnabled()
    frame.edit()
    frame.show_in_folder()

    assert opened == [] and said[0] == NOT_EDITABLE
    assert [p.name for p in revealed] == ["store.json"]
    assert said[1] == "Showing store.json in File Explorer."


def test_the_buttons_act_on_the_list_last_used(world) -> None:
    make, _said, opened, _revealed, _available, _loaded, notes = world
    frame = make(start=LOADED)
    _select(frame, frame.available, 0)
    _select(frame, frame.loaded, 0)

    frame.edit()

    assert opened == [notes]


def test_refresh_reads_again_keeps_the_selection_and_says_the_counts(world) -> None:
    make, said, _opened, _revealed, available, loaded, notes = world
    frame = make()
    _select(frame, frame.available, 1)
    loaded.append(ShapingRow(LOADED, "context", "Context: nothing is known."))

    frame.refresh(tell=True)

    assert frame.available.GetSelection() == 1
    assert frame.loaded.GetCount() == 2
    assert said == ["Refreshed. 3 set up on this computer, 2 loaded by the current task."]


def test_the_list_that_takes_focus_is_the_one_details_and_the_buttons_follow(world) -> None:
    """Tab into a list selects nothing new, so focus itself must make it the active one."""
    make, said, *_rest = world
    frame = make()
    assert frame.selected().kind == "connection"

    event = wx.FocusEvent(wx.wxEVT_SET_FOCUS, frame.loaded.GetId())
    event.SetEventObject(frame.loaded)
    frame.loaded.GetEventHandler().ProcessEvent(event)

    assert frame.selected().kind == "loaded_note"
    assert frame.edit_button.IsEnabled()
    assert said == []  # the reader says the list and the row; the app adds nothing


def test_refresh_keeps_the_same_row_when_one_appears_above_it(world) -> None:
    make, _said, _opened, _revealed, available, *_rest = world
    frame = make()
    _select(frame, frame.available, 1)  # AGENTS.md

    available.insert(0, ShapingRow(AVAILABLE, "delivery", "Answers open in a window."))
    frame.refresh()

    assert frame.available.GetSelection() == 2
    assert frame.selected().kind == "project_note"


def test_details_say_why_a_setting_row_has_nothing_to_open_and_enter_says_it(world) -> None:
    make, said, opened, *_rest = world
    frame = make()
    _select(frame, frame.available, 0)

    assert NO_FILE in frame.details.GetValue()
    frame.edit()  # what Enter on the row does

    assert said == [NO_FILE] and opened == []


def test_a_list_that_cannot_be_read_is_not_counted_as_a_row(wx_session_app: Any) -> None:
    said: list[str] = []

    def broken() -> list[Any]:
        raise OSError("disk")

    hooks = ShapingHooks(
        announce=said.append, available=lambda: [], loaded=broken, open_file=lambda _p: None
    )
    frame = ShapingFrame(None, hooks)
    try:
        frame.refresh(tell=True)
        assert said == [
            "Refreshed. 0 set up on this computer, "
            "the list of what is loaded by the current task could not be read."
        ]
    finally:
        frame.Destroy()


def test_a_file_that_went_away_is_said_not_opened(world) -> None:
    make, said, opened, revealed, _available, _loaded, notes = world
    frame = make()
    _select(frame, frame.available, 1)
    notes.unlink()

    frame.edit()
    frame.show_in_folder()

    assert opened == [] and revealed == []
    assert said == ["AGENTS.md is no longer there. Press Refresh."] * 2


def test_every_control_has_f1_help_and_no_two_share_an_access_key(world) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText stores nothing without a provider
    make, *_rest = world
    frame = make()
    assert frame.GetHelpText()
    letters: list[str] = []
    for control in _descendants(frame):
        if isinstance(control, (wx.ListBox, wx.TextCtrl, wx.Button)):
            assert control.GetHelpText(), control.GetLabel() or control.GetName()
        label = control.GetLabel() if isinstance(control, (wx.Button, wx.StaticText)) else ""
        if "&" in label:
            letters.append(label[label.index("&") + 1].lower())
    assert len(letters) == len(set(letters)), letters


def _descendants(window: wx.Window) -> list[wx.Window]:
    found: list[wx.Window] = []
    for child in window.GetChildren():
        found.append(child)
        found.extend(_descendants(child))
    return found


# -- the task window's Loaded button ---------------------------------------------- #


def test_the_task_windows_loaded_button_asks_the_app_for_this_task(wx_session_app: Any) -> None:
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    asked: list[Any] = []

    class _Insight:
        def show_loaded(self, window: Any) -> None:
            asked.append(window)

    said: list[str] = []
    hooks = AgentTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _h: None,
        make_host=lambda _b, _n: None,
        insight=_Insight(),
    )
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    window = AgentWindow(None, hooks)
    try:
        assert window.loaded_button.GetHelpText()
        window.show_loaded()
        assert asked == [window] and said == []

        load = window.task_load()
        assert (load.kind, load.title, load.connection, load.turn) == (
            "document",
            "Do a Document Task",
            "copilot",
            0,
        )
        assert "nothing has been loaded" in inventory.loaded_rows(load)[0].sentence
    finally:
        window.Destroy()


def test_a_window_without_an_app_half_says_so_instead_of_doing_nothing(
    wx_session_app: Any,
) -> None:
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow
    from quill.ui.agent_window_insight import NO_INSIGHT

    said: list[str] = []
    hooks = AgentTaskHooks(
        announce=said.append,
        connection="codex",
        make_runner=lambda _a, _h: None,
        make_host=lambda _b, _n: None,
    )
    window = AgentWindow(None, hooks)
    try:
        window.show_loaded()
        assert said == [NO_INSIGHT]
    finally:
        window.Destroy()


# -- QUILL reaches the shared command --------------------------------------------- #


def test_quill_opens_the_inventory_from_the_shared_handler(monkeypatch, tmp_path: Path) -> None:
    import quill.ui.ai_shaping_window as module
    from quill.ui.main_frame_agent_insight import INSIGHT_ROWS
    from quill.ui.main_frame_hosted_ai import HostedAiCommandsMixin

    made: dict[str, Any] = {}

    class _Frame:
        def __init__(self, parent: Any, hooks: Any, *, start: str = "") -> None:
            made.update(parent=parent, hooks=hooks, start=start)

    class _Host:
        data_dir = tmp_path
        settings = None
        ai_service = None

    class _Quill(HostedAiCommandsMixin):
        def __init__(self) -> None:
            self.frame = object()
            self.said: list[str] = []
            self._host = _Host()

        def _announce(self, message: str) -> None:
            self.said.append(message)

        def _ai_host(self) -> Any:
            return self._host

        def _ai_switched_on(self) -> bool:
            return True

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(module, "ShapingFrame", _Frame)
    monkeypatch.setattr(HostedAiCommandsMixin, "_open_ai_window", lambda self, name, build: build())
    quill = _Quill()

    quill.cmd_ai_what_shapes()

    assert made["parent"] is quill.frame and made["start"] == ""
    assert made["hooks"].loaded()[0].sentence == inventory.NO_TASK
    assert any(row.kind == "memory" for row in made["hooks"].available())
    assert quill.said == []
    assert ("tools.ai_what_shapes", "What Shapes the AI...", "cmd_ai_what_shapes") in INSIGHT_ROWS


def test_the_loaded_list_follows_the_task_window_that_asked(monkeypatch, tmp_path: Path) -> None:
    import quill.ui.ai_shaping_window as module
    from quill.ui.main_frame_hosted_ai import HostedAiCommandsMixin

    made: dict[str, Any] = {}

    class _Frame:
        def __init__(self, parent: Any, hooks: Any, *, start: str = "") -> None:
            made.update(hooks=hooks, start=start)

    class _Host:
        data_dir = tmp_path
        settings = None
        ai_service = None

    class _Quill(HostedAiCommandsMixin):
        frame = object()
        _host = _Host()

        def _announce(self, _message: str) -> None:
            pass

        def _ai_host(self) -> Any:
            return self._host

        def _ai_switched_on(self) -> bool:
            return True

    class _TaskWindow:
        _running = True

        def task_load(self) -> Any:
            return inventory.TaskLoad(kind="app", title="Find and Record", turn=2, running=True)

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(module, "ShapingFrame", _Frame)
    monkeypatch.setattr(HostedAiCommandsMixin, "_open_ai_window", lambda self, name, build: build())
    quill = _Quill()

    quill._ai_insight().show_loaded(_TaskWindow())

    assert made["start"] == LOADED
    assert made["hooks"].loaded()[0].sentence.startswith("Find and Record, turn 2, running now")
