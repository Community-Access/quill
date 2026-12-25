"""The Engine Tools dialog: it shows the warning, and nothing is on until checked (#2571)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai import project_task_words as words  # noqa: E402
from quill.core.ai.project import Project  # noqa: E402
from quill.core.ai.vendor_tools import (  # noqa: E402
    VENDOR_TOOLS,
    VENDOR_TOOLS_WARNING,
    VendorToolChoices,
)


def _read_only_texts(dialog: Any) -> list[Any]:
    return [
        child
        for child in dialog.GetChildren()
        if isinstance(child, wx.TextCtrl) and not child.IsEditable()
    ]


@pytest.mark.parametrize("engine", sorted(VENDOR_TOOLS))
def test_the_dialog_shows_the_whole_warning_in_a_field_a_reader_can_review(
    wx_session_app: Any, engine: str
) -> None:
    from quill.ui.app_context_help import ensure_help_provider
    from quill.ui.project_open_dialog import EngineToolsDialog
    from quill.ui.spoken_name import spoken_name

    ensure_help_provider()  # without one, SetHelpText stores nothing
    tools = list(VENDOR_TOOLS[engine])
    dialog = EngineToolsDialog(None, "The engine", tools, frozenset())
    try:
        fields = _read_only_texts(dialog)
        assert [f.GetValue() for f in fields] == [VENDOR_TOOLS_WARNING]
        about = fields[0]
        # A read-only text field, not a static label: it takes focus, so the
        # warning can be read again line by line, and it has a spoken name.
        assert about.AcceptsFocus()
        assert spoken_name(about) == "About these tools"
        assert about.GetHelpText()
        assert dialog.GetTitle() == words.ENGINE_TOOLS_TITLE
        # Nothing is on until checked, and every box has its own help.
        assert [box.GetLabel() for box in dialog.boxes] == [t.label for t in tools]
        assert not any(box.GetValue() for box in dialog.boxes)
        pairs = list(zip(tools, dialog.boxes, strict=True))
        assert all(tool.description in box.GetHelpText() for tool, box in pairs)
        assert all("each use asks you first" in box.GetHelpText() for box in dialog.boxes)
        assert dialog.checked() == frozenset()
    finally:
        dialog.Destroy()


def _project(tmp_path: Path) -> Project:
    root = tmp_path / "proj"
    root.mkdir()
    return Project(root)


def test_ok_keeps_the_checked_tools_for_this_project_and_cancel_keeps_nothing(
    wx_session_app: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui import project_open_dialog as mod

    project = _project(tmp_path)
    choices = VendorToolChoices(tmp_path / "data", project.key)
    shown: list[str] = []

    def answer(result: int, check: tuple[str, ...]) -> Any:
        def show(dialog: Any, title: str) -> int:
            shown.append(title)
            assert VENDOR_TOOLS_WARNING in [f.GetValue() for f in _read_only_texts(dialog)]
            for tool, box in zip(dialog._tools, dialog.boxes, strict=True):
                box.SetValue(tool.id in check)
            return result

        return show

    monkeypatch.setattr(mod, "show_modal_dialog", answer(wx.ID_CANCEL, ("bash",)))
    mod.edit_engine_tools(None, "copilot", "GitHub Copilot", choices, lambda _text: None)
    assert choices.enabled("copilot") == frozenset()

    monkeypatch.setattr(mod, "show_modal_dialog", answer(wx.ID_OK, ("bash", "edit")))
    mod.edit_engine_tools(None, "copilot", "GitHub Copilot", choices, lambda _text: None)
    assert choices.enabled("copilot") == frozenset({"bash", "edit"})
    assert shown == [words.ENGINE_TOOLS_TITLE] * 2
    # Kept in QUILL's data for this project, never in the project folder, and
    # never for another engine or another project.
    assert project.root not in choices.path.parents
    assert choices.enabled("codex") == frozenset()
    other = Project(tmp_path)
    assert VendorToolChoices(tmp_path / "data", other.key).enabled("copilot") == frozenset()

    # The next visit shows what was kept, already checked.
    seen: list[list[bool]] = []

    def look(dialog: Any, _title: str) -> int:
        seen.append([box.GetValue() for box in dialog.boxes])
        return wx.ID_CANCEL

    monkeypatch.setattr(mod, "show_modal_dialog", look)
    mod.edit_engine_tools(None, "copilot", "GitHub Copilot", choices, lambda _text: None)
    assert seen == [[t.id in {"bash", "edit"} for t in VENDOR_TOOLS["copilot"]]]


def test_an_engine_with_no_tools_of_its_own_says_so_and_opens_nothing(
    wx_session_app: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui import project_open_dialog as mod

    def never(_dialog: Any, _title: str) -> int:
        raise AssertionError("no dialog should open")

    monkeypatch.setattr(mod, "show_modal_dialog", never)
    said: list[str] = []
    choices = VendorToolChoices(tmp_path / "data", _project(tmp_path).key)
    mod.edit_engine_tools(None, "", "This engine", choices, said.append)
    assert said == [words.ENGINE_TOOLS_NONE]
