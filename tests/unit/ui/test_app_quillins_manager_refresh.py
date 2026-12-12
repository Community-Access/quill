"""The companion-app Quillins Manager shows the host's state after each action.

Finding #3573 (tracker #3849): the Manager read ``installed()`` once, so after
Disable the row still said "(enabled)" and the details still said
"Enabled: yes"; a removed Quillin stayed listed; and Remove announced
"Removed" even when ``remove_extension`` refused (a bundled Quillin). These
tests drive the real dialog against a fake host whose ``installed()`` returns
fresh snapshots, the way ``QuillinAppHost`` does.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.quillins import loader  # noqa: E402
from quill.ui.app_quillins import QuillinsAppMixin  # noqa: E402


@dataclass
class _Snapshot:
    id: str
    directory: Path
    enabled: bool
    manifest: Any = None
    errors: tuple[str, ...] = ()


class _FakeHost:
    """Holds the truth; ``installed()`` hands out fresh snapshots each call."""

    def __init__(self, entries: dict[str, bool]) -> None:
        self.entries = dict(entries)
        self.loads = 0

    def installed(self) -> list[_Snapshot]:
        return [
            _Snapshot(id=key, directory=Path("x") / key, enabled=value)
            for key, value in self.entries.items()
        ]

    def load(self) -> None:
        self.loads += 1


class _Features:
    def is_enabled(self, _feature: str) -> bool:
        return True


class _Frame(QuillinsAppMixin):
    def __init__(self, parent: Any, host: _FakeHost, script: Any) -> None:
        self._wx = wx
        self.frame = parent
        self.features = _Features()
        self._app_host = host
        self._quillin_app_id = "radio"
        self.spoken: list[str] = []
        self._script = script
        self.confirm_answer = wx.ID_YES

    def _announce(self, message: str) -> None:
        self.spoken.append(message)

    def _reload_quillins_menu(self) -> None:
        pass

    def _show_modal_dialog(self, dialog: Any, title: str) -> int:
        if title == "Remove Quillin":
            return self.confirm_answer
        assert title == "Quillins Manager"
        self._script(dialog)
        return wx.ID_OK


def _widgets(dialog: Any) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for child in dialog.GetChildren():
        if isinstance(child, wx.ListBox):
            found["list"] = child
        elif isinstance(child, wx.TextCtrl):
            found["details"] = child
        elif isinstance(child, wx.Button):
            found[child.GetLabel().replace("&", "").rstrip(".")] = child
    return found


def _click(button: Any) -> None:
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


def _select(listbox: Any, index: int) -> None:
    listbox.SetSelection(index)
    event = wx.CommandEvent(wx.wxEVT_LISTBOX, listbox.GetId())
    event.SetEventObject(listbox)
    event.SetInt(index)
    listbox.GetEventHandler().ProcessEvent(event)


def _rows(listbox: Any) -> list[str]:
    return [listbox.GetString(i) for i in range(listbox.GetCount())]


@pytest.fixture
def parent(wx_session_app: Any, wx_call_after: Any) -> Any:
    wx_call_after()
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


def _run(parent: Any, host: _FakeHost, script: Any) -> _Frame:
    window = _Frame(parent, host, script)
    window.open_quillins_manager()
    return window


def test_disable_and_enable_update_the_row_and_details(parent, monkeypatch) -> None:
    host = _FakeHost({"alpha": True, "beta": True})

    def fake_set_enabled(extension_id: str, enabled: bool, **_kw: Any) -> None:
        host.entries[extension_id] = enabled

    monkeypatch.setattr(loader, "set_enabled", fake_set_enabled)
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        w = _widgets(dialog)
        _select(w["list"], 1)
        _click(w["Disable"])
        seen["after_disable"] = (
            _rows(w["list"]),
            w["list"].GetSelection(),
            w["details"].GetValue(),
        )
        _click(w["Enable"])
        seen["after_enable"] = (_rows(w["list"]), w["list"].GetSelection(), w["details"].GetValue())

    window = _run(parent, host, script)

    rows, selection, details = seen["after_disable"]
    assert rows == ["alpha (enabled)", "beta (disabled)"]
    assert selection == 1
    assert "Id: beta" in details and "Enabled: no" in details
    rows, selection, details = seen["after_enable"]
    assert rows == ["alpha (enabled)", "beta (enabled)"]
    assert selection == 1
    assert "Enabled: yes" in details
    assert window.spoken == ["Disabled beta.", "Enabled beta."]


def test_remove_drops_the_row_and_selects_a_neighbour(parent, monkeypatch) -> None:
    host = _FakeHost({"alpha": True, "beta": True, "gamma": True})

    def fake_remove(extension_id: str, **_kw: Any) -> bool:
        del host.entries[extension_id]
        return True

    monkeypatch.setattr(loader, "remove_extension", fake_remove)
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        w = _widgets(dialog)
        _select(w["list"], 1)
        _click(w["Remove"])
        seen["rows"] = _rows(w["list"])
        seen["selection"] = w["list"].GetSelection()
        seen["details"] = w["details"].GetValue()

    window = _run(parent, host, script)

    assert seen["rows"] == ["alpha (enabled)", "gamma (enabled)"]
    assert seen["selection"] == 1
    assert "Id: gamma" in seen["details"]
    assert window.spoken == ["Removed beta."]


def test_removing_the_last_quillin_leaves_an_empty_list(parent, monkeypatch) -> None:
    host = _FakeHost({"alpha": True})

    def fake_remove(extension_id: str, **_kw: Any) -> bool:
        del host.entries[extension_id]
        return True

    monkeypatch.setattr(loader, "remove_extension", fake_remove)
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        w = _widgets(dialog)
        _click(w["Remove"])
        seen["rows"] = _rows(w["list"])
        seen["details"] = w["details"].GetValue()
        seen["remove_enabled"] = w["Remove"].IsEnabled()

    window = _run(parent, host, script)

    assert seen["rows"] == ["(no Quillins installed)"]
    assert seen["details"] == "No Quillin selected."
    assert seen["remove_enabled"] is False
    assert window.spoken == ["Removed alpha."]


def test_refused_remove_keeps_the_row_and_says_so(parent, monkeypatch) -> None:
    host = _FakeHost({"bundled": True, "other": False})
    monkeypatch.setattr(loader, "remove_extension", lambda _id, **_kw: False)
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        w = _widgets(dialog)
        _click(w["Remove"])
        seen["rows"] = _rows(w["list"])
        seen["selection"] = w["list"].GetSelection()

    window = _run(parent, host, script)

    assert seen["rows"] == ["bundled (enabled)", "other (disabled)"]
    assert seen["selection"] == 0
    assert len(window.spoken) == 1
    assert window.spoken[0].startswith("bundled was not removed.")
    assert not any(line.startswith("Removed") for line in window.spoken)


def test_declined_confirmation_removes_nothing_and_says_nothing(parent, monkeypatch) -> None:
    host = _FakeHost({"alpha": True})
    calls: list[str] = []
    monkeypatch.setattr(loader, "remove_extension", lambda i, **_kw: calls.append(i) or True)

    def script(dialog: Any) -> None:
        _click(_widgets(dialog)["Remove"])

    window = _Frame(parent, host, script)
    window.confirm_answer = wx.ID_NO
    window.open_quillins_manager()

    assert calls == []
    assert window.spoken == []
