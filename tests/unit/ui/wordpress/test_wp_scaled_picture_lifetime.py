"""Scale on This Computer hands a picture across asynchronous Replace steps."""

from __future__ import annotations

import io
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PIL import Image

from quill.core.wordpress import media_tools
from quill.ui import wordpress_dialogs, wordpress_workbench_dialogs
from quill.ui.wordpress_workbench_media_replace import WorkbenchMediaReplace
from tests.unit.ui.wordpress.test_wp_workbench_media_replace import ROUTE, MediaApi, _media


@pytest.mark.parametrize("outcome", ["ok", "cancel", "failed", "repoint", "cancel-plan", "lookup"])
def test_scale_preserves_user_files_and_defers_upload_without_disk_copy(
    tmp_path, monkeypatch, outcome
):
    original = tmp_path / "mic.jpg"
    Image.new("RGB", (400, 300), (40, 60, 80)).save(original)
    original_data = original.read_bytes()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(wordpress_dialogs, "ask_text", lambda *_a, **_k: "200 wide")
    monkeypatch.setattr(
        media_tools,
        "download_file",
        lambda *_a, **_k: media_tools.Downloaded(
            original.name, original_data, "image/jpeg", "example.test"
        ),
    )
    monkeypatch.setattr(
        wordpress_workbench_dialogs,
        "ask_preview",
        lambda *_a, **k: k["title"] == "Change Picture" or outcome != "cancel",
    )
    answers = iter([0, None if outcome == "cancel-plan" else 0])
    monkeypatch.setattr(wordpress_dialogs, "ask_choice", lambda *_a, **_k: next(answers))
    api = MediaApi()
    api._opener, api.timeout = None, 30.0
    if outcome not in ("repoint", "cancel-plan"):
        api.routes[ROUTE] = {"methods": ["POST"]}
    if outcome == "lookup":
        api.get = Mock(side_effect=RuntimeError("Offline"))
    uploads = []
    send = api.upload

    def upload(route, name, data, kind):
        with Image.open(io.BytesIO(data)) as img:
            uploads.append(img.size)
        if outcome == "failed":
            raise RuntimeError("Refused")
        return send(route, name, data, kind)

    api.upload = upload
    provider = WorkbenchMediaReplace()
    provider.parent = provider.show_modal = None
    provider.ctx = lambda _site: SimpleNamespace(api=api)
    provider.say = Mock()
    provider.history = Mock()
    provider.refresh = Mock()
    provider._remake_sizes = Mock()
    pending = []
    provider.background = lambda label, run, done: pending.append((run, done))
    provider.scale_on_this_computer(_media())
    while pending:
        run, done = pending.pop(0)
        try:
            result = run()
        except RuntimeError as exc:
            provider.say(str(exc))
        else:
            done(result)
    assert uploads == ([(200, 150)] if outcome in ("ok", "failed", "repoint") else [])
    if outcome in ("failed", "lookup"):
        provider.say.assert_called_once_with("Refused" if outcome == "failed" else "Offline")
    assert original.read_bytes() == original_data
    assert list(tmp_path.iterdir()) == [original]


def test_normal_replace_never_removes_the_selected_file(tmp_path, monkeypatch):
    path = tmp_path / "selected.png"
    Image.new("RGB", (9, 6)).save(path)
    before = path.read_bytes()
    api = MediaApi()
    api.routes[ROUTE] = {"methods": ["POST"]}
    provider = WorkbenchMediaReplace()
    provider.parent = provider.show_modal = None
    provider.ctx = lambda _site: SimpleNamespace(api=api)
    provider.say = provider.history = provider.refresh = Mock()
    provider._file = Mock(return_value=path)
    provider.background = lambda _label, run, done: done(run())
    monkeypatch.setattr(wordpress_workbench_dialogs, "ask_preview", lambda *_a, **_k: True)
    provider.do_replace_file(None, _media())
    assert api.uploads == [("emr/v1/media/300/replace", "selected.png")]
    assert path.read_bytes() == before
