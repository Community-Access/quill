"""Two remote files with one name must not share a local temp copy (#2650)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.ui import main_frame_ssh
from quill.ui.main_frame_ssh import SshEditingMixin, remote_temp_path


class _Service:
    def __init__(self, content: bytes) -> None:
        self._content = content

    def read_file(self, _path: str) -> bytes:
        return self._content


def _host(tmp_path: Path, monkeypatch) -> SimpleNamespace:
    monkeypatch.setattr(main_frame_ssh, "app_data_dir", lambda: tmp_path)
    state: tuple[list, dict] = ([], {})
    return SimpleNamespace(
        _ssh_state=lambda: state,
        open_file=lambda _p: None,
        _set_status_quiet=lambda _m: None,
        _announce=lambda _m: None,
        _ssh_error=lambda m: (_ for _ in ()).throw(AssertionError(m)),
        state=state,
    )


def _open(host, endpoint: str, remote: str, text: bytes) -> None:
    connection = SimpleNamespace(service=_Service(text), endpoint=endpoint)
    SshEditingMixin._ssh_open_remote_file(host, connection, remote)


def test_same_basename_different_remote_gets_different_temp_files(tmp_path, monkeypatch) -> None:
    host = _host(tmp_path, monkeypatch)
    _open(host, "u@h:22", "/srv/a/config.yml", b"alpha\n")
    _open(host, "u@h:22", "/srv/b/config.yml", b"bravo\n")
    bindings = host.state[1]
    by_remote = {b.remote_path: Path(p) for p, b in bindings.items()}
    assert len(bindings) == 2
    assert by_remote["/srv/a/config.yml"] != by_remote["/srv/b/config.yml"]
    # The first file's temp copy (and any unsaved-edit baseline) is untouched.
    assert by_remote["/srv/a/config.yml"].read_text(encoding="utf-8") == "alpha\n"
    assert by_remote["/srv/b/config.yml"].read_text(encoding="utf-8") == "bravo\n"
    assert by_remote["/srv/a/config.yml"].name == "config.yml"


def test_same_path_on_another_host_gets_its_own_copy(tmp_path, monkeypatch) -> None:
    host = _host(tmp_path, monkeypatch)
    _open(host, "u@one:22", "/etc/app.conf", b"one\n")
    _open(host, "u@two:22", "/etc/app.conf", b"two\n")
    assert len(host.state[1]) == 2


def test_same_remote_maps_to_same_temp_path(tmp_path) -> None:
    assert remote_temp_path(tmp_path, "u@h:22", "/a/b.txt") == remote_temp_path(
        tmp_path, "u@h:22", "/a/b.txt"
    )
