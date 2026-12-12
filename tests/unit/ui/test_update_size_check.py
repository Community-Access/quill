"""Check stale asset sizes through the shared background update command, offline."""

import hashlib
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.updater import download
from quill.core.updater.background import Conditions
from quill.core.updater.channels import ChannelState
from quill.ui.updates import background


@pytest.mark.parametrize("app", ["radio", "cast"])
@pytest.mark.parametrize("resume", [False, True])
def test_stale_size_stops_the_download_without_offering_a_partial_update(
    tmp_path, monkeypatch, app, resume
):
    folder = tmp_path / "updates"
    folder.mkdir()
    part = folder / "copy.zip.partial"
    if resume:
        part.write_bytes(b"ab")
    release = SimpleNamespace(
        version="3.0.5",
        download_url="https://example.invalid/releases/download/test/copy.zip",
        download_digest=hashlib.sha256(b"abcd").hexdigest(),
        size=4,
    )
    response = Mock(status=206 if resume else 200)
    response.read.side_effect = [b"cd" if resume else b"abcd", b"e", b""]
    opener = Mock(return_value=response)
    monkeypatch.setattr(download, "_default_opener", opener)
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(background, "read_conditions", Conditions)
    record = Mock()
    monkeypatch.setattr(background.history, "record", record)
    shell = Mock()
    assert background.shell_found(shell, app, release, ChannelState(channel="beta"), "3.0.4")
    submission = shell._task_manager.submit.call_args
    with pytest.raises(download.DownloadVerifyError) as failure:
        submission.args[1]()
    submission.kwargs["on_failure"]("download", failure.value)
    opener.assert_called_once_with(release.download_url, 2 if resume else 0)
    assert response.read.call_count == 2
    response.close.assert_called_once()
    assert list(folder.iterdir()) == []
    assert record.call_args.args == (app, "failed")
    shell._set_status.assert_not_called()


def test_mismatched_chunk_is_not_written_or_reported_as_progress(tmp_path):
    response = Mock(status=200)
    response.read.side_effect = [b"abc", b"de", b""]
    amounts = []
    with pytest.raises(download.DownloadVerifyError):
        download.download_verified(
            "fixture",
            tmp_path / "copy.zip",
            size=4,
            sha256=hashlib.sha256(b"abcde").hexdigest(),
            open_range=lambda *args: response,
            progress=lambda done, size: amounts.append(done),
        )
    assert amounts == [0, 3]
    assert not list(tmp_path.iterdir())
