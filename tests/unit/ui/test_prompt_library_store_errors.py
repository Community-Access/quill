from __future__ import annotations

from types import SimpleNamespace

import pytest


def test_prompt_new_save_failure_is_plain_message(monkeypatch: pytest.MonkeyPatch) -> None:
    wx = pytest.importorskip("wx")
    from quill.core.storage import StoreUnreadableError
    from quill.ui import prompt_library_dialog as mod

    class FakeEditDialog:
        def __init__(self, _parent: object) -> None:
            pass

        def show(self) -> int:
            return wx.ID_OK

        def get_values(self) -> tuple[str, str, str]:
            return ("Name", "Text", "Custom")

        def close(self) -> None:
            pass

    class FailingLibrary:
        def add(self, _name: str, _text: str, _category: str) -> None:
            raise StoreUnreadableError("prompts.json has one bad row.", damaged=True)

    messages: list[str] = []
    monkeypatch.setattr(mod, "PromptEditDialog", FakeEditDialog)
    monkeypatch.setattr(
        mod,
        "show_message_box",
        lambda message, *_args, **_kwargs: messages.append(message) or wx.OK,
    )

    host = SimpleNamespace(
        dialog=object(),
        _lib=FailingLibrary(),
        _rebuild_list=lambda: pytest.fail("rebuild after failed save"),
        _listbox=SimpleNamespace(SetName=lambda _name: None),
        _announce=lambda _message: None,
    )
    mod.PromptLibraryDialog._on_new(host, None)

    assert len(messages) == 1
    assert "Prompt was not saved" in messages[0]
