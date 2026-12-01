"""New Folder places the folder under the one picked, even among duplicate names (#3809)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.ui.podcasts import folder_prompt, folder_prompts


def test_duplicate_folder_names_pick_the_chosen_parent(monkeypatch: pytest.MonkeyPatch) -> None:
    folders = [
        SimpleNamespace(id="first", name="Shows"),
        SimpleNamespace(id="second", name="Shows"),
    ]
    added: list[tuple[str, Any]] = []
    library = SimpleNamespace(
        folders=folders,
        add_folder=lambda name, parent_folder_id=None: added.append((name, parent_folder_id)),
    )

    class _Picker:
        def __init__(self, *_a: Any, **_k: Any) -> None:
            self.selected = 0

        def SetSelection(self, index: int) -> None:  # noqa: N802
            self.selected = index

        def ShowModal(self) -> int:  # noqa: N802
            self.selected = 2  # the second "Shows" (row 0 is the top level)
            return wx.ID_OK

        def GetSelection(self) -> int:  # noqa: N802
            return self.selected

        def GetStringSelection(self) -> str:  # noqa: N802
            return "Shows"

        def Destroy(self) -> None:  # noqa: N802
            pass

    monkeypatch.setattr(wx, "SingleChoiceDialog", _Picker)
    monkeypatch.setattr(folder_prompt, "folder_name_prompt", lambda _p, announce: "Kids")
    assert folder_prompts.create_folder_prompt(None, library, announce=lambda _t: None)
    assert added == [("Kids", "second")]
