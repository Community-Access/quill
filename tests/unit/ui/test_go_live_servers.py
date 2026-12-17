"""The Go Live window's other servers, saved-copy options and titles (2026-12-10).

Shared by QUILL Studio and QUILL Capture. Each extra server is added and edited
in its own window, keeps its own password by Credential Manager name, can be
turned off without being forgotten, and reaches the settings the show starts
with; so do the saved copy's format and parts, the title list and the
now-playing file.
"""

from __future__ import annotations

import pytest
import wx

from quill.core.streaming import StreamDestination, StreamSettings, credential_name
from quill.core.streaming_targets import target_for
from quill.ui import stream_server_dialog
from quill.ui.studio_go_live import GoLiveDialog


@pytest.fixture
def parent(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


def _key(server: StreamDestination) -> str:
    return credential_name(target_for(StreamSettings(), server))


def _dialog(parent, settings=None, *, answers=None, extra=None):
    """A Go Live window whose sub-windows answer from *answers* (OK by default)."""
    answers = list(answers or [])
    opened: list[str] = []

    def show_modal(dialog, title):
        opened.append(title)
        fill = answers.pop(0) if answers else None
        if callable(fill):
            fill(dialog)
            return wx.ID_OK
        return fill if fill is not None else wx.ID_OK

    dialog = GoLiveDialog(
        parent,
        settings or StreamSettings(host="radio.example.org", port=8443, secure=True),
        "main-pw",
        check=lambda s, p, done: None,
        test=lambda s, p: None,
        confirm=lambda text, title: True,
        extra_passwords=extra,
        show_modal=show_modal,
    )
    return dialog, opened


def test_adding_a_server_starts_from_the_main_one_and_keeps_its_own_password(parent):
    def fill(server_dialog):
        server_dialog.label.SetValue("Phone stream")
        server_dialog.password_field.SetValue("phone-pw")
        server_dialog.quality.SetSelection(1)  # Speech

    dialog, opened = _dialog(parent, answers=[fill])
    try:
        assert dialog.add_server()
        assert opened == ["Add a server"]
        (server,) = dialog.build().destinations
        assert (server.host, server.port, server.secure) == ("radio.example.org", 8443, True)
        assert server.mount == "/live2" and server.label == "Phone stream"
        assert (server.quality, server.format, server.bitrate, server.channels) == (
            "speech",
            "mp3",
            64,
            1,
        )
        assert dialog.extra_passwords == {_key(server): "phone-pw"}
        assert dialog.servers.GetItemText(0, 0) == "Phone stream"
        assert dialog.servers.GetItemText(0, 2) == "On"
    finally:
        dialog.Destroy()


def test_cancel_adds_nothing(parent):
    dialog, _ = _dialog(parent, answers=[wx.ID_CANCEL])
    try:
        assert not dialog.add_server()
        assert dialog.build().destinations == () and dialog.extra_passwords == {}
    finally:
        dialog.Destroy()


def test_editing_a_server_moves_its_password_to_the_new_address(parent):
    old = StreamDestination(label="Backup", host="old.example", mount="/b")
    settings = StreamSettings(host="radio.example.org", destinations=(old,))

    def fill(server_dialog):
        assert server_dialog.password == "old-pw"  # the stored one is shown
        server_dialog.host.SetValue("new.example")

    dialog, _ = _dialog(parent, settings, answers=[fill], extra={_key(old): "old-pw"})
    try:
        dialog.servers.Select(0)
        assert dialog.edit_server()
        (server,) = dialog.build().destinations
        assert server.host == "new.example"
        assert dialog.extra_passwords == {_key(server): "old-pw"}
    finally:
        dialog.Destroy()


def test_space_turns_a_server_off_and_delete_removes_it_with_its_password(parent):
    first = StreamDestination(label="One", host="a.example", mount="/1")
    second = StreamDestination(label="Two", host="b.example", mount="/2")
    settings = StreamSettings(host="radio.example.org", destinations=(first, second))
    dialog, _ = _dialog(parent, settings, extra={_key(first): "1", _key(second): "2"})
    try:
        dialog.servers.Select(0)
        dialog.toggle_server()
        assert dialog.servers.GetItemText(0, 2) == "Off"
        assert dialog.build().destinations[0].on is False
        dialog.servers.Select(1)
        dialog.remove_server()
        assert [d.label for d in dialog.build().destinations] == ["One"]
        assert dialog.extra_passwords == {_key(first): "1"}
    finally:
        dialog.Destroy()


def test_any_server_change_asks_for_a_new_check(parent):
    dialog, _ = _dialog(parent)
    try:
        dialog.checked = (dialog.build(), "main-pw")
        dialog.go.Enable(True)
        dialog.add_server()
        assert dialog.checked is None and not dialog.go.IsEnabled()
    finally:
        dialog.Destroy()


def test_saved_copy_options_and_titles_reach_the_settings(parent, tmp_path):
    settings = StreamSettings(
        host="radio.example.org",
        archive=True,
        archive_format="mp3",
        archive_split_minutes=30,
        title_file=str(tmp_path / "now.txt"),
        title_log=False,
    )
    dialog, _ = _dialog(parent, settings)
    try:
        built = dialog.build()
        assert (built.archive_format, built.archive_split_minutes) == ("mp3", 30)
        assert built.title_file == str(tmp_path / "now.txt") and built.title_log is False
        dialog.archive_format.SetSelection(2)  # WAV
        dialog.split.SetSelection(0)
        dialog.title_log.SetValue(True)
        built = dialog.build()
        assert (built.archive_format, built.archive_split_minutes, built.title_log) == (
            "wav",
            0,
            True,
        )
    finally:
        dialog.Destroy()


def test_the_server_window_uses_the_show_quality_unless_told_otherwise(parent):
    server_dialog = stream_server_dialog.StreamServerDialog(
        parent, StreamDestination(host="x.example"), "", adding=True
    )
    try:
        assert server_dialog.quality.GetStringSelection() == "Same as the show"
        assert not server_dialog.format.IsEnabled()
        server_dialog.quality.SetSelection(stream_server_dialog.QUALITY_KEYS.index("custom"))
        server_dialog._quality_changed()
        assert server_dialog.format.IsEnabled()
        assert server_dialog.build().quality == "custom"
    finally:
        server_dialog.Destroy()
