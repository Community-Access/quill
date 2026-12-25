"""The Quillins Manager's list and details follow Enable, Disable, Reload, Remove.

#4706 row 8. The real dialog is built, with real controls, over a synthetic
model of installed Quillins: nothing is read from or written to disk, and the
dialog is never shown. The stand-in for ``_show_modal_dialog`` presses the
buttons the way a key press would, by sending each one its button event.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

import quill.ui.main_frame_quillins as manager_module
from quill.core.quillins.loader import InstalledExtension
from quill.ui.main_frame_quillins import QuillinsMenuMixin


class _Model:
    """The Quillins 'on disk'. Every read hands out fresh snapshots."""

    def __init__(self, tmp_path: Path, ids: list[str]) -> None:
        self.items = [
            InstalledExtension(id=i, directory=tmp_path / i, manifest=None, enabled=False)
            for i in ids
        ]
        self.reads = 0

    def installed(self) -> list[InstalledExtension]:
        self.reads += 1
        return [replace(item) for item in self.items]

    def set_enabled(self, quillin_id: str, enabled: bool) -> None:
        self.items = [
            replace(item, enabled=enabled) if item.id == quillin_id else item for item in self.items
        ]

    def remove(self, quillin_id: str) -> bool:
        before = len(self.items)
        self.items = [item for item in self.items if item.id != quillin_id]
        return len(self.items) < before


class _Host(QuillinsMenuMixin):
    def __init__(self, wx: Any, model: _Model, script: Callable[[Any, Any], None]) -> None:
        self._wx = wx
        self.frame = wx.Frame(None)
        self.model = model
        self.script = script
        self.said: list[str] = []
        self.rebuilt = 0
        self.confirm_remove = True

    def _quillins_enabled(self) -> bool:
        return True

    def _installed_quillins(self) -> list[Any]:
        return self.model.installed()

    def _register_quillin_contributions(self) -> None:
        self.rebuilt += 1

    def _build_menu(self) -> None:
        pass

    def _announce(self, message: str) -> None:
        self.said.append(message)

    def _show_modal_dialog(self, dialog: Any, title: str) -> int:
        if title == "Remove Quillin":
            return self._wx.ID_YES if self.confirm_remove else self._wx.ID_NO
        assert title == "Quillins Manager"
        self.script(_Driver(self._wx, dialog), self)
        return self._wx.ID_OK


class _Driver:
    """The dialog as a keyboard user meets it: a list, a details box, buttons."""

    def __init__(self, wx: Any, dialog: Any) -> None:
        self.wx = wx
        self.dialog = dialog
        self.chooser = next(c for c in dialog.GetChildren() if isinstance(c, wx.ListBox))
        self.details = next(c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl))

    def rows(self) -> list[str]:
        return list(self.chooser.GetItems())

    def selected(self) -> str:
        index = self.chooser.GetSelection()
        return "" if index < 0 else self.chooser.GetString(index)

    def detail(self, field: str) -> str:
        for line in self.details.GetValue().splitlines():
            if line.startswith(f"{field}: "):
                return line.split(": ", 1)[1]
        return ""

    def select(self, index: int) -> None:
        self.chooser.SetSelection(index)
        event = self.wx.CommandEvent(self.wx.EVT_LISTBOX.typeId, self.chooser.GetId())
        event.SetEventObject(self.chooser)
        self.chooser.GetEventHandler().ProcessEvent(event)

    def button(self, label: str) -> Any:
        for child in self.dialog.GetChildren():
            if isinstance(child, self.wx.Button) and child.GetLabel().replace("&", "") == label:
                return child
        raise AssertionError(f"no {label} button")

    def press(self, label: str) -> None:
        button = self.button(label)
        assert button.IsEnabled(), f"{label} is disabled"
        event = self.wx.CommandEvent(self.wx.EVT_BUTTON.typeId, button.GetId())
        event.SetEventObject(button)
        button.GetEventHandler().ProcessEvent(event)


@pytest.fixture
def manager(wx_session_app, wx_call_after, monkeypatch, tmp_path):
    """Open the manager over a synthetic model and run *script* inside it."""
    import wx

    hosts: list[_Host] = []

    def run(
        ids: list[str], script: Callable[[_Driver, _Host], None], *, confirm_remove: bool = True
    ) -> _Host:
        model = _Model(tmp_path, ids)
        monkeypatch.setattr(manager_module, "set_enabled", model.set_enabled)
        monkeypatch.setattr(manager_module, "remove_extension", model.remove)
        host = _Host(wx, model, script)
        host.confirm_remove = confirm_remove
        hosts.append(host)
        host.open_quillins_manager()
        return host

    yield run
    for host in hosts:
        host.frame.Destroy()


IDS = ["com.example.alpha", "com.example.beta", "com.example.gamma"]


def test_enable_and_disable_show_in_the_row_and_the_details(manager) -> None:
    def script(ui: _Driver, _host: _Host) -> None:
        ui.select(1)
        assert ui.selected() == "com.example.beta (disabled)"
        assert ui.detail("Enabled") == "no"

        ui.press("Enable")

        assert ui.selected() == "com.example.beta (enabled)", "the row says what is now true"
        assert ui.detail("Enabled") == "yes"
        assert ui.detail("Id") == "com.example.beta"
        assert ui.rows() == [
            "com.example.alpha (disabled)",
            "com.example.beta (enabled)",
            "com.example.gamma (disabled)",
        ]

        ui.press("Disable")

        assert ui.selected() == "com.example.beta (disabled)"
        assert ui.detail("Enabled") == "no"

    host = manager(IDS, script)

    assert host.said == ["Enabled com.example.beta.", "Disabled com.example.beta."]


def test_remove_takes_the_row_away_and_selects_its_neighbour(manager) -> None:
    def script(ui: _Driver, _host: _Host) -> None:
        ui.select(1)

        ui.press("Remove...")

        assert ui.rows() == ["com.example.alpha (disabled)", "com.example.gamma (disabled)"]
        assert ui.selected() == "com.example.gamma (disabled)", "the row that took its place"
        assert ui.detail("Id") == "com.example.gamma", "details are the selected row's"

        ui.press("Remove...")  # now the last row

        assert ui.rows() == ["com.example.alpha (disabled)"]
        assert ui.selected() == "com.example.alpha (disabled)", "the new last row"
        assert ui.detail("Id") == "com.example.alpha"

    host = manager(IDS, script)

    assert host.said == ["Removed com.example.beta.", "Removed com.example.gamma."]
    assert [item.id for item in host.model.items] == ["com.example.alpha"]


def test_removing_the_last_quillin_empties_the_list_and_disables_the_actions(manager) -> None:
    def script(ui: _Driver, _host: _Host) -> None:
        ui.press("Remove...")

        assert ui.rows() == ["(no Quillins installed)"]
        assert ui.selected() == ""
        assert ui.details.GetValue() == "No Quillin selected."
        for label in ("Enable", "Disable", "Reload", "Remove..."):
            assert not ui.button(label).IsEnabled(), label

    host = manager(["com.example.only"], script)

    assert host.said == ["Removed com.example.only."]


def test_a_declined_remove_changes_nothing(manager) -> None:
    def script(ui: _Driver, _host: _Host) -> None:
        ui.select(2)
        ui.press("Remove...")
        assert len(ui.rows()) == 3
        assert ui.selected() == "com.example.gamma (disabled)"

    host = manager(IDS, script, confirm_remove=False)

    assert [item.id for item in host.model.items] == IDS and host.said == []


def test_reload_shows_what_changed_on_disk_and_keeps_the_selection(manager) -> None:
    def script(ui: _Driver, host: _Host) -> None:
        ui.select(2)  # gamma
        # Behind the dialog's back: beta is deleted, gamma is switched on, and
        # a new Quillin appears ahead of everything.
        host.model.remove("com.example.beta")
        host.model.set_enabled("com.example.gamma", True)
        host.model.items.insert(
            0,
            InstalledExtension(
                id="com.example.aardvark",
                directory=host.model.items[0].directory,
                manifest=None,
                enabled=True,
            ),
        )

        ui.press("Reload")

        assert ui.rows() == [
            "com.example.aardvark (enabled)",
            "com.example.alpha (disabled)",
            "com.example.gamma (enabled)",
        ]
        assert ui.selected() == "com.example.gamma (enabled)", "the same Quillin, where it is now"
        assert ui.detail("Id") == "com.example.gamma" and ui.detail("Enabled") == "yes"

        # And the buttons act on what is selected now, not on a stale object.
        ui.press("Disable")
        assert ui.selected() == "com.example.gamma (disabled)"

    host = manager(IDS, script)

    assert host.said == ["Reloaded Quillins from disk.", "Disabled com.example.gamma."]
    assert [(i.id, i.enabled) for i in host.model.items][-1] == ("com.example.gamma", False)


def test_reload_when_the_selected_quillin_has_gone_keeps_the_position(manager) -> None:
    def script(ui: _Driver, host: _Host) -> None:
        ui.select(1)  # beta
        host.model.remove("com.example.beta")

        ui.press("Reload")

        assert ui.rows() == ["com.example.alpha (disabled)", "com.example.gamma (disabled)"]
        assert ui.selected() == "com.example.gamma (disabled)"
        assert ui.detail("Id") == "com.example.gamma"

    host = manager(IDS, script)

    assert host.said == ["Reloaded Quillins from disk."]
