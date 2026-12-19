"""#4694 row 54: a Practice Site whose WordPress copy fails part-way is not
taken as installed, and a cut-short reply while it starts is a "not yet"."""

from __future__ import annotations

import http.client
import shutil
import time
from pathlib import Path
from typing import Any

import pytest

from quill.core.wordpress import workbench_practice as wp
from quill.core.wordpress import workbench_practice_process as process
from quill.core.wordpress.workbench_practice import (
    _HANDOFF_DIR,
    _SETUP_MARKER,
    PracticeTools,
    site_url,
    start_command,
)


def _tools(tmp_path: Path) -> PracticeTools:
    core = tmp_path / "core"
    core.mkdir()
    (core / "wp-load.php").write_text("<?php", encoding="utf-8")
    (core / "index.php").write_text("<?php", encoding="utf-8")
    return PracticeTools(tmp_path / "node.exe", tmp_path / "cli.js", wordpress=core)


def test_a_copy_that_fails_part_way_leaves_nothing_to_reuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools, folder = _tools(tmp_path), tmp_path / "site"
    real_copytree = shutil.copytree

    def disk_full(src: Any, dst: Any, *args: Any, **kwargs: Any) -> Any:
        Path(dst).mkdir(parents=True)
        shutil.copyfile(Path(src) / "wp-load.php", Path(dst) / "wp-load.php")
        raise OSError(28, "No space left on device")  # index.php never arrives

    monkeypatch.setattr(wp.shutil, "copytree", disk_full)
    with pytest.raises(RuntimeError, match="could not be copied"):
        start_command(tools, folder)
    assert not (folder / "wordpress").exists()
    assert not (folder / "wordpress.partial").exists()

    monkeypatch.setattr(wp.shutil, "copytree", real_copytree)
    start_command(tools, folder)  # the next start copies it again, whole
    assert (folder / "wordpress" / "wp-load.php").is_file()
    assert (folder / "wordpress" / "index.php").is_file()


def test_a_leftover_partial_copy_is_cleared_first(tmp_path: Path) -> None:
    tools, folder = _tools(tmp_path), tmp_path / "site"
    stale = folder / "wordpress.partial"
    stale.mkdir(parents=True)
    (stale / "half.php").write_text("<?", encoding="utf-8")
    start_command(tools, folder)
    assert not stale.exists()
    assert not (folder / "wordpress" / "half.php").exists()


def test_a_cut_short_reply_while_starting_is_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    folder = tmp_path / "site"
    (folder / _HANDOFF_DIR).mkdir(parents=True)
    (folder / _HANDOFF_DIR / _SETUP_MARKER).write_text("1", encoding="utf-8")
    index = {"name": "Practice Site", "url": site_url(), "namespaces": ["wp/v2"]}
    attempts: list[int] = []

    class Response:
        status = 200

        def read(self) -> bytes:
            if not attempts or len(attempts) == 1:
                raise http.client.IncompleteRead(b"{")
            return json.dumps(index).encode()

    class Connection:
        def __init__(self, *_a: Any, **_k: Any) -> None:
            pass

        def request(self, *_a: Any, **_k: Any) -> None:
            attempts.append(1)

        def getresponse(self) -> Response:
            return Response()

        def close(self) -> None:
            pass

    class Running:
        def poll(self) -> None:
            return None

    monkeypatch.setattr(process, "HTTPConnection", Connection)
    monkeypatch.setattr(time, "sleep", lambda _s: None)
    process.wait_for_site(Running(), folder, timeout=30)  # type: ignore[arg-type]
    assert len(attempts) == 2
    assert wp.site_url() == site_url()
