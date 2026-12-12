"""Recording entry points should decline incomplete station data before probing."""

from pathlib import Path
from unittest.mock import Mock

import pytest

from quill.core.radio import recording, youtube


@pytest.mark.parametrize(
    "address",
    [
        "",
        "Station One",
        "https://",
        "https://music.example:old/live",
        "archive://station.example/old",
    ],
)
def test_record_now_declines_unusable_address_before_probe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, address: str
) -> None:
    monkeypatch.setattr(recording, "find_ffmpeg", lambda: "ffmpeg")
    probe = Mock(side_effect=AssertionError("unexpected probe"))
    monkeypatch.setattr(recording, "probe_capture_extension", probe)
    folder = tmp_path / "recordings"
    settings = recording.RecordingSettings(destination_root=str(folder), format="copy")
    with pytest.raises(recording.RecordingError, match="stream address"):
        recording.RadioRecorder().start(
            station_name="Station One", stream_url=address, settings=settings
        )
    assert not folder.exists()
    probe.assert_not_called()


def test_test_recording_also_checks_resolved_media(monkeypatch: pytest.MonkeyPatch) -> None:
    page = "https://www.youtube.com/watch?v=abcdefghijk"
    result = youtube.YouTubeStream(page_url=page, stream_url="")
    monkeypatch.setattr(youtube, "resolve_youtube_stream", lambda url: result)
    with pytest.raises(recording.RecordingError, match="stream address"):
        recording._resolve_capture_url(page)


@pytest.mark.parametrize(
    "scheme", ["http", "https", "rtmp", "rtmps", "rtsp", "udp", "rtp", "icecast"]
)
def test_network_stream_is_preserved(scheme: str) -> None:
    address = f"{scheme}://music.example:8080/radio?show=Drive%20Time"
    assert recording._resolve_capture_url(address) == address
