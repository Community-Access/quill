"""Open from URL removes its temp file when the background parse fails."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.io.http_transport import TEMP_PREFIX
from quill.ui.main_frame_open_sources import OpenSourcesMixin


class _Frame(OpenSourcesMixin):
    def __init__(self) -> None:
        self.failure: Exception | None = None

    def _resolve_word_open_mode(self, _path: Path) -> None:
        return None

    def _docx_read_engine(self) -> None:
        return None

    def _run_background_task(self, _label: str, work: Any, on_success: Any, **_k: Any) -> None:
        try:
            on_success(work(lambda *_a: None))
        except Exception as error:  # the real runner reports it
            self.failure = error


def test_failed_background_parse_discards_only_the_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.io.open_read as open_read

    download_path = tmp_path / f"{TEMP_PREFIX}abc.docx"
    download_path.write_bytes(b"not a document")
    unrelated = tmp_path / "keep-me.docx"
    unrelated.write_bytes(b"mine")

    def boom(*_a: Any, **_k: Any) -> None:
        raise ValueError("corrupt")

    monkeypatch.setattr(open_read, "read_open_document", boom)
    frame = _Frame()
    download = SimpleNamespace(filename="report.docx", local_path=str(download_path))
    frame._open_downloaded(download)
    assert frame.failure is not None
    assert not download_path.exists()
    assert unrelated.read_bytes() == b"mine"
