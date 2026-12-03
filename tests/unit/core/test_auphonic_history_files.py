"""History file downloads and paging, never a live Auphonic request."""

from __future__ import annotations

from dataclasses import replace

import pytest

from quill.core.publish import auphonic, auphonic_account
from quill.core.publish.auphonic_history_download import available_files, download_files


def _status():
    return auphonic.ProductionStatus(
        "U1",
        3,
        "Done",
        [
            {
                "filename": "voice.mp3",
                "format": "mp3",
                "download_url": "https://auphonic.com/results/voice.mp3",
            },
            {
                "filename": "levels.json",
                "format": "json",
                "download_url": "https://auphonic.com/results/levels.json",
            },
            {
                "filename": "tracks.zip",
                "format": "zip",
                "download_url": "https://auphonic.com/results/tracks.zip",
            },
        ],
    )


def test_available_files_includes_non_audio_but_no_fabricated_or_unsafe_files():
    status = _status()
    status.output_files.extend([
        {"filename": "unsafe.txt", "download_url": "https://evil.example/unsafe.txt"},
        {"download_url": "https://auphonic.com/results/unnamed.txt"},
        {"filename": "missing.txt"},
        {"filename": "bad.txt", "download_url": "https://[bad/url"},
    ])
    outputs, skipped = available_files(status)
    assert [row["filename"] for row in outputs] == ["voice.mp3", "levels.json", "tracks.zip"]
    assert skipped == 4
    assert available_files(replace(status, output_files=[])) == ([], 0)


def test_selected_file_and_all_files_are_exact_and_never_overwrite(monkeypatch, tmp_path):
    calls = []

    def request(url, token, *, sink, **kwargs):
        calls.append(url)
        sink.write(b"returned content")

    monkeypatch.setattr(auphonic, "_request", request)
    (tmp_path / "levels.json").write_text("keep", encoding="utf-8")
    result = download_files(
        "token", _status(), [1], tmp_path, is_cancelled=lambda: False, progress=lambda _: None
    )
    assert [p.name for p in result.files] == ["levels (2).json"]
    assert calls == ["https://auphonic.com/results/levels.json"]
    assert (tmp_path / "levels.json").read_text(encoding="utf-8") == "keep"
    calls.clear()
    result = download_files(
        "token",
        _status(),
        [0, 1, 2],
        tmp_path,
        is_cancelled=lambda: False,
        progress=lambda _: None,
    )
    assert [p.name for p in result.files] == ["voice.mp3", "levels (3).json", "tracks.zip"]
    assert len(calls) == 3 and not result.error and not result.cancelled
    assert not list(tmp_path.glob(".*.part"))


@pytest.mark.parametrize("cancelled", [False, True])
def test_partial_bulk_results_survive_failure_or_cancellation(monkeypatch, tmp_path, cancelled):
    calls = []

    def request(url, token, *, sink, **kwargs):
        calls.append(url)
        sink.write(b"content")
        if len(calls) == 2:
            if cancelled:
                raise auphonic.AuphonicCancelled("Stopped")
            raise auphonic.AuphonicError("Expired output")

    monkeypatch.setattr(auphonic, "_request", request)
    result = download_files(
        "token",
        _status(),
        [0, 1, 2],
        tmp_path,
        is_cancelled=lambda: False,
        progress=lambda _: None,
    )
    assert [p.name for p in result.files] == ["voice.mp3"]
    assert result.files[0].read_bytes() == b"content"
    assert result.cancelled is cancelled
    assert ("Expired output" in result.error) is not cancelled
    assert len(calls) == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == ["voice.mp3"]


@pytest.mark.parametrize(
    "indices,status,cancelled",
    [
        ([], 3, False),
        ([-1], 3, False),
        ([3], 3, False),
        ([0], 4, False),
        ([0], 3, True),
    ],
)
def test_invalid_or_unfinished_or_cancelled_selection_does_not_contact_service(
    monkeypatch, tmp_path, indices, status, cancelled
):
    def forbidden(*args, **kwargs):
        pytest.fail("No network request is permitted")

    monkeypatch.setattr(auphonic, "_request", forbidden)
    result = download_files(
        "token",
        replace(_status(), status=status),
        indices,
        tmp_path,
        is_cancelled=lambda: cancelled,
        progress=lambda _: None,
    )
    assert not result.files
    assert result.error or result.cancelled


def test_filename_cannot_escape_or_use_windows_streams(monkeypatch, tmp_path):
    monkeypatch.setattr(auphonic, "_request", lambda *args, sink, **kwargs: sink.write(b"result"))
    status = replace(
        _status(),
        output_files=[
            {
                "filename": "..\\..\\voice.wav:secret",
                "download_url": "https://auphonic.com/results/output.wav",
            },
        ],
    )
    result = download_files(
        "token", status, [0], tmp_path, is_cancelled=lambda: False, progress=lambda _: None
    )
    assert [p.name for p in result.files] == ["voice.wav_secret"]
    assert result.files[0].parent == tmp_path


def test_production_pagination_uses_documented_minimal_data_and_offsets(monkeypatch):
    urls = []

    def response(url, token):
        urls.append(url)
        return {"data": []}

    monkeypatch.setattr(auphonic, "_json", response)
    assert auphonic_account.list_productions("token", limit=100, offset=200) == []
    assert urls == ["https://auphonic.com/api/productions.json?limit=100&offset=200&minimal_data=1"]
    monkeypatch.setattr(auphonic, "_json", lambda *args: {"data": None})
    with pytest.raises(auphonic.AuphonicError, match="unexpected production list"):
        auphonic_account.list_productions("token", offset=200)
