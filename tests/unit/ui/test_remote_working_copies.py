"""Remote working copies: when they go, and what a save of one really means.

#4691 row 12, #4691 row 27 and #4711 B06. A file opened over SSH or from a
remote site is edited as a plain-text copy on this computer. The copy used to
stay for good; a failed read left an empty editable tab bound to it; and Ctrl+S
on it said "Saved" though nothing had gone anywhere. Everything here runs on
fake transports and throwaway folders: no network, no real host.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.document import Document
from quill.ui import main_frame_remote_files, main_frame_ssh
from quill.ui.main_frame_open_sources import OpenSourcesMixin
from quill.ui.main_frame_remote_files import RemoteFilesMixin
from quill.ui.main_frame_ssh import SshEditingMixin
from quill.ui.remote_working_copies import ORPHAN_SAVE, WorkingCopies, copies_of

# ---------------------------------------------------------------- the register


def _copy(folder: Path, name: str = "a.txt", text: str = "remote\n") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def test_a_copy_the_remote_already_has_is_deleted_when_its_tab_closes(tmp_path: Path) -> None:
    copies = WorkingCopies()
    path = _copy(tmp_path / "own")
    copies.register(path, "host:/a.txt", own_folder=True)
    assert copies.release(path) == ""
    assert not path.exists() and not path.parent.exists()
    assert len(copies) == 0


def test_a_copy_holding_an_unsent_save_is_kept_and_named(tmp_path: Path) -> None:
    copies = WorkingCopies()
    path = _copy(tmp_path / "own")
    copies.register(path, "host:/a.txt", own_folder=True)
    path.write_text("my edit\n", encoding="utf-8")  # any save path at all
    said = copies.release(path)
    assert path.read_text(encoding="utf-8") == "my edit\n"
    assert str(path) in said and "not sent to host:/a.txt" in said


def test_a_kept_copy_goes_once_a_late_send_lands(tmp_path: Path) -> None:
    copies = WorkingCopies()
    path = _copy(tmp_path / "own")
    copies.register(path, "host:/a.txt", own_folder=True)
    path.write_text("my edit\n", encoding="utf-8")
    assert copies.release(path)  # kept: the upload is still on its way
    copies.sent(path)
    assert not path.exists()


def test_a_save_made_while_the_send_was_on_its_way_is_still_unsent(tmp_path: Path) -> None:
    from quill.ui.remote_working_copies import file_digest

    copies = WorkingCopies()
    path = _copy(tmp_path / "own")
    copies.register(path, "host:/a.txt")
    path.write_text("first save\n", encoding="utf-8")
    sending = file_digest(path)
    path.write_text("second save\n", encoding="utf-8")
    copies.sent(path, sending)
    assert copies.release(path)  # kept
    assert path.read_text(encoding="utf-8") == "second save\n"


def test_closing_quill_removes_sent_copies_and_keeps_unsent_ones(tmp_path: Path) -> None:
    copies = WorkingCopies()
    sent = _copy(tmp_path, "sent.txt")
    unsent = _copy(tmp_path, "unsent.txt")
    bystander = _copy(tmp_path, "mine.txt", "not a working copy\n")
    copies.register(sent, "site:/sent.txt")
    copies.register(unsent, "site:/unsent.txt")
    unsent.write_text("kept edit\n", encoding="utf-8")
    assert copies.release_all() == [str(unsent)]
    assert not sent.exists() and unsent.exists()
    # A copy in a shared folder never takes the folder, or a neighbour, with it.
    assert bystander.read_text(encoding="utf-8") == "not a working copy\n"


# ------------------------------------------------------------------- one host


class _Tab(SimpleNamespace):
    pass


class _Host(RemoteFilesMixin, SshEditingMixin, OpenSourcesMixin):
    """The frame as these mixins see it: tabs, a status line, message boxes."""

    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self._wx = SimpleNamespace(ICON_ERROR=1, OK=2)
        self._document_tabs: list[_Tab] = []
        self.statuses: list[str] = []
        self.boxes: list[str] = []
        self.spoken: list[str] = []
        self.pending: list[tuple[Any, Any]] = []
        self.active = -1
        self.open_fails = False

    # -- what the frame provides
    @property
    def document(self) -> Document:
        return self._document_tabs[self.active].document

    @property
    def editor(self) -> Any:
        return self._document_tabs[self.active].editor

    def _create_document_tab(self, document: Document, select: bool = True) -> None:
        editor = SimpleNamespace(GetValue=lambda: document.text, SetFocus=lambda: None)
        self._document_tabs.append(
            _Tab(document=document, editor=editor, source_label="", read_only_remote=False)
        )
        self.active = len(self._document_tabs) - 1

    def _find_tab_index(self, path: Path | None) -> int:
        for index, tab in enumerate(self._document_tabs):
            if path is not None and tab.document.path == Path(path):
                return index
        return -1

    def open_file(self, path: Path) -> None:
        if self.open_fails:
            return
        self._create_document_tab(Document(text=path.read_text("utf-8"), path=path))

    def close_tab(self, index: int) -> None:
        self._discard_remote_download(self._document_tabs[index])
        del self._document_tabs[index]
        self.active = len(self._document_tabs) - 1

    def save(self, text: str) -> None:
        """Ctrl+S: the local write, then the hook save_file calls after it."""
        self.document.text = text
        self.document.path.write_text(text, encoding="utf-8")
        self.maybe_upload_remote_on_save()

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    _set_status_quiet = _set_status

    def _announce(self, message: str) -> None:
        self.spoken.append(message)

    def _show_message_box(self, message: str, _title: str, _style: int) -> int:
        self.boxes.append(message)
        return 0

    def _ssh_error(self, message: str) -> None:
        self.boxes.append(message)

    def _refresh_title(self) -> None:
        pass

    def _docx_read_engine(self) -> str:
        return "auto"

    def _run_background_task(self, _label: str, work: Any, done: Any, **_kw: Any) -> None:
        self.pending.append((work, done))

    def drain(self) -> None:
        pending, self.pending = self.pending, []
        for work, done in pending:
            done(work(lambda *_a: None))

    def _alloc_remote_temp_path(self, remote_path: str) -> str:
        path = (
            self.tmp
            / "temp"
            / f"quill-remote-{len(list(self.tmp.rglob('*')))}-{Path(remote_path).name}"
        )
        path.parent.mkdir(exist_ok=True)
        path.touch()
        return str(path)


SITE = SimpleNamespace(id="site-1", name="My Site", protocol="sftp")


def _temp_files(host: _Host) -> list[Path]:
    folder = host.tmp / "temp"
    return sorted(folder.iterdir()) if folder.exists() else []


# ------------------------------------------------- remote sites: failed reads


def test_a_failed_download_leaves_no_tab_and_no_temp_file(tmp_path: Path) -> None:
    host = _Host(tmp_path)

    def refuse(_site: Any, _remote: str, _local: str) -> None:
        raise OSError("connection refused")

    host._run_remote_download = refuse  # type: ignore[method-assign]
    host._download_remote_into_new_tab(SITE, "/notes/a.txt")
    assert host._document_tabs == []
    assert _temp_files(host) == []
    assert host.boxes == ["Could not download from My Site: connection refused"]


def test_a_download_quill_cannot_read_opens_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    host._run_remote_download = lambda _s, _r, local: Path(local).write_bytes(b"\x00junk")  # type: ignore[method-assign]

    def unreadable(*_a: Any, **_kw: Any) -> Any:
        raise ValueError("not a document")

    monkeypatch.setattr(main_frame_remote_files, "read_open_document", unreadable)
    host._download_remote_into_new_tab(SITE, "/notes/a.txt")
    # No bogus empty tab bound to the temp file, and no temp file either.
    assert host._document_tabs == []
    assert _temp_files(host) == []
    assert len(copies_of(host)) == 0
    assert host.boxes == [
        "a.txt was downloaded from My Site, but QUILL could not read it as a "
        "document: not a document. Nothing was opened."
    ]


def test_a_background_read_that_fails_opens_nothing_either(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    host._run_remote_download = lambda _s, _r, local: Path(local).write_bytes(b"PK")  # type: ignore[method-assign]

    def unreadable(*_a: Any, **_kw: Any) -> Any:
        raise ValueError("damaged archive")

    monkeypatch.setattr(main_frame_remote_files, "read_open_document", unreadable)
    host._download_remote_into_new_tab(SITE, "/notes/report.docx")
    assert host._document_tabs == []  # nothing while the read is running
    host.drain()
    assert host._document_tabs == [] and _temp_files(host) == []
    assert "damaged archive" in host.boxes[0]


# --------------------------------------------- remote sites: save and cleanup


def _open_from_site(host: _Host, text: str = "from the site\n") -> Path:
    host._run_remote_download = lambda _s, _r, local: Path(local).write_text(  # type: ignore[method-assign]
        text, encoding="utf-8"
    )
    host._download_remote_into_new_tab(SITE, "/notes/a.txt")
    assert len(host._document_tabs) == 1
    return Path(host.document.path)


def test_ctrl_s_on_a_site_copy_says_it_was_not_sent(tmp_path: Path) -> None:
    host = _Host(tmp_path)
    _open_from_site(host)
    host.save("my edit\n")
    assert host.statuses[-1] == (
        "Saved the working copy on this computer. It has not been sent to "
        "My Site:/notes/a.txt. Use Save to Remote to send it."
    )


def test_closing_an_untouched_site_copy_removes_it(tmp_path: Path) -> None:
    host = _Host(tmp_path)
    copy = _open_from_site(host)
    host.close_tab(0)
    assert not copy.exists()


def test_closing_a_site_copy_with_an_unsent_save_keeps_it_and_says_where(
    tmp_path: Path,
) -> None:
    host = _Host(tmp_path)
    copy = _open_from_site(host)
    host.save("my edit\n")
    host.close_tab(0)
    assert copy.read_text(encoding="utf-8") == "my edit\n"
    assert host.statuses[-1].startswith(f"Kept the working copy {copy}")


def test_save_to_remote_sends_it_so_the_copy_goes_with_its_tab(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    copy = _open_from_site(host)
    host.save("my edit\n")
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr("quill.core.remote_sites.load_password", lambda _id: "")
    host._run_remote_upload = lambda _s, local, remote, _p: sent.append(  # type: ignore[method-assign]
        (Path(local).read_text(encoding="utf-8").replace("\r\n", "\n"), remote)
    )
    host._upload_active_document(SITE, "/notes/a.txt")
    assert sent == [("my edit\n", "/notes/a.txt")]
    assert host.statuses[-1] == "Saved /notes/a.txt to My Site"
    assert _temp_files(host) == [copy]  # the upload's own scratch file is gone
    host.close_tab(0)
    assert _temp_files(host) == []


def test_a_failed_save_to_remote_keeps_the_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    copy = _open_from_site(host)
    host.save("my edit\n")
    monkeypatch.setattr("quill.core.remote_sites.load_password", lambda _id: "")

    def refuse(*_a: Any) -> None:
        raise OSError("disk full on the server")

    host._run_remote_upload = refuse  # type: ignore[method-assign]
    host._upload_active_document(SITE, "/notes/a.txt")
    assert host.boxes == ["Could not save to My Site: disk full on the server"]
    host.close_tab(0)
    assert _temp_files(host) == [copy]
    assert copy.read_text(encoding="utf-8") == "my edit\n"


# ------------------------------------------------------------------------ SSH


class _Service:
    def __init__(self, content: bytes = b"remote\n", fail: str = "") -> None:
        self.content = content
        self.fail = fail
        self.written: list[bytes] = []

    def read_file(self, _path: str) -> bytes:
        return self.content

    def write_file(self, _path: str, data: bytes, *, make_backup: bool) -> str | None:
        if self.fail:
            raise OSError(self.fail)
        self.written.append(data)
        return None


def _open_over_ssh(host: _Host, monkeypatch: pytest.MonkeyPatch, service: _Service) -> Path:
    monkeypatch.setattr(main_frame_ssh, "app_data_dir", lambda: host.tmp)
    connection = SimpleNamespace(service=service, endpoint="u@h:22", close=lambda: None)
    host._ssh_open_remote_file(connection, "/etc/app.conf")
    return Path(host.document.path) if host._document_tabs else Path()


def test_an_ssh_copy_that_uploaded_is_removed_when_its_tab_closes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    service = _Service()
    copy = _open_over_ssh(host, monkeypatch, service)
    host.save("edited\n")
    host.drain()
    assert service.written == [b"edited\n"]
    host.close_tab(0)
    assert not copy.exists() and not copy.parent.exists()
    assert host._ssh_state()[1] == {}


def test_an_ssh_copy_whose_upload_failed_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    copy = _open_over_ssh(host, monkeypatch, _Service(fail="timed out"))
    host.save("edited\n")
    host.drain()
    assert "Saved locally but could not upload" in host.boxes[0]
    host.close_tab(0)
    assert copy.read_text(encoding="utf-8") == "edited\n"
    assert host.statuses[-1].startswith(f"Kept the working copy {copy}")
    host.close_ssh_connections()  # and closing QUILL does not take it either
    assert copy.exists()


def test_an_upload_that_lands_after_the_tab_closed_removes_the_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    copy = _open_over_ssh(host, monkeypatch, _Service())
    host.save("edited\n")
    host.close_tab(0)  # the upload is still queued
    assert copy.exists()
    host.drain()
    assert not copy.exists()


def test_saving_a_kept_ssh_copy_with_no_connection_says_local_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(main_frame_ssh, "app_data_dir", lambda: tmp_path)
    host = _Host(tmp_path)
    kept = _copy(tmp_path / "ssh-temp" / "abc", "app.conf")
    host.open_file(kept)  # reopened in a later session: no connection behind it
    host.save("edited\n")
    assert host.statuses[-1] == ORPHAN_SAVE
    assert host.pending == []


def test_an_ssh_file_that_does_not_open_leaves_no_copy_and_no_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    host.open_fails = True
    _open_over_ssh(host, monkeypatch, _Service())
    assert host._ssh_state()[1] == {}
    assert list((tmp_path / "ssh-temp").rglob("*")) == []
    assert len(copies_of(host)) == 0


def test_an_ordinary_local_save_says_nothing_extra(tmp_path: Path) -> None:
    host = _Host(tmp_path)
    mine = _copy(tmp_path / "docs", "mine.txt")
    host.open_file(mine)
    host.save("edited\n")
    host.close_tab(0)
    assert host.statuses == [] and mine.read_text(encoding="utf-8") == "edited\n"
