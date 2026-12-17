"""Exercise the Recordings list shortcut without a card reader or sound device."""

import wave
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("wx")

from quill.core.devices import vr_audio, vr_transfer
from quill.core.devices.vr_stream import CardInfo, StreamError
from quill.core.radio.recordings_index import STATUS_RECORDED, STATUS_RECORDING, RecordingEntry
from quill.ui import send_to_vr_stream
from quill.ui.radio import recordings_marks, recordings_split


@pytest.mark.parametrize(
    ("name", "station"), [("Test FM - 2026-01-01 12-01-00", "Test FM"), ("Show", "Other stations")]
)
def test_selected_recording(tmp_path, monkeypatch, name, station):
    path = tmp_path / (name + ".wav")
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, 8000, 0, "NONE", "NONE"))
        out.writeframes(bytes(16000))
    original = path.read_bytes()
    entry = RecordingEntry(
        "one",
        name,
        STATUS_RECORDED,
        path,
        len(original),
        datetime.fromtimestamp(path.stat().st_mtime),
    )
    dialog = SimpleNamespace(
        _wx=SimpleNamespace(WXK_DELETE=127), _selected=lambda: entry, _win=Mock(), _announce=Mock()
    )
    launch = Mock()
    monkeypatch.setattr(send_to_vr_stream, "send_local", launch)
    event = SimpleNamespace(
        AltDown=lambda: True,
        ShiftDown=lambda: True,
        ControlDown=lambda: False,
        GetKeyCode=lambda: ord("V"),
    )
    recordings_marks.on_key(dialog, event)
    _, _, prepare, eligible = launch.call_args.args
    assert eligible()
    source = prepare(tmp_path)
    info = SimpleNamespace(audio=[SimpleNamespace(codec_name="pcm_s16le")])
    monkeypatch.setattr(vr_audio, "probe", lambda _: info)
    item, _ = vr_audio.prepare(source, tmp_path / "copy", vr_audio.Stop(lambda: False))
    assert item.source != path
    root = tmp_path / "card"
    root.mkdir()
    card = CardInfo(root, "", 1, 2**28, "FAT32")
    jobs = vr_transfer.plan([item], card)
    assert jobs[0].relative.parts[:-1] == ("$VRPodcasts", "Radio Recordings", station)
    assert "Sent 1" in vr_transfer.transfer(card, jobs, check=lambda: None, progress=lambda _: None)
    assert (root / jobs[0].relative).read_bytes() == original == path.read_bytes()
    entry.status = STATUS_RECORDING
    assert not eligible()
    recordings_split.send_recording(dialog)
    launch.assert_called_once()
    path.write_bytes(b"new")
    with pytest.raises(StreamError):
        prepare(tmp_path)
