"""Exercise the shared file prompts with synthetic files and no desktop."""

from __future__ import annotations

import json
import sys
from unittest.mock import MagicMock

from quill.core import paths
from quill.ui import dialog_contract
from quill.ui.setup_transfer_ui import SetupTransferMixin


def test_transfer_commands_confirm_before_restoring(tmp_path, monkeypatch) -> None:
    target = tmp_path / "setup.quillsetup"
    source = tmp_path / "podcasts_library.json"
    source.write_text('{"shows": ["sample"]}', encoding="utf-8")
    wx = MagicMock()
    chooser = wx.FileDialog.return_value.__enter__.return_value
    chooser.ShowModal.return_value = wx.ID_OK
    chooser.GetPath.return_value = str(target)
    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    host = SetupTransferMixin()
    host.frame = object()
    host._setup_transfer_app_name = lambda: "QUILL Cast"
    host._announce = MagicMock()
    host._say_with_left_out = MagicMock()
    host.export_my_setup()
    assert target.is_file()
    source.write_text('{"shows": []}', encoding="utf-8")
    confirm = MagicMock(return_value=wx.NO)
    monkeypatch.setattr(dialog_contract, "show_message_box", confirm)
    host.import_my_setup()
    assert json.loads(source.read_text()) == {"shows": []}
    confirm.return_value = wx.YES
    host.import_my_setup()
    assert json.loads(source.read_text()) == {"shows": ["sample"]}
    assert "1 done" in host._say_with_left_out.call_args.args[0]


def test_import_limits_replacement_to_the_previewed_stores(tmp_path, monkeypatch) -> None:
    import zipfile

    from quill.core import setup_transfer

    target = tmp_path / "setup.quillsetup"
    existing = tmp_path / "radio_favorites.json"
    existing.write_bytes(b'{"favorites":["kept"]}')
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(setup_transfer.MANIFEST_NAME, '{"files":["podcasts_library.json"]}')
        archive.writestr("podcasts_library.json", '{"shows":[]}')
        archive.writestr(existing.name, '{"favorites":[]}')
    wx = MagicMock()
    chooser = wx.FileDialog.return_value.__enter__.return_value
    chooser.ShowModal.return_value = wx.ID_OK
    chooser.GetPath.return_value = str(target)
    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(dialog_contract, "show_message_box", MagicMock(return_value=wx.YES))
    host = SetupTransferMixin()
    host.frame = object()
    host._announce = MagicMock()
    host._say_with_left_out = MagicMock()
    host.import_my_setup()
    assert existing.read_bytes() == b'{"favorites":["kept"]}'
    assert json.loads((tmp_path / "podcasts_library.json").read_text()) == {"shows": []}
