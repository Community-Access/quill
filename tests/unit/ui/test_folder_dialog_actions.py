"""Folder picker entry points with fake transports and controlled worker delivery."""

import sys
import threading
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, Mock

import pytest

from quill.ui import remote_sites_dialog as sites
from quill.ui import simple_open_dialog as local
from quill.ui import ssh_dialogs as ssh
from quill.ui.folder_request import request_folder
from tests.wx_session import patch_call_after


def workers(monkeypatch):
    jobs = []
    monkeypatch.setattr(
        threading, "Thread", lambda target, **kw: NS(start=lambda: jobs.append(target))
    )
    patch_call_after(monkeypatch, lambda fn, *args: fn(*args))
    return jobs


def test_ssh_open_button_navigates_down_up_and_accepts_only_file(monkeypatch):
    jobs = workers(monkeypatch)
    wx = MagicMock()
    wx.GetApp.return_value = None
    wx.CallAfter.side_effect = lambda fn, *args: fn(*args)
    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(ssh, "dip_size", Mock())
    monkeypatch.setattr(ssh, "apply_listbox_activation", Mock())
    listing = Mock(return_value=[NS(name="folder", is_dir=True), NS(name="note", is_dir=False)])
    browser = ssh.RemoteBrowserDialog(None, list_dir=listing)
    browser.dialog.IsBeingDeleted.return_value = False
    listing.assert_not_called()
    jobs.pop()()
    action = browser.dialog.Bind.call_args.args[1]
    browser.listbox.GetSelection.return_value = 0
    action(None)
    assert browser._cwd == "/folder"
    listing.assert_called_once_with("/")
    jobs.pop()()
    listing.assert_called_with("/folder")
    action(None)
    jobs.pop()()
    assert browser._cwd == "/"
    browser.dialog.EndModal.assert_not_called()
    browser.listbox.GetSelection.return_value = 1
    action(None)
    assert browser.selected_path == "/note"
    browser.dialog.EndModal.assert_called_once_with(wx.ID_OK)


@pytest.mark.parametrize("fails", [True, False])
def test_browse_site_only_on_activation_and_close_transport(monkeypatch, fails):
    jobs = workers(monkeypatch)
    site = NS(protocol="sftp", root_dir="/notes", id="fixture")
    host = Mock()
    host.IsBeingDeleted.return_value = False
    host._site_list.selected_site.return_value = site
    for method in ("_on_site_selected", "_browse", "_on_site_activated"):
        setattr(host, method, getattr(sites.RemoteSitesDialog, method).__get__(host))
    host._request = None
    host._announce = Mock()
    entry = NS(name="note", is_dir=False)
    transport = Mock()
    if fails:
        transport.list_dir.side_effect = OSError("private detail")
    else:
        transport.list_dir.return_value = [entry]
    monkeypatch.setattr("quill.io.sftp_transport.SftpTransport", Mock(return_value=transport))
    monkeypatch.setattr(sites, "load_password", lambda key: "")
    host._on_site_selected(None)
    assert not jobs
    host._on_site_activated(None)
    transport.list_dir.assert_not_called()
    jobs.pop()()
    transport.list_dir.assert_called_once_with("/notes")
    transport.close.assert_called_once()
    if fails:
        assert "try again" in host._announce.call_args.args[0].lower()
        assert "private detail" not in str(host._announce.call_args)
    else:
        host._dir_list.populate.assert_called_with([entry], "/notes")


def test_simple_open_button_browses_and_parent_stays_modal(monkeypatch, tmp_path):
    jobs = workers(monkeypatch)
    child = tmp_path / "directory"
    child.mkdir()
    (tmp_path / "abc.txt").write_text("ok")
    wx = MagicMock()
    wx.ID_OK = 1
    wx.Button.side_effect = lambda *a, **kw: MagicMock()
    wx.NOT_FOUND = -1
    wx.ListBox.return_value.GetSelection.return_value = 0
    monkeypatch.setattr(local, "wx", wx)
    for name in ("dip_size", "apply_modal_ids", "set_accessible_name"):
        monkeypatch.setattr(local, name, Mock(), raising=False)
    view = local.SimpleOpenDialog(None, initial_dir=tmp_path)
    view.dialog.IsBeingDeleted.return_value = False
    jobs.pop()()
    action = view._btn_ok.Bind.call_args.args[1]
    for index, target in [(1, child), (0, tmp_path)]:
        view._list.GetSelection.return_value = index
        action(None)
        jobs.pop()()
        assert view._cwd == target
        view.dialog.EndModal.assert_not_called()
    view._list.GetSelection.return_value = 2
    action(None)
    assert view._result.path == tmp_path / "abc.txt"
    view.dialog.EndModal.assert_called_once_with(wx.ID_OK)


def test_folder_listing_reads_metadata_once_and_rejects_stale_work(monkeypatch, tmp_path):
    jobs = workers(monkeypatch)
    view = local.SimpleOpenDialog.__new__(local.SimpleOpenDialog)
    view._list = Mock()
    view._status = Mock()
    view._set_status = Mock()
    view._cwd = tmp_path
    view._filter_index = 0
    view._show_hidden = False
    view.dialog = NS(IsBeingDeleted=lambda: False)
    view._request = None
    (tmp_path / "abc.txt").write_text("fixture")
    original = type(tmp_path).stat
    calls = []

    def stat(path, *args, **kwargs):
        if path.name == "abc.txt":
            calls.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(type(tmp_path), "stat", stat)
    view._populate()
    assert not calls
    jobs.pop()()
    assert len(calls) == 1
    assert (tmp_path / "abc.txt", False) in view._rows
    view._populate()
    view._cwd = tmp_path / "unavailable"
    view._populate()
    jobs.pop()()
    jobs.pop()()
    assert (tmp_path / "abc.txt", False) not in view._rows
    assert view._set_status.call_args.kwargs["error"]


def test_out_of_order_and_destroyed_picker_callbacks(monkeypatch):

    jobs = workers(monkeypatch)
    posted = []
    patch_call_after(monkeypatch, lambda fn, *args: posted.append((fn, args)))
    owner = NS(IsBeingDeleted=lambda: False)
    deliver = Mock()
    failed = Mock()
    for label in ("first", "next"):
        request_folder(owner, owner, lambda label=label: label, deliver, failed)
        jobs.pop()()
    for fn, args in reversed(posted):
        fn(*args)
    deliver.assert_called_once_with("next")
    request_folder(owner, owner, lambda: "late", deliver, failed)
    jobs.pop()()
    owner.IsBeingDeleted = lambda: True
    fn, args = posted.pop()
    fn(*args)
    deliver.assert_called_once_with("next")
    failed.assert_not_called()
