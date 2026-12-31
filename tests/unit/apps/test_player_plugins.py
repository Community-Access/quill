"""QUILL Player's plugins in the real window: off by default, asked about, and accessible.

``winamp.md`` Part 5, Phase 1. What a listener meets: three rows on Sound >
Plugins with their keys; nothing changes until plugins are turned on; turning
them on asks first; the chain is a plain list with buttons; a plugin's settings
are controls named in the plugin's own words with no access keys of their own;
and the directory says what each plugin does and how it is installed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.media.plugin_host.library import plugin_root  # noqa: E402
from quill.core.media.plugin_host.params import ParameterEditorModel, ParameterInfo  # noqa: E402
from quill.core.media.plugin_host.router import PluginRoute  # noqa: E402

X64 = bytearray(256)
X64[:2] = b"MZ"
X64[60:64] = (128).to_bytes(4, "little")
X64[128:132] = b"PE\0\0"
X64[132:134] = (0x8664).to_bytes(2, "little")


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any):  # type: ignore[no-untyped-def]
    from quill.apps.player import QuillMediaPlayerFrame

    frame = QuillMediaPlayerFrame()
    said: list[str] = []
    frame._announce = said.append  # type: ignore[method-assign]
    frame.said = said  # type: ignore[attr-defined]
    try:
        yield frame
    finally:
        from quill.apps.player_close import stop_player_clocks

        stop_player_clocks(frame)
        frame.frame.Destroy()


def _install_fake_plugin(name: str) -> Path:
    bundle = plugin_root() / f"{name}.vst3"
    inner = bundle / "Contents" / "x86_64-win"
    inner.mkdir(parents=True, exist_ok=True)
    (inner / f"{name}.vst3").write_bytes(bytes(X64))
    return bundle


def _plugin_rows(player: Any) -> list[str]:
    bar = player.frame.GetMenuBar()
    sound = bar.GetMenu(bar.FindMenu("Sound"))
    for item in sound.GetMenuItems():
        if item.GetSubMenu() is not None and "Plu" in item.GetItemLabelText():
            return [row.GetItemLabel() for row in item.GetSubMenu().GetMenuItems()]
    return []


def test_the_plugin_rows_show_their_keys_and_start_off(player: Any) -> None:
    assert _plugin_rows(player) == [
        "Use &Plugins\tCtrl+Alt+Shift+U",
        "Plugin &Chain...\tCtrl+Alt+G",
        "&Get Plugins...\tCtrl+Alt+Shift+G",
    ]
    assert not player._plugin_settings().enabled
    assert not player._plugin_toggle_item.IsChecked()
    assert not isinstance(player._player._engine, PluginRoute)  # Player exactly as before


def test_plugins_stay_off_where_they_cannot_run(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(player, "_safe_mode", True)
    player._on_toggle_plugins()
    assert player.said[-1] == "Plugins are off in Safe Mode."
    assert not player._plugin_settings().enabled


def test_turning_plugins_on_asks_first_and_no_keeps_them_off(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("quill.apps.player_plugins.plugins_available", lambda: "")
    monkeypatch.setattr(player, "_plugins_refusal", lambda: "")
    asked: list[str] = []

    def answer(dialog: Any, title: str) -> int:
        asked.append(title)
        return wx.ID_NO

    monkeypatch.setattr(player, "_show_modal_dialog", answer)
    player._on_toggle_plugins()
    assert asked == ["Use Plugins"]
    assert not player._plugin_settings().enabled and not player._plugin_settings().consented


def test_yes_turns_them_on_and_remembers_the_answer(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("quill.apps.player_plugins.plugins_available", lambda: "")
    monkeypatch.setattr(player, "_plugins_refusal", lambda: "")
    monkeypatch.setattr(player, "_show_modal_dialog", lambda *_a: wx.ID_YES)
    player._on_toggle_plugins()
    settings = player._plugin_settings()
    assert settings.enabled and settings.consented
    assert player.said[-1] == "Plugins on. The chain is empty; Plugin Chain adds one."
    assert player._plugin_toggle_item.IsChecked()
    player._on_toggle_plugins()
    assert player.said[-1] == "Plugins off." and not player._plugin_settings().enabled


def test_the_chain_adds_moves_bypasses_and_removes(player: Any) -> None:
    a, b = _install_fake_plugin("Alpha"), _install_fake_plugin("Bravo")
    assert [p.stem for p in player.installed_plugins()] == ["Alpha", "Bravo"]
    player.add_to_chain(a)
    player.add_to_chain(b)
    assert player.plugin_chain_rows() == ["Alpha", "Bravo"]
    settings = player._plugin_settings()
    assert len(settings.trusted) == 2  # the hash of what the listener chose
    assert player.move_in_chain(1, -1) == 0
    assert player.plugin_chain_rows() == ["Bravo", "Alpha"]
    assert player.move_in_chain(0, -1) == 0  # already at the top
    assert player.toggle_bypass(1) is True
    assert player.plugin_chain_rows() == ["Bravo", "Alpha, bypassed"]
    player.remove_from_chain(0)
    assert player.plugin_chain_rows() == ["Alpha, bypassed"]


def test_editing_a_plugin_needs_plugins_on(player: Any) -> None:
    player.add_to_chain(_install_fake_plugin("Alpha"))
    player.edit_plugin(0)
    assert "Turn plugins on" in player.said[-1]


def test_the_chain_window_lists_the_chain(player: Any) -> None:
    from quill.ui.media.plugin_chain_dialog import PluginChainDialog

    player.add_to_chain(_install_fake_plugin("Alpha"))
    dialog = PluginChainDialog(player.frame, player)
    try:
        assert dialog._list.GetStrings() == ["Alpha"]
        assert not dialog._use.GetValue()
        dialog._bypass()
        assert dialog._list.GetStrings() == ["Alpha, bypassed"]
        assert player.said[-1] == "Alpha bypassed."
        dialog._remove()
        assert player.said[-1] == "Alpha bypassed."  # the list says it is empty
        # The list stays enabled -- it is where focus goes -- and says what to do.
        assert dialog._list.IsEnabled()
        assert dialog._list.GetStrings() == [
            "No plugins yet: Get Plugins finds some, and Add puts one here."
        ]
    finally:
        dialog.Destroy()


def _enabled(controls: Any) -> dict[str, bool]:
    return {
        "remove": controls._remove_button.IsEnabled(),
        "bypass": controls._bypass_button.IsEnabled(),
        "settings": controls._edit_button.IsEnabled(),
        "up": controls._up_button.IsEnabled(),
        "down": controls._down_button.IsEnabled(),
    }


def _pick(controls: Any, index: int) -> None:
    """Choose a row as the arrow keys do: the selection, then its event."""
    controls.list.SetSelection(index)
    event = wx.CommandEvent(wx.wxEVT_LISTBOX, controls.list.GetId())
    event.SetInt(index)
    event.SetEventObject(controls.list)
    controls.list.ProcessWindowEvent(event)


def test_the_chain_buttons_dim_when_there_is_nothing_to_act_on(player: Any) -> None:
    from quill.ui.media.plugin_chain_dialog import PluginChainDialog

    dialog = PluginChainDialog(player.frame, player)
    try:
        controls = dialog.controls
        # Opened empty: nothing to remove, bypass, open or move.
        assert not any(_enabled(controls).values())
        player.add_to_chain(_install_fake_plugin("Alpha"))
        controls.refresh(0)
        # One plugin: it can be removed, bypassed and opened, but not moved.
        assert _enabled(controls) == {
            "remove": True,
            "bypass": True,
            "settings": True,
            "up": False,
            "down": False,
        }
        player.add_to_chain(_install_fake_plugin("Bravo"))
        player.add_to_chain(_install_fake_plugin("Charlie"))
        controls.refresh(0)
        assert (_enabled(controls)["up"], _enabled(controls)["down"]) == (False, True)
        _pick(controls, 1)  # every selection change updates them
        assert (_enabled(controls)["up"], _enabled(controls)["down"]) == (True, True)
        _pick(controls, 2)
        assert (_enabled(controls)["up"], _enabled(controls)["down"]) == (True, False)
        controls._bypass()
        assert _enabled(controls)["bypass"]  # a bypassed plugin can be put back
        controls._move(-1)  # after a move, from where it landed
        assert controls.list.GetSelection() == 1
        assert (_enabled(controls)["up"], _enabled(controls)["down"]) == (True, True)
        for _ in range(3):
            controls._remove()
        assert not any(_enabled(controls).values())  # after a remove, too
        assert not [s for s in player.said if "unavailable" in s.lower()]  # GATE-13
    finally:
        dialog.Destroy()


def test_focus_goes_to_the_list_when_its_button_dims(player: Any) -> None:
    """Move Up reaching the top dims it; focus must not be left on it (silence)."""
    from quill.ui.media.plugin_chain_dialog import PluginChainDialog

    for name in ("Alpha", "Bravo"):
        player.add_to_chain(_install_fake_plugin(name))
    dialog = PluginChainDialog(player.frame, player)
    dialog.Show()
    try:
        controls = dialog.controls
        _pick(controls, 1)
        up = controls._up_button
        up.SetFocus()
        wx.Yield()
        if wx.Window.FindFocus() is not up:
            pytest.skip("this desktop does not give focus to a window (no interactive session)")
        up.ProcessWindowEvent(wx.CommandEvent(wx.wxEVT_BUTTON, up.GetId()))
        assert player.plugin_chain_rows() == ["Bravo", "Alpha"]
        assert not up.IsEnabled()
        assert wx.Window.FindFocus() is controls.list
        assert controls.list.GetSelection() == 0  # the list reads its new place
        # The same for a selection change while a button that stays enabled has focus:
        down = controls._down_button
        down.SetFocus()
        wx.Yield()
        controls.list.SetSelection(1)
        controls.update_buttons()
        assert not down.IsEnabled()
        assert wx.Window.FindFocus() is controls.list
    finally:
        dialog.Destroy()


def test_the_plugins_page_dims_the_same_buttons(player: Any) -> None:
    player.add_to_chain(_install_fake_plugin("Alpha"))
    page, _keep = _plugins_page(player)
    try:
        controls = page.plugin_controls
        assert _enabled(controls) == {
            "remove": True,
            "bypass": True,
            "settings": True,
            "up": False,
            "down": False,
        }
        controls._remove()
        assert not any(_enabled(controls).values())
    finally:
        page.Destroy()


def test_install_from_the_directory_says_the_outcome(
    player: Any, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.core.media.plugin_host import directory as module

    entry = module.load_bundled_directory().get("dragonfly-reverb")
    assert entry is not None
    room = _install_fake_plugin("DragonflyRoomReverb")
    monkeypatch.setattr(module, "install_entry", lambda _entry, _root: [room])
    monkeypatch.setattr(player, "_run_plugin_work", lambda work: work())
    wx_call_after()
    arrived: list[list[Path]] = []
    player.install_from_directory(entry, arrived.append)
    assert player.said[-2:] == [
        "Downloading Dragonfly Reverb...",
        "Dragonfly Reverb installed: 1 plugin.",
    ]
    assert arrived == [[room]]


def test_the_directory_window_says_what_each_plugin_does(player: Any) -> None:
    from quill.core.media.plugin_host.directory import load_bundled_directory
    from quill.ui.media.plugin_directory_dialog import PluginDirectoryDialog, download_question

    directory = load_bundled_directory()
    dialog = PluginDirectoryDialog(player.frame, player, directory)
    try:
        rows = dialog._list.GetStrings()
        assert rows[0].startswith("Airwindows Consolidated: One plugin holding")
        tdr = [e.id for e in directory.entries].index("tdr-nova")
        dialog._list.SetSelection(tdr)
        dialog._show_details()
        assert not dialog._install.IsEnabled()  # its licence does not let QUILL pass it on
        assert "Add a Plugin I Downloaded" in dialog._details.GetValue()
        dragonfly = [e.id for e in directory.entries].index("dragonfly-reverb")
        dialog._list.SetSelection(dragonfly)
        dialog._show_details()
        assert dialog._install.IsEnabled()
        assert dialog._page.IsEnabled()
    finally:
        dialog.Destroy()
    entry = directory.get("dragonfly-reverb")
    assert entry is not None
    question = download_question(entry)
    assert "from github.com" in question and "21 MB" in question
    assert (
        "This plugin is native code from Michael Willis; it runs with your permissions." in question
    )


def test_after_a_download_the_question_belongs_to_get_plugins_and_yes_is_kept(
    player: Any, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    """Jeff, 2026-12-24: after Download and Install, "Add ... to the plugin chain?"
    left focus somewhere odd and nothing was kept. The question was owned by the
    disabled main window behind the open Get Plugins window."""
    from quill.apps import player_plugins
    from quill.core.media.plugin_host import directory as module
    from quill.core.media.plugin_host.library import load_settings, settings_path
    from quill.ui import modal_stack
    from quill.ui.media.plugin_directory_dialog import PluginDirectoryDialog

    directory = module.load_bundled_directory()
    entry = directory.get("dragonfly-reverb")
    assert entry is not None
    index = [e.id for e in directory.entries].index("dragonfly-reverb")
    names = [Path(b).name for b in entry.direct.bundles]  # type: ignore[union-attr]

    def fake_install(_entry: Any, root: Path) -> list[Path]:
        return [_install_fake_plugin(Path(name).stem) for name in names]

    monkeypatch.setattr(module, "install_entry", fake_install)
    monkeypatch.setattr(player, "_run_plugin_work", lambda work: work())
    monkeypatch.setattr(player_plugins, "plugins_available", lambda: "")
    monkeypatch.setattr(player, "_plugins_refusal", lambda: "")
    asked: list[tuple[str, Any]] = []
    real_message_dialog = wx.MessageDialog

    class Recorded(real_message_dialog):  # type: ignore[misc, valid-type]
        """wxMSW's message box has no wx parent to read back, so keep the one given."""

        def __init__(self, parent: Any, *args: Any, **kwargs: Any) -> None:
            super().__init__(parent, *args, **kwargs)
            self.given_parent = parent

    monkeypatch.setattr(wx, "MessageDialog", Recorded)

    def answer(dialog: Any, title: str) -> int:
        asked.append((title, getattr(dialog, "given_parent", None)))
        return wx.ID_YES

    monkeypatch.setattr(player, "_show_modal_dialog", answer)
    wx_call_after()
    dialog = PluginDirectoryDialog(player.frame, player, directory)
    dialog.Show()  # it is in front while its questions are asked
    stack = modal_stack.stack_of(player)
    stack.push(dialog)  # as _show_modal_dialog does while Get Plugins is open
    try:
        dialog._list.SetSelection(index)
        dialog._show_details()
        assert dialog._install.IsEnabled()
        dialog._download()
        titles = [title for title, _parent in asked]
        assert titles[:3] == ["Download and Install", "Add to Plugin Chain", "Use Plugins"]
        # Every question belonged to the window in front, not the main window.
        assert all(parent is dialog for _title, parent in asked), asked
        saved = load_settings()
        assert settings_path().is_file()
        assert [slot.name for slot in saved.chain] == [Path(n).stem for n in names]
        assert saved.consented and saved.enabled
        # The row and Details say it is installed, and there is nothing left to download.
        row = dialog._list.GetString(index)
        assert row.endswith("Installed.") and "download and install" not in row
        assert dialog._details.GetValue().startswith("Installed in Player's plugin folder.")
        assert not dialog._install.IsEnabled()
        assert dialog._list.GetSelection() == index  # back on the same row
        assert wx.Window.FindFocus() in (dialog._list, None)  # None: no desktop session
    finally:
        stack.pop(dialog)
        dialog.Destroy()


def test_a_plugin_question_belongs_to_the_window_in_front(player: Any) -> None:
    from quill.ui import modal_stack

    assert player._plugin_dialog_parent() is player.frame
    front = wx.Dialog(player.frame, title="Get Plugins")
    stack = modal_stack.stack_of(player)
    stack.push(front)
    try:
        front.Show()
        assert player._plugin_dialog_parent() is front
        other = object()
        assert player._plugin_dialog_parent(other) is other  # a caller's own wins
    finally:
        stack.pop(front)
        front.Destroy()


class FakeSource:
    def __init__(self) -> None:
        self.rows = {
            "gain": ParameterInfo(
                "gain", "Gain & Drive", 0.5, "-6.0", label="dB", minimum=-24, maximum=12
            ),
            "on": ParameterInfo("on", "Active", 1.0, "On", steps=2),
            "shape": ParameterInfo(
                "shape", "Shape", 0.0, "Bell", steps=3, choices=("Bell", "Low S", "High S")
            ),
            "junk": ParameterInfo("junk", "P001", 0.0, "0"),
        }
        self.sets: list[tuple[str, float]] = []

    def describe(self) -> list[ParameterInfo]:
        return list(self.rows.values())

    def set_normalized(self, key: str, value: float) -> ParameterInfo:
        from dataclasses import replace

        self.sets.append((key, value))
        self.rows[key] = replace(self.rows[key], normalized=value, text=f"{value:.2f}")
        return self.rows[key]


def test_the_settings_window_is_built_from_the_plugins_own_words(wx_session_app: Any) -> None:
    from quill.ui.media.plugin_params_dialog import PluginParamsDialog

    source = FakeSource()
    model = ParameterEditorModel("Nova", source)
    said: list[str] = []
    dialog = PluginParamsDialog(
        None, model, source, announce=said.append, show_modal=lambda *_a: wx.ID_CANCEL
    )
    try:
        kinds = [type(c).__name__ for c in dialog._controls]
        assert kinds == ["Slider", "CheckBox", "Choice"]  # P001 is hidden
        slider, box, choice = dialog._controls
        # Generated controls carry no access key: a plugin's "&" is literal.
        assert box.GetLabel() == "Active"
        labels = [w.GetLabel() for w in dialog._panel.GetChildren() if isinstance(w, wx.StaticText)]
        assert "Gain && Drive:" in labels
        # The slider's spoken value is the plugin's own text, with its unit.
        assert slider.GetAccessible().GetValue(0)[1] == "-6.0 dB"
        assert slider.GetHelpText() == "Gain & Drive: -24 dB to 12 dB, now -6.0 dB."
        assert choice.GetStrings() == ["Bell", "Low S", "High S"]
        dialog._set("gain", 0.75)
        assert source.sets[-1] == ("gain", 0.75)
        assert said == []  # the reader says a moved value itself (GATE-13)
        dialog._filter.SetValue("shape")
        assert [type(c).__name__ for c in dialog._controls] == ["Choice"]
        dialog._hidden.SetValue(True)
        dialog._on_hidden(_checked(True))
        dialog._filter.SetValue("")
        assert len(dialog._controls) == 4
        model.revert()
        assert source.sets[-1] == ("gain", 0.5)  # Escape puts back what was there
    finally:
        dialog.Destroy()


def _checked(value: bool) -> Any:
    event = wx.CommandEvent(wx.wxEVT_CHECKBOX)
    event.SetInt(1 if value else 0)
    return event


# -- Preferences > Plugins ------------------------------------------------------


def _plugins_page(player: Any) -> tuple[Any, Any]:
    from quill.apps.player_plugins_prefs import build_page

    page = wx.Panel(player.frame)
    sizer = wx.BoxSizer(wx.VERTICAL)
    keep = build_page(player, page, sizer)
    page.SetSizer(sizer)
    return page, keep


def test_preferences_has_a_plugins_page(player: Any) -> None:
    from quill.apps.player_preference_pages import dialog_categories

    names = [page.name for page in dialog_categories(player, [])]
    assert "Plugins" in names


def test_the_plugins_page_shows_the_chain_and_keeps_changes_only_on_ok(player: Any) -> None:
    alpha, bravo = _install_fake_plugin("Alpha"), _install_fake_plugin("Bravo")
    player.add_to_chain(alpha)
    page, keep = _plugins_page(player)
    try:
        controls = page.plugin_controls
        assert controls.list.GetStrings() == ["Alpha"]
        assert controls._where.GetValue() == "Plugins are off."
        staged = page.plugin_staged
        staged.add_to_chain(bravo)
        staged.toggle_bypass(0)
        controls.refresh(1)
        assert controls.list.GetStrings() == ["Alpha, bypassed", "Bravo"]
        # Cancel: nothing was kept.
        assert player.plugin_chain_rows() == ["Alpha"]
    finally:
        page.Destroy()
    page, keep = _plugins_page(player)
    try:
        page.plugin_staged.remove_from_chain(0)
        keep()  # OK
        assert player.plugin_chain_rows() == []
    finally:
        page.Destroy()


def test_settings_on_the_plugins_page_opens_the_plugins_editor(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    player.add_to_chain(_install_fake_plugin("Alpha"))
    opened: list[int] = []
    monkeypatch.setattr(player, "edit_plugin", opened.append)
    page, _keep = _plugins_page(player)
    try:
        page.plugin_controls._edit()
        assert opened == [0]
        page.plugin_staged.add_to_chain(_install_fake_plugin("Bravo"))
        page.plugin_controls.refresh(0)
        page.plugin_controls._edit()
        assert opened == [0]  # the chain differs from the playing one: OK first
        assert "Press OK" in player.said[-1]
    finally:
        page.Destroy()


def test_the_where_line_names_the_card(player: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    from dataclasses import replace

    player._save_plugin_settings(replace(player._plugin_settings(), enabled=True))
    assert player.plugin_device_words() == (
        "Plugins are on; they start with the next thing you play."
    )

    class Route:
        helper = object()
        device_name = "Headphones (USB)"

    monkeypatch.setattr(player, "_plugin_route", Route())
    assert player.plugin_device_words() == "Plugins are playing on Headphones (USB)."


def test_a_copy_without_plugin_support_says_so(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.media.plugin_host import support

    monkeypatch.setattr(support, "missing", lambda *_a, **_k: ["pedalboard", "av"])
    monkeypatch.setattr(support, "support_for_this_python", lambda: None)
    player._on_toggle_plugins()
    assert player.said[-1] == (
        "Plugins need the plugin support download, which is not available for this "
        "copy of QUILL Player yet."
    )
    assert not player._plugin_settings().enabled


def test_a_copy_without_plugin_support_offers_the_published_download(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    from quill.core.media.plugin_host import support

    package = support.SupportPackage(
        "3.14", "win_amd64", "1", "https://github.com/a/b.zip", "0" * 64, 1, ("pedalboard", "av")
    )
    asked: list[str] = []
    installed: list[Any] = []
    monkeypatch.setattr(support, "missing", lambda *_a, **_k: ["pedalboard", "av"])
    monkeypatch.setattr(support, "support_for_this_python", lambda: package)
    monkeypatch.setattr(support, "install_support", installed.append)
    monkeypatch.setattr(
        player, "_show_modal_dialog", lambda _d, title: asked.append(title) or wx.ID_NO
    )
    player._on_toggle_plugins()
    assert asked == ["Plugin Support"] and not installed
    assert not player._plugin_settings().enabled

    monkeypatch.setattr(player, "_show_modal_dialog", lambda _d, _title: wx.ID_YES)
    monkeypatch.setattr(player, "_run_plugin_work", lambda work: work())
    # Arriving turns plugins on, which asks again while missing() is patched.
    monkeypatch.setattr(player, "_support_arrived", lambda: None)
    player._on_toggle_plugins()
    assert installed == [package]
