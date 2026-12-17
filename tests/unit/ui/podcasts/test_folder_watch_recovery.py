"""Use the scan and save commands with queued workers and a real local library."""

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.podcasts import local_import
from quill.core.podcasts import watched_folders as wf
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library
from quill.ui import main_frame_podcast_save as save_ui
from quill.ui.podcasts.folder_watch import FolderWatchMixin


class Host(FolderWatchMixin, save_ui.PodcastLibrarySaveMixin):
    def __init__(self, folder):
        self._podcast_library = PodcastLibrary()
        self._podcast_library.watched_folders.append(folder)
        self._podcast_download_queue = SimpleNamespace(set_reconnect_settings=lambda **kw: None)
        self.calls = []
        self.said = []
        self._task_manager = self

    def submit(self, name, work, *, on_success, on_failure):
        self.calls.append((name, work, on_success, on_failure))
        return object()

    def complete(self):
        name, work, success, failure = self.calls.pop(0)
        try:
            value = work()
        except OSError as exc:
            failure(name, exc)
        else:
            success(name, value)

    def _announce(self, text):
        self.said.append(text)

    def _folder_problem(self, folder, text):
        self.said.append(text)


def audio(path, data=b"recording"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    os.utime(path, (1234567800, 1234567800))
    return path


@pytest.fixture
def inbox(tmp_path, monkeypatch):
    monkeypatch.setattr(save_ui, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(local_import, "local_podcasts_root", lambda: tmp_path / "managed")
    folder = wf.WatchedFolder(path=str(tmp_path / "inbox"), original="move", min_seconds=0)
    return Host(folder), folder


def test_partial_move_is_saved_before_removing_the_source(inbox, tmp_path):
    host, folder = inbox
    folder.subfolder_groups = True
    first = audio(Path(folder.path) / "a" / "one.mp3")
    second = audio(Path(folder.path) / "b" / "two.mp3", b"different")
    # The second destination cannot be created as a directory.
    audio(tmp_path / "managed" / local_import._slug(folder.display_name()) / "b")
    host.scan_watched_folder_now(folder.id)
    host.complete()
    assert len(host._podcast_library.shows) == 1
    assert any("could not make room" in text for text in host.said)
    assert first.exists() and second.exists()
    host.complete()
    assert first.exists()
    host.complete()
    assert not first.exists() and second.exists()
    episode = load_library(tmp_path, strict=True).shows[0].episodes[0]
    assert Path(episode.downloaded_path).read_bytes() == b"recording"


@pytest.mark.parametrize(
    "problem",
    ["failed-save", "replaced-source", "removed-folder", "damaged-copy", "cancelled-move"],
)
def test_move_never_removes_an_unconfirmed_original(inbox, monkeypatch, problem):
    host, folder = inbox
    original = audio(Path(folder.path) / "one.mp3")
    host.scan_watched_folder_now(folder.id)
    if problem == "removed-folder":
        host._podcast_library.watched_folders.clear()
    if problem == "cancelled-move":
        folder.original = "keep"
    if problem == "failed-save":

        def fail(*args):
            raise OSError("simulated full disk")

        monkeypatch.setattr(save_ui, "save_library", fail)
    host.complete()
    assert original.exists()
    if problem == "replaced-source":
        audio(original, b"replacement")
    if problem == "damaged-copy":
        Path(host._podcast_library.shows[0].episodes[0].downloaded_path).write_bytes(b"bad")
    while host.calls:
        host.complete()
    assert original.exists()


@pytest.mark.parametrize("outcome", ["success", "failure", "paused"])
def test_busy_folder_combines_more_requests_into_one_followup(inbox, outcome):
    host, folder = inbox
    Path(folder.path).mkdir()
    for _ in range(4):
        host.scan_watched_folder_now(folder.id, quiet_when_nothing=True)
    assert len(host.calls) == 1
    folder.paused = outcome == "paused"
    if outcome == "failure":
        name, _, _, failure = host.calls.pop()
        failure(name, OSError("offline"))
    else:
        host.complete()
    assert len(host.calls) == int(not folder.paused)
    if host.calls:
        host.complete()
    assert host.calls == []
