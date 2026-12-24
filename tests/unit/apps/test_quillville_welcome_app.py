"""The welcome (qv.md 1a) and the rest of one app's commands (qv.md 2), in the real window.

The world, the harness and the frame builder are the ones
``test_quillville_app.py`` uses: a fake computer and network, the task manager
run inline, every modal recorded, and what would be spoken recorded.
"""

# The fixtures are imported by name, so each test argument "redefines" one.
# ruff: noqa: F811

from __future__ import annotations

from typing import Any

import pytest

from tests.unit.apps.test_quillville_app import (  # noqa: F401 - the fixtures, by name
    Harness,
    World,
    _select,
    harness,
    make_frame,
    world,
)

wx = pytest.importorskip("wx")

from quill.apps.quillville_welcome import WelcomeDialog  # noqa: E402
from quill.core.quillville.settings import load_settings  # noqa: E402
from quill.core.quillville.welcome import PAGE_TITLES, Suggestion, WelcomeChoices  # noqa: E402


def _answer_with(monkeypatch: pytest.MonkeyPatch, harness: Harness, choose: Any) -> None:
    """The welcome answers through *choose(dialog)*; other modals still cancel."""
    from quill.apps import quillville as quillville_app

    def modal(_self: Any, dialog: Any, label: str, **_k: Any) -> int:
        harness.modals.append(label)
        if isinstance(dialog, WelcomeDialog):
            choose(dialog)
            dialog.choices = dialog.read_choices()
            return wx.ID_OK
        return wx.ID_CANCEL

    monkeypatch.setattr(quillville_app.QuillVilleFrame, "_show_modal_dialog", modal)


def _labels(menu: Any) -> dict[str, tuple[str, bool]]:
    return {
        item.GetItemLabel().split("\t")[0].replace("&", ""): (
            item.GetItemLabel().partition("\t")[2],
            item.IsEnabled(),
        )
        for item in menu.GetMenuItems()
        if not item.IsSeparator()
    }


# -- shown once ----------------------------------------------------------------------- #


def test_the_welcome_is_shown_once_and_skip_counts_as_seen(
    make_frame, world, harness, quill_data_dir
) -> None:
    frame = make_frame(world)
    assert frame.maybe_show_welcome() is True
    assert harness.modals == [PAGE_TITLES[0]]
    assert load_settings(quill_data_dir).welcome_shown is True
    # Skipped: nothing else was changed.
    assert load_settings(quill_data_dir).default_edition == ""
    assert frame.maybe_show_welcome() is False
    assert harness.modals == [PAGE_TITLES[0]]


def test_welcome_again_shows_it_whatever_was_answered(make_frame, world, harness) -> None:
    frame = make_frame(world)
    frame._settings.welcome_shown = True
    frame.cmd_welcome_again()
    assert harness.modals == [PAGE_TITLES[0]]


# -- the pages --------------------------------------------------------------------------- #


def _dialog(frame: Any, **choices: Any) -> WelcomeDialog:
    return WelcomeDialog(
        frame.frame,
        choices=WelcomeChoices(portable_folder="C:\\QUILL Apps", **choices),
        suggestions=[
            Suggestion("Listen to the &radio", "radio", "Quill Radio"),
            Suggestion("Record or edit a&udio", "studio", "QUILL Studio"),
        ],
        show_modal=lambda _d, _l: wx.ID_CANCEL,
    )


def test_next_and_back_move_the_title_and_the_buttons(make_frame, world) -> None:
    frame = make_frame(world)
    dialog = _dialog(frame)
    try:
        assert dialog.GetTitle() == PAGE_TITLES[0]
        assert not dialog.back.IsEnabled()
        assert dialog.next.IsShown() and not dialog.finish.IsShown()
        for index in range(1, 4):
            dialog.go(1)
            assert dialog.GetTitle() == PAGE_TITLES[index]
            assert dialog.book.GetSelection() == index
            assert dialog.back.IsEnabled()
        assert dialog.finish.IsShown() and not dialog.next.IsShown()
        dialog.go(1)  # past the end stays on the last page
        assert dialog.index == 3
        dialog.go(-1)
        assert dialog.GetTitle() == PAGE_TITLES[2]
        assert dialog.next.IsShown() and not dialog.finish.IsShown()
    finally:
        dialog.Destroy()


def test_each_page_starts_on_its_first_control_and_back_comes_before_next(
    make_frame, world
) -> None:
    frame = make_frame(world)
    dialog = _dialog(frame)
    try:
        assert dialog._first == [dialog.about, dialog.edition, dialog.updates, dialog.boxes[0]]
        buttons = [
            child
            for child in dialog.GetChildren()
            if child in (dialog.back, dialog.next, dialog.finish, dialog.skip)
        ]
        # Creation order is Tab order.
        assert buttons == [dialog.back, dialog.next, dialog.finish, dialog.skip]
        # Skip is the window's Cancel, so Escape closes it; it carries no access key.
        assert dialog.skip.GetId() == wx.ID_CANCEL
        assert "&" not in dialog.skip.GetLabel()
        assert dialog.GetEscapeId() in (wx.ID_ANY, wx.ID_CANCEL)
    finally:
        dialog.Destroy()


def test_once_on_screen_the_first_page_focuses_its_read_only_box(
    make_frame, world, monkeypatch
) -> None:
    from tests.wx_session import patch_call_after

    frame = make_frame(world)
    dialog = _dialog(frame)
    try:
        landed: list[str] = []
        monkeypatch.setattr(dialog.about, "SetFocus", lambda: landed.append("about"))
        queued = patch_call_after(monkeypatch, lambda *_a, **_k: None)
        event = wx.ShowEvent(dialog.GetId(), True)
        dialog.ProcessEvent(event)
        # Deferred until the window is on screen: on wxMSW a focus set while it
        # is still being built is lost when Windows activates it.
        assert landed == []
        assert [call[0] for call in queued.calls] == [dialog.focus_page]
        queued.calls[0][0]()
        assert landed == ["about"]
        assert dialog.about.IsEditable() is False  # the read-only box
    finally:
        dialog.Destroy()


def test_closing_the_welcome_puts_focus_on_the_app_list(
    make_frame, world, harness, monkeypatch
) -> None:
    frame = make_frame(world)
    landed: list[str] = []
    monkeypatch.setattr(frame._list, "SetFocus", lambda: landed.append("list"))
    frame._settings.welcome_shown = False
    harness.said.clear()
    assert frame.maybe_show_welcome() is True  # Skip (the harness cancels)
    assert landed == ["list"]
    assert harness.said == []  # GATE-13: the reader says where focus went


def test_the_portable_folder_is_only_offered_for_portable(make_frame, world) -> None:
    frame = make_frame(world)
    dialog = _dialog(frame)
    try:
        assert not dialog.folder.IsEnabled()
        dialog.edition.SetSelection(1)
        dialog._sync_folder()
        assert dialog.folder.IsEnabled() and dialog.browse.IsEnabled()
    finally:
        dialog.Destroy()
    preselected = _dialog(frame, portable=True)
    try:
        assert preselected.edition.GetSelection() == 1
        assert preselected.folder.IsEnabled()
    finally:
        preselected.Destroy()


def test_the_answers_are_read_as_left(make_frame, world) -> None:
    frame = make_frame(world)
    dialog = _dialog(frame)
    try:
        dialog.edition.SetSelection(1)
        dialog.folder.SetValue("  ")  # emptied: the folder QuillVille suggested
        dialog.updates.SetSelection(0)
        dialog.channel.SetSelection(1)
        dialog.boxes[1].SetValue(True)
        choices = dialog.read_choices()
    finally:
        dialog.Destroy()
    assert choices == WelcomeChoices(
        portable=True,
        portable_folder="C:\\QUILL Apps",
        install_automatically=True,
        beta=True,
        first_apps=["studio"],
    )


# -- Finish ----------------------------------------------------------------------------- #


def test_finish_saves_the_answers_and_installs_the_checked_apps(
    make_frame, world, harness, monkeypatch, quill_data_dir
) -> None:
    frame = make_frame(world)

    def choose(dialog: WelcomeDialog) -> None:
        dialog.updates.SetSelection(0)
        for suggestion, box in zip(dialog.suggestions, dialog.boxes, strict=True):
            box.SetValue(suggestion.app_key == "studio")

    _answer_with(monkeypatch, harness, choose)
    assert any(s.app_key == "studio" for s in _suggestions(frame))
    frame.cmd_welcome_again()
    saved = load_settings(quill_data_dir)
    assert saved.welcome_shown and saved.default_edition == "installed"
    assert saved.install_automatically is True
    assert world.downloads == ["QUILL-Studio-Setup-Shared-2.0.0.exe"]
    assert harness.said[-1] == "QUILL Studio 2.0.0 is installed."
    # The Options menu follows what the welcome changed.
    bar = frame.frame.GetMenuBar()
    assert bar.IsChecked(int(frame._option_item_ids["quillville.install_automatically"]))
    assert not bar.IsChecked(int(frame._option_item_ids["quillville.default_portable"]))


def _suggestions(frame: Any) -> list[Suggestion]:
    from quill.core.quillville.welcome import suggest_first_apps

    return suggest_first_apps(
        [row.app for row in frame._rows], [row.key for row in frame._rows if row.local.installed]
    )


def test_finish_with_nothing_checked_installs_nothing(
    make_frame, world, harness, monkeypatch
) -> None:
    frame = make_frame(world)
    _answer_with(monkeypatch, harness, lambda _dialog: None)
    frame.cmd_welcome_again()
    assert world.downloads == []
    assert frame._settings.welcome_shown


def test_checked_apps_wait_for_the_releases(make_frame, world, harness) -> None:
    frame = make_frame(world)
    frame._releases_checked = False
    started: list[bool] = []
    frame._start_refresh = lambda *, quiet: started.append(quiet) or True
    frame.finish_welcome(WelcomeChoices(first_apps=["studio"]))
    assert started == [True] and world.downloads == []
    assert frame._pending_installs == ["studio"]
    frame._releases_checked = True
    frame.run_pending_installs()
    assert world.downloads == ["QUILL-Studio-Setup-Shared-2.0.0.exe"]
    assert frame._pending_installs == []


# -- the Options menu's two defaults -------------------------------------------------------- #


def test_the_welcomes_defaults_are_on_the_options_menu(
    make_frame, world, harness, quill_data_dir
) -> None:
    frame = make_frame(world)
    bar = frame.frame.GetMenuBar()
    options = _labels(bar.GetMenu(bar.FindMenu("Options")))
    assert options["Install New Apps as Portable"][0] == "Ctrl+Shift+K"
    assert options["Put New Apps on Beta"][0] == "Ctrl+Shift+Y"
    help_rows = _labels(bar.GetMenu(bar.FindMenu("Help")))
    assert help_rows["Welcome Again..."][0] == "Ctrl+Shift+F3"
    frame.set_new_apps_beta(True)
    assert load_settings(quill_data_dir).default_channel == "beta"
    assert harness.said[-1] == "Each app QuillVille installs from now on starts on Beta."
    frame.set_new_apps_portable(True)
    assert load_settings(quill_data_dir).default_edition == "portable"
    assert harness.said[-1].startswith("New apps will be installed as portable copies, in ")
    assert frame.new_apps_portable() is True
    frame.set_new_apps_portable(False)
    assert harness.said[-1] == "New apps will be installed in Program Files."


def test_the_welcomes_beta_puts_a_new_install_on_beta(
    make_frame, world, harness, monkeypatch
) -> None:
    from quill.core.updater import channels

    written: list[dict[str, Any]] = []
    monkeypatch.setattr(channels, "load_channels", lambda *_a, **_k: channels.ChannelsFile())
    monkeypatch.setattr(channels, "update_states", lambda changes, *_a: written.append(changes))
    frame = make_frame(world)
    frame._settings.default_channel = "beta"
    _select(frame, "studio")
    frame.cmd_install_app()
    assert [list(change) for change in written] == [["studio"]]
    assert written[0]["studio"].channel == "beta"
    assert world.downloads == ["QUILL-Studio-Setup-Shared-2.0.0.exe"]


# -- the context menu's new rows ------------------------------------------------------------- #


def test_the_context_menu_has_every_command_with_its_key(make_frame, world) -> None:
    from quill.apps.quillville_menus import build_context_menu

    frame = make_frame(world)
    menu = build_context_menu(frame, _select(frame, "studio"))
    try:
        rows = _labels(menu)
    finally:
        menu.Destroy()
    for label, key, enabled in (
        ("Install with Installer", "Ctrl+Shift+E", True),
        ("Install as Portable", "Ctrl+Shift+T", True),
        ("Release Channel for This App...", "Ctrl+Shift+C", True),
        ("Open Its Folder", "Ctrl+Shift+F", False),  # not installed: no folder
        ("Copy Its Download Link", "Ctrl+Shift+L", True),
        ("Uninstall...", "Ctrl+Shift+Delete", False),
    ):
        assert rows[label] == (key, enabled), label
    installed = build_context_menu(frame, _select(frame, "radio"))
    try:
        rows = _labels(installed)
    finally:
        installed.Destroy()
    assert rows["Open Its Folder"][1] and not rows["Install as Portable"][1]


def test_install_as_portable_with_no_portable_download_changes_nothing(
    make_frame, world, harness
) -> None:
    frame = make_frame(world)
    _select(frame, "studio")
    frame.cmd_install_as_portable()
    assert harness.said[-1] == "QUILL Studio has no portable download yet. Nothing was changed."
    assert frame._settings.app_editions == {}
    assert world.downloads == []


def test_install_as_installed_remembers_the_apps_own_edition(
    make_frame, world, harness, quill_data_dir
) -> None:
    frame = make_frame(world)
    frame._settings.default_edition = "portable"
    _select(frame, "studio")
    frame.cmd_install_as_installed()
    assert load_settings(quill_data_dir).app_editions == {"studio": "installed"}
    assert world.downloads == ["QUILL-Studio-Setup-Shared-2.0.0.exe"]


def test_install_as_on_an_installed_app_says_how_to_change_it(make_frame, world, harness) -> None:
    frame = make_frame(world)
    _select(frame, "radio")
    frame.cmd_install_as_portable()
    assert harness.said[-1] == (
        "Quill Radio is already installed. Uninstall it first to install it the other way."
    )


def test_copy_its_download_link(make_frame, world, harness, monkeypatch) -> None:
    frame = make_frame(world)
    copied: list[str] = []
    monkeypatch.setattr(frame, "_copy_to_clipboard", lambda text: copied.append(text) or True)
    _select(frame, "studio")
    frame.cmd_copy_download_link()
    assert copied == [
        "https://github.com/Community-Access/quill/releases/download/x/"
        "QUILL-Studio-Setup-Shared-2.0.0.exe"
    ]
    assert harness.said[-1] == "Copied the download link for QUILL Studio."
    _select(frame, "lantern")  # nothing published
    frame.cmd_copy_download_link()
    assert copied[1:] == []
    assert harness.said[-1] == "No download of Quill Lantern is published for this edition yet."


def test_open_its_folder(make_frame, world, harness, monkeypatch) -> None:
    import os

    opened: list[str] = []
    monkeypatch.setattr(os, "startfile", opened.append, raising=False)
    frame = make_frame(world)
    _select(frame, "radio")
    frame.cmd_open_app_folder()
    assert opened == [str(world.root / "Programs" / "Quill Radio")]
    _select(frame, "studio")
    frame.cmd_open_app_folder()
    assert harness.said[-1] == "QUILL Studio is not installed."


def test_release_channel_for_this_app(make_frame, world, harness, monkeypatch) -> None:
    from quill.ui.updates import flow

    shown: list[str] = []
    monkeypatch.setattr(
        flow, "open_release_channel", lambda _parent, *, app_key, **_k: shown.append(app_key)
    )
    frame = make_frame(world)
    _select(frame, "radio")
    frame.cmd_app_release_channel()
    assert shown == ["radio"]
    _select(frame, "lantern")
    frame.cmd_app_release_channel()
    assert shown == ["radio"]
    assert harness.said[-1] == "Quill Lantern has no release channels yet."
