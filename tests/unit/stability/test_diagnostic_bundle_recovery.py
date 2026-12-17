"""Shared Save Diagnostics entry point, with synthetic logs and destinations (#2497)."""

from __future__ import annotations

import json
import os
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest

from quill.stability import build_diagnostic_bundle


@pytest.mark.parametrize("failure", ["write", "replace"])
@pytest.mark.parametrize("existing", [True, False])
def test_failed_save_preserves_destination(tmp_path: Path, failure: str, existing: bool) -> None:
    output = tmp_path / "reports" / "support.zip"
    output.parent.mkdir()
    if existing:
        build_diagnostic_bundle(output_path=output, recent_commands=["file.open"])
        original = output.read_bytes()
    log = tmp_path / "quill.log"
    log.write_text("later session", encoding="utf-8")
    fail = OSError("simulated storage failure")
    if failure == "write":
        # Fail after metadata has entered the new archive.
        original_write = zipfile.ZipFile.writestr

        def write(archive, name, data):
            if name == "quill.log":
                raise fail
            original_write(archive, name, data)

        interrupt = patch.object(zipfile.ZipFile, "writestr", write)
    else:
        interrupt = patch.object(os, "replace", side_effect=fail)
    with interrupt, pytest.raises(OSError, match="simulated storage failure"):
        build_diagnostic_bundle(logs_path=log, output_path=output)
    if existing:
        assert output.read_bytes() == original
    assert list(output.parent.iterdir()) == ([output] if existing else [])


def test_save_bounds_inputs_and_keeps_other_diagnostics(tmp_path: Path, monkeypatch) -> None:
    from quill.stability import crash_report

    output = tmp_path / "support.zip"
    output.write_bytes(b"old destination")
    log = tmp_path / "user-selected-filename.log"
    log.write_bytes(b"x" * 65)
    dump = tmp_path / "trace.log"
    dump.write_bytes(b"y" * 64)
    monkeypatch.setattr(crash_report, "_MAX_LOG_BYTES", 64)
    real_open = Path.open
    reads = []

    def open_log(path, *args, **kwargs):
        stream = real_open(path, *args, **kwargs)
        if path in (log, dump):
            read = stream.read

            def bounded(size=-1):
                reads.append(size)
                assert 0 < size <= 65
                return read(size)

            stream.read = bounded
        return stream

    monkeypatch.setattr(Path, "open", open_log)
    assert (
        build_diagnostic_bundle(logs_path=log, thread_dump_path=dump, output_path=output) == output
    )
    assert len(reads) == 2
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
        assert "quill.log" not in archive.namelist()
        # A complete token-shaped record at the limit still goes through redaction.
        assert archive.read("thread-dump.log").strip() == b"[TOKEN]"
        metadata = archive.read("metadata.json")
        assert log.name.encode() not in metadata
        assert json.loads(metadata)["oversized_inputs"] == ["quill.log"]
