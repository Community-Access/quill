"""Manual sync with inert reporting and deterministic worker delivery."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

from quill.core.sync import places_config as pc
from quill.core.sync import places_interchange
from quill.ui import sync_places_command as command
from quill.ui import sync_places_dialog as ui


def test_sync_changes_device_state_without_saving_form(monkeypatch, tmp_path):
    monkeypatch.setattr(command, "app_data_dir", lambda: tmp_path)
    saved = pc.PlacesConfig(
        device="Original", remote_dir="original", device_id="old", local_only=["sub:kept"]
    )
    pc.save(tmp_path, saved)
    draft = pc.PlacesConfig(
        device="Draft",
        remote_dir="draft",
        device_id="old",
        encrypted=False,
        interchange=True,
        local_only=["sub:kept"],
    )
    report = NS(
        new_device_id="fresh", newly_local=["sub:added"], problems=[], summary=lambda: "Updated"
    )
    monkeypatch.setattr(places_interchange, "sync_interchange", lambda **kw: report)
    assert command.sync_once(draft, "") == "Updated"
    actual = pc.load(tmp_path)
    assert (actual.device, actual.remote_dir) == ("Original", "original")
    assert actual.device_id == draft.device_id == "fresh"
    assert actual.local_only == draft.local_only == ["sub:added", "sub:kept"]


def window():
    d = object.__new__(ui.SyncPlacesDialog)
    d._config = pc.PlacesConfig(device_id="old")
    d._dialog = d._sync_btn = d._heading = d._make_btn = Mock()
    d._folder = Mock()
    d._folder.GetValue.return_value = "folder"
    d._phrase = Mock()
    d._phrase.GetValue.return_value = ""
    d._set_status = Mock()
    d._on_save = Mock()
    d._closed = d._syncing = False
    d._probe = None
    d._wx = Mock()
    d._wx.CallAfter = lambda f, *args: f(*args)
    d.config = lambda: pc.PlacesConfig(
        enabled=True,
        remote_dir="folder",
        encrypted=False,
        interchange=True,
        device_id=d._config.device_id,
        local_only=list(d._config.local_only),
    )
    return d


def test_sync_returns_before_io_and_save_keeps_report(monkeypatch):
    d = window()
    work = []
    monkeypatch.setattr(ui, "_start_io", work.append, raising=False)
    check = Mock(return_value=True)
    monkeypatch.setattr(ui.Path, "is_dir", check)

    def run(config, phrase):
        config.device_id = "changed"
        config.local_only = ["local"]
        return "Done"

    d._sync_now = Mock(side_effect=run)
    monkeypatch.setattr(command, "sync_once", d._sync_now)
    d._prepare_sync = lambda cfg, phrase: command._prepare_manual(NS(), cfg, phrase)
    assert d.sync()
    d._sync_now.assert_not_called()
    check.assert_not_called()
    d._on_save_clicked(Mock())
    d._on_save.assert_not_called()
    work.pop()()
    d._on_save_clicked(Mock())
    saved = d._on_save.call_args.args[0]
    assert (saved.device_id, saved.local_only) == ("changed", ["local"])


def test_typing_defers_probe_and_stale_result_is_ignored(monkeypatch):
    d = window()
    jobs = []
    monkeypatch.setattr(ui, "_start_io", jobs.append, raising=False)
    exists = Mock(return_value=True)
    monkeypatch.setattr(ui.vault_file, "exists", exists)
    d._sync_heading()
    timer = d._wx.CallLater.return_value
    d._sync_heading()
    exists.assert_not_called()
    timer.Stop.assert_called_once()
    d._wx.CallLater.call_args.args[1]()
    d._folder.GetValue.return_value = "different"
    jobs.pop()()
    assert all(c.args[0] != ui.JOIN_VAULT_HEADING for c in d._heading.SetLabel.call_args_list)


def test_closed_dialog_does_not_touch_widgets_on_completion(monkeypatch):
    d = window()
    work = []
    monkeypatch.setattr(ui, "_start_io", work.append)
    monkeypatch.setattr(ui.Path, "is_dir", lambda _: True)
    d._prepare_sync = lambda *_: lambda: lambda: "Synced"
    assert d.sync()
    d._closed = True
    d._set_status.reset_mock()
    d._sync_btn.reset_mock()
    work.pop()()
    d._set_status.assert_not_called()
    d._sync_btn.Enable.assert_not_called()


def test_sync_does_not_replace_unreadable_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(command, "app_data_dir", lambda: tmp_path)
    path = pc.config_path(tmp_path)
    path.write_text("incomplete", encoding="utf-8")
    draft = pc.PlacesConfig(remote_dir="draft", device_id="old", encrypted=False, interchange=True)
    report = NS(new_device_id="fresh", newly_local=[], problems=[], summary=lambda: "Updated")
    monkeypatch.setattr(places_interchange, "sync_interchange", lambda **kw: report)
    assert "could not be saved" in command.sync_once(draft, "")
    assert path.read_text(encoding="utf-8") == "incomplete"
