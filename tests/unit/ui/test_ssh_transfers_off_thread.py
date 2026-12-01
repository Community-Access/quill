"""#2685: SSH read and write-back run on a worker, not in the save/open handler."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from quill.ui import main_frame_ssh
from quill.ui.main_frame_ssh import SshEditingMixin, _RemoteBinding


class _Service:
    def __init__(self, content: bytes = b"hi\n", fail: str = "") -> None:
        self.content = content
        self.fail = fail
        self.calls: list[str] = []

    def read_file(self, path: str) -> bytes:
        self.calls.append(f"read {path}")
        if self.fail:
            raise OSError(self.fail)
        return self.content

    def write_file(self, path: str, data: bytes, *, make_backup: bool) -> str | None:
        self.calls.append(f"write {path}")
        if self.fail:
            raise OSError(self.fail)
        return "/srv/a.bak" if make_backup else None


class _Host(SshEditingMixin):
    def __init__(self, tmp: Path, service: _Service, text: str = "body\n") -> None:
        self.pending: list[tuple[Any, Any]] = []
        self.statuses: list[str] = []
        self.spoken: list[str] = []
        self.errors: list[str] = []
        self.opened: list[Path] = []
        self.document = SimpleNamespace(path=tmp / "local.txt", text=text)
        self._state: tuple[list, dict] = ([], {})
        self.service = service
        self.connection = SimpleNamespace(service=service, endpoint="u@h:22")

    def _ssh_state(self) -> tuple[list, dict]:
        return self._state

    def _run_background_task(self, label: str, work: Any, on_success: Any, **_kw: Any) -> None:
        self.pending.append((work, on_success))

    def drain(self) -> None:
        pending, self.pending = self.pending, []
        for work, done in pending:
            done(work(lambda *_a: None))

    def _announce(self, message: str) -> None:
        self.spoken.append(message)

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _set_status_quiet(self, message: str) -> None:
        self.statuses.append(message)

    def _ssh_error(self, message: str) -> None:
        self.errors.append(message)

    def open_file(self, path: Path) -> None:
        self.opened.append(path)


def test_open_reads_on_a_worker_then_opens_the_file(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setattr(main_frame_ssh, "app_data_dir", lambda: tmp_path)
    host = _Host(tmp_path, _Service(b"remote text\n"))
    host._ssh_fetch_remote_file(host.connection, "/srv/a.txt")
    assert host.service.calls == [] and host.opened == []  # handler returned first
    assert host.spoken == ["Reading a.txt"]
    host.drain()
    assert host.service.calls == ["read /srv/a.txt"]
    assert len(host.opened) == 1 and host.opened[0].read_text(encoding="utf-8") == "remote text\n"


def test_open_failure_is_reported_not_raised(tmp_path: Path) -> None:
    host = _Host(tmp_path, _Service(fail="link dropped"))
    host._ssh_fetch_remote_file(host.connection, "/srv/a.txt")
    host.drain()
    assert host.errors == ["Could not read /srv/a.txt: link dropped"] and host.opened == []


def _bind(host: _Host) -> None:
    host._state[1][str(host.document.path)] = _RemoteBinding(host.connection, "/srv/a.txt", "\n")


def test_save_uploads_off_thread_and_announces_the_outcome(tmp_path: Path) -> None:
    host = _Host(tmp_path, _Service())
    _bind(host)
    host.maybe_upload_remote_on_save()
    assert host.service.calls == []  # Ctrl+S returned without touching the network
    assert host.spoken == ["Uploading to /srv/a.txt"]
    host.drain()
    assert host.service.calls == ["write /srv/a.txt"]
    assert host.statuses == ["Uploaded to /srv/a.txt (backup a.bak)"]
    assert host.spoken[-1] == "Uploaded to /srv/a.txt (backup a.bak)"


def test_failed_upload_says_so_and_how_to_retry(tmp_path: Path) -> None:
    host = _Host(tmp_path, _Service(fail="timed out"))
    _bind(host)
    host.maybe_upload_remote_on_save()
    host.drain()
    assert host.errors == [
        "Saved locally but could not upload to /srv/a.txt: timed out. "
        "Save again to retry the upload."
    ]
    assert host.statuses == []  # never claims "Uploaded"
