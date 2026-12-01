"""#2679: Convert File runs the engine on a worker and replaces the target atomically."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import quill.ui.main_frame_convert_file as mod
from quill.ui.braille_file_convert import brf_convert_work
from quill.ui.main_frame_convert_file import ConvertFileMixin


class _Wx:
    ICON_QUESTION, YES_NO, NO_DEFAULT, YES_DEFAULT, ICON_ERROR, OK, YES = 1, 2, 4, 8, 16, 32, 64


class _Host(ConvertFileMixin):
    def __init__(self, request: Any) -> None:
        self._wx = _Wx()
        self.frame = object()
        self.settings = SimpleNamespace()
        self.request = request
        self.pending: list[tuple[Any, Any]] = []
        self.statuses: list[str] = []
        self.spoken: list[str] = []
        self.boxes: list[str] = []
        self.written: list[Path] = []
        self.opened: list[Path] = []

    def _show_modal_dialog(self, *_a: Any) -> int:
        return 0

    def _file_dialog_default_dir(self) -> str:
        return ""

    def _show_message_box(self, message: str, *_a: Any) -> int:
        self.boxes.append(message)
        return _Wx.YES

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _announce(self, message: str) -> None:
        self.spoken.append(message)

    def _run_background_task(self, label: str, work: Any, on_success: Any, **_kw: Any) -> None:
        self.pending.append((work, on_success))

    def _remember_convert_file_choices(self, *_a: Any) -> None:
        pass

    def _record_recent(self, _target: Path) -> None:
        pass

    def _report_written(self, _a: str, _b: str, target: Path, reason: str = "") -> None:
        self.written.append(target)

    def open_file(self, path: Path | None = None) -> None:
        self.opened.append(path)  # type: ignore[arg-type]


@pytest.fixture
def host(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> _Host:
    source = tmp_path / "in.docx"
    source.write_bytes(b"x")
    target = tmp_path / "out.md"
    request = SimpleNamespace(
        source_path=source,
        output_path=target,
        output_dir=tmp_path,
        output_token="gfm",
        engine="markitdown",
        action="save",
    )
    monkeypatch.setattr(mod, "get_external_tool_status", lambda _n: SimpleNamespace(installed=True))
    monkeypatch.setattr(
        "quill.ui.convert_file_dialog.ConvertFileDialog",
        lambda *_a, **_k: SimpleNamespace(prompt=lambda: request),
    )
    return _Host(request)


def test_markitdown_conversion_runs_on_the_worker_not_the_handler(
    host: _Host, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    ran: list[str] = []
    monkeypatch.setattr(
        mod, "markitdown_or_own_reader", lambda p: (ran.append(p.name) or "# hello\n", "")
    )
    host.convert_file()
    assert ran == [] and not (tmp_path / "out.md").exists()  # nothing happened in the handler
    assert host.spoken == ["Converting in.docx (MarkItDown)"]
    work, landed = host.pending[0]
    outcome = work(lambda *_a: None)
    assert ran == ["in.docx"] and (tmp_path / "out.md").read_text() == "# hello\n"
    assert not list(tmp_path.glob(".*quill-tmp*"))
    landed(outcome)
    assert host.written == [tmp_path / "out.md"]


def test_failed_conversion_keeps_the_file_that_was_there(
    host: _Host, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "out.md").write_text("old and precious")

    def partial_then_fail(_p: Path) -> tuple[str, str]:
        raise RuntimeError("converter crashed")

    monkeypatch.setattr(mod, "markitdown_or_own_reader", partial_then_fail)
    host.convert_file()
    work, landed = host.pending[0]
    landed(work(lambda *_a: None))
    assert (tmp_path / "out.md").read_text() == "old and precious"
    assert host.boxes[-1] == "Conversion failed: converter crashed"
    assert host.statuses[-1] == "Conversion failed" and host.written == []


def test_braille_source_converts_on_the_worker_and_replaces_atomically(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    source = tmp_path / "book.brf"
    source.write_text("brl")
    target = tmp_path / "book.md"
    target.write_text("old")
    monkeypatch.setattr(
        "quill.core.braille_detect.detect_braille_table",
        lambda _t: SimpleNamespace(table="t", label="UEB"),
    )
    monkeypatch.setattr("quill.core.braille_worker_client.back_translate", lambda *_a, **_k: "text")
    work = brf_convert_work(source, "gfm", target)
    assert target.read_text() == "old"  # building the work did nothing
    message, ok = work(lambda *_a: None)
    assert ok and target.read_text() == "text"
    assert message == "Converted book.brf. Detected UEB. Saved book.md."


def test_braille_failure_reports_and_leaves_target_alone(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.core import braille_worker_client as worker

    source = tmp_path / "book.brf"
    source.write_text("brl")
    target = tmp_path / "book.md"
    target.write_text("old")
    monkeypatch.setattr(
        "quill.core.braille_detect.detect_braille_table",
        lambda _t: SimpleNamespace(table="t", label="UEB"),
    )

    def boom(*_a: Any, **_k: Any) -> str:
        raise worker.WorkerError("worker died")

    monkeypatch.setattr("quill.core.braille_worker_client.back_translate", boom)
    message, ok = brf_convert_work(source, "gfm", target)(lambda *_a: None)
    assert not ok
    assert message.startswith("Back-translation failed: ")
    assert message.endswith("worker died")
    assert target.read_text() == "old"
