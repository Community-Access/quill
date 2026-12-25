"""#4706 row 10: Open from Remote and Save to Remote transfer on a worker.

The download and the upload ran in the menu handler, so a slow or dead server
froze the window in silence. Mocked transports only: nothing here opens a
socket, and the task manager runs nothing until the test says so.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.document import Document
from quill.ui.main_frame_remote_files import RemoteFilesMixin

ID_OK = 5100
ID_CANCEL = 5101
SITE = SimpleNamespace(id="site-1", name="Mock Host", protocol="sftp")


class _Tasks:
    """A task manager that runs nothing until the test says so."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, func: Any, *, on_success=None, on_failure=None, **_kw: Any):
        self.jobs.append((name, func, on_success, on_failure))

    def finish(self) -> None:
        name, func, on_success, on_failure = self.jobs.pop(0)
        try:
            result = func(cancellation_token=None, operation_id=name, progress_callback=None)
        except Exception as error:  # noqa: BLE001 - delivered as the manager does
            on_failure(name, error)
            return
        on_success(name, result)


class _Transport:
    """A mocked transport: records what it was asked, moves no bytes off the machine."""

    log: list[tuple[str, str, str]] = []
    remote_text = "remote line one\nremote line two\n"
    error: Exception | None = None
    uploaded: dict[str, bytes] = {}
    closed = 0

    def __init__(self, site: Any, *, password: str = "") -> None:
        self.site = site
        self.password = password

    def download(self, remote_path: str, local_path: str) -> None:
        _Transport.log.append(("download", remote_path, local_path))
        if _Transport.error is not None:
            raise _Transport.error
        Path(local_path).write_text(_Transport.remote_text, encoding="utf-8")

    def upload(self, local_path: str, remote_path: str) -> None:
        _Transport.log.append(("upload", local_path, remote_path))
        if _Transport.error is not None:
            raise _Transport.error
        _Transport.uploaded[remote_path] = Path(local_path).read_bytes()

    def close(self) -> None:
        _Transport.closed += 1


class _Editor:
    def __init__(self, text: str = "") -> None:
        self.text = text
        self.focused = 0

    def GetValue(self) -> str:
        return self.text

    def ChangeValue(self, text: str) -> None:
        self.text = text

    def SetFocus(self) -> None:
        self.focused += 1


class _SitesDialog:
    answer = ID_OK
    result: Any = None

    def __init__(self, _parent: Any, **_kw: Any) -> None:
        self.result = _SitesDialog.result

    def __enter__(self) -> _SitesDialog:
        return self

    def __exit__(self, *_a: Any) -> None:
        return None


class _Host(RemoteFilesMixin):
    def __init__(self) -> None:
        self.later: list[Any] = []
        self._wx = SimpleNamespace(
            ID_OK=ID_OK,
            ICON_ERROR=0x200,
            ICON_INFORMATION=0x800,
            OK=4,
            CallAfter=lambda fn, *a: self.later.append(fn),
        )
        self.frame = object()
        self._task_manager = _Tasks()
        self.statuses: list[str] = []
        self.boxes: list[tuple[str, str]] = []
        self.document = Document(text="typed line\n", path=None, modified=True)
        self.editor = _Editor("typed line\nsecond\n")
        self._document_tabs: list[Any] = []
        self.selected: list[int] = []
        self.titles = 0

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _show_message_box(self, message: str, caption: str, _style: int) -> int:
        self.boxes.append((caption, message))
        return 0

    def _show_modal_dialog(self, dialog: Any, _title: str) -> int:
        return type(dialog).answer

    def _active_tab(self) -> Any:
        return SimpleNamespace(read_only_remote=False)

    def _create_document_tab(self, document: Document, *, select: bool) -> None:
        self._document_tabs.append(
            SimpleNamespace(
                document=document,
                editor=_Editor(document.text),
                source_label="",
                read_only_remote=True,
            )
        )
        if select:
            self.selected.append(len(self._document_tabs) - 1)

    def _select_tab(self, index: int) -> None:
        self.selected.append(index)

    def _refresh_title(self) -> None:
        self.titles += 1

    def _docx_read_engine(self) -> str:
        return "builtin"


@pytest.fixture
def host(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> _Host:
    _Transport.log = []
    _Transport.error = None
    _Transport.uploaded = {}
    _Transport.closed = 0
    _SitesDialog.answer = ID_OK
    _SitesDialog.result = SimpleNamespace(site=SITE, path="/notes/todo.txt")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr("quill.io.sftp_transport.SftpTransport", _Transport)
    monkeypatch.setattr("quill.core.remote_sites.load_password", lambda _site_id: "secret")
    monkeypatch.setattr("quill.ui.remote_sites_dialog.RemoteSitesDialog", _SitesDialog)
    return _Host()


def _temp_files(tmp_path: Path) -> list[Path]:
    return sorted(tmp_path.glob("quill-remote-*"))


# -- Open from Remote ---------------------------------------------------------


def test_open_returns_before_the_transport_has_moved_a_byte(host: _Host) -> None:
    host.open_from_remote()

    assert _Transport.log == []  # nothing transferred in the handler
    assert host._document_tabs == []
    assert host.statuses == ["Downloading /notes/todo.txt from Mock Host..."]
    assert [job[0] for job in host._task_manager.jobs] == ["remote-download"]


def test_open_finished_shows_the_file_in_a_new_tab_and_says_so(host: _Host) -> None:
    host.open_from_remote()
    host._task_manager.finish()

    assert [entry[:2] for entry in _Transport.log] == [("download", "/notes/todo.txt")]
    assert _Transport.closed == 1
    assert len(host._document_tabs) == 1
    tab = host._document_tabs[0]
    assert tab.editor.text.splitlines() == ["remote line one", "remote line two"]
    assert tab.source_label == "from Mock Host:/notes/todo.txt"
    assert tab.read_only_remote is False
    assert host.selected == [0]
    assert host.statuses[-1] == "Downloaded /notes/todo.txt from Mock Host"
    assert host.boxes == []
    assert host.later == [host.editor.SetFocus]


def test_open_failure_says_why_and_opens_nothing(host: _Host, tmp_path: Path) -> None:
    _Transport.error = ConnectionError("simulated: connection refused")

    host.open_from_remote()
    host._task_manager.finish()

    assert len(host.boxes) == 1
    caption, message = host.boxes[0]
    assert caption == "Open from Remote"
    assert message.startswith("Could not download from Mock Host: ")
    assert "connection refused" in message
    assert host._document_tabs == []
    assert host.statuses[-1] == "Could not download from Mock Host"
    assert _Transport.closed == 1
    assert _temp_files(tmp_path) == []  # no half-file left behind


def test_open_of_an_unreadable_download_is_reported_not_raised(
    host: _Host, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def broken(*_a: Any, **_k: Any) -> Any:
        raise ValueError("simulated: not a document")

    monkeypatch.setattr("quill.ui.main_frame_remote_files.read_open_document", broken)

    host.open_from_remote()
    host._task_manager.finish()

    assert host._document_tabs == []
    assert host.boxes[0][0] == "Open from Remote"
    assert "could not read it as a document" in host.boxes[0][1]
    assert host.statuses[-1] == "Could not open /notes/todo.txt from Mock Host"
    assert _temp_files(tmp_path) == []


def test_open_cancelled_says_so_and_transfers_nothing(host: _Host) -> None:
    _SitesDialog.answer = ID_CANCEL

    host.open_from_remote()

    assert host.statuses == ["Open from Remote cancelled"]
    assert host._task_manager.jobs == []
    assert _Transport.log == []


# -- Save to Remote -----------------------------------------------------------


def test_save_returns_before_the_upload_and_names_it_in_the_close_prompt(host: _Host) -> None:
    host.save_to_remote()

    assert _Transport.log == []
    assert host.statuses == ["Saving /notes/todo.txt to Mock Host..."]
    assert [job[0] for job in host._task_manager.jobs] == ["remote-upload"]
    assert list(host._protected_background_jobs.values()) == ["Saving /notes/todo.txt to Mock Host"]


def test_save_uploads_the_text_as_it_stood_when_save_was_pressed(
    host: _Host, tmp_path: Path
) -> None:
    host.document.line_ending = "\n"
    host.save_to_remote()
    host.editor.text = "typed after pressing save\n"  # the user keeps writing
    host._task_manager.finish()

    assert _Transport.uploaded == {"/notes/todo.txt": b"typed line\nsecond\n"}
    assert _Transport.closed == 1
    assert host.statuses[-1] == "Saved /notes/todo.txt to Mock Host"
    assert host.boxes == []
    assert host._protected_background_jobs == {}
    assert _temp_files(tmp_path) == []


def test_save_failure_says_why_and_never_claims_success(host: _Host, tmp_path: Path) -> None:
    _Transport.error = TimeoutError("simulated: timed out")

    host.save_to_remote()
    host._task_manager.finish()

    assert len(host.boxes) == 1
    caption, message = host.boxes[0]
    assert caption == "Save to Remote"
    assert message.startswith("Could not save to Mock Host: ")
    assert "Saved /notes/todo.txt to Mock Host" not in host.statuses
    assert host.statuses[-1] == "Could not save /notes/todo.txt to Mock Host"
    assert host._protected_background_jobs == {}
    assert _temp_files(tmp_path) == []


def test_save_cancelled_says_so_and_uploads_nothing(host: _Host) -> None:
    _SitesDialog.answer = ID_CANCEL

    host.save_to_remote()

    assert host.statuses == ["Save to Remote cancelled"]
    assert host._task_manager.jobs == []
    assert _Transport.log == []


def test_save_copy_to_remote_takes_the_same_route(host: _Host) -> None:
    host.save_copy_to_remote()
    assert _Transport.log == []
    host._task_manager.finish()
    assert host.statuses[-1] == "Saved /notes/todo.txt to Mock Host"
