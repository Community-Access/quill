"""Use the File menu callback with a synthetic take and temporary card."""

import wave
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("wx")
from quill.apps import capture_stream
from quill.apps.capture_after_save import CaptureAfterSave
from quill.core.devices import vr_audio, vr_transfer
from quill.core.devices.vr_stream import CardInfo


@pytest.fixture
def capture(tmp_path, monkeypatch):
    host = CaptureAfterSave()
    host._path = tmp_path / "take.wav"
    host._path.write_bytes(b"original")
    target = tmp_path / "Saved.wav"
    with wave.open(str(target), "wb") as out:
        out.setparams((1, 2, 8000, 0, "NONE", "NONE"))
        out.writeframes(bytes(16000))
    host._saved_as = (host._path, target, "wav", None, (target,))
    host._session = None
    host._busy = host._take_unsaved = False
    host._saving_now = lambda: False
    host._announce = Mock()
    host.frame = host.studio_btn = host.again_btn = Mock()
    monkeypatch.setattr(capture_stream, "send_local", Mock())
    return host


@pytest.mark.parametrize(
    "reason", ["unsaved", "saving", "busy", "active", "tracks", "video", "rehearsal", "other"]
)
def test_blocked(capture, reason):
    original, target, *_ = capture._saved_as
    if reason == "video":
        target = target.with_suffix(".mp4")
        capture._saved_as = (original, target, "video", None, (target,))
    elif reason == "tracks":
        capture._saved_as = (original, target, "wav", None, (original,))
    elif reason == "rehearsal":
        capture._last_rehearsal = original.parent
    elif reason == "other":
        capture._path = target
    elif reason == "unsaved":
        capture._take_unsaved = True
    elif reason == "active":
        capture._session = object()
    elif reason == "saving":
        capture._saving_now = lambda: True
    else:
        capture._busy = True
    capture._send_stream()
    capture_stream.send_local.assert_not_called()
    capture._announce.assert_called_once()


def test_file_menu_to_card(capture, tmp_path, monkeypatch):
    row = next(r for r in capture._after_save_rows() if r[0] == "send_stream")
    assert row[1].endswith("\tAlt+Shift+V")
    row[2]()
    _, _, prepare, eligible = capture_stream.send_local.call_args.args
    assert eligible()
    source = prepare(tmp_path)
    assert source.source == capture._saved_as[1]
    original = source.source.read_bytes()
    monkeypatch.setattr(
        vr_audio,
        "probe",
        lambda _: SimpleNamespace(audio=[SimpleNamespace(codec_name="pcm_s16le")]),
    )
    item, _ = vr_audio.prepare(source, tmp_path / "copy", vr_audio.Stop(lambda: False))
    root = tmp_path / "card"
    root.mkdir()
    card = CardInfo(root, "", 1, 2**28, "FAT32")
    jobs = vr_transfer.plan([item], card)
    assert "Sent 1" in vr_transfer.transfer(card, jobs, check=lambda: None, progress=lambda _: None)
    (output,) = (root / "$VRPodcasts" / "Recordings").glob("*Saved.wav")
    assert output.read_bytes() == original == source.source.read_bytes()
    assert capture._path.read_bytes() == b"original"
    capture._saved_as = None
    assert not eligible()
