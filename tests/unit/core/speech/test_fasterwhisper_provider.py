"""Tests for the Faster Whisper provider's pure helpers and wiring (#617 S4)."""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.speech import catalog
from quill.core.speech.providers import fasterwhisper as fw
from quill.core.speech.service import default_registry


@dataclass
class _Seg:
    start: float
    end: float
    text: str


def test_segments_from_faster_whisper_maps_and_drops_empty() -> None:
    raw = [_Seg(0.0, 1.5, " Hello "), _Seg(1.5, 2.0, "   "), _Seg(2.0, 3.0, "world")]
    segs = fw.segments_from_faster_whisper(raw)
    assert [s.text for s in segs] == ["Hello", "world"]
    assert segs[0].start_seconds == 0.0
    assert segs[1].end_seconds == 3.0
    # Faster Whisper does not attribute speakers.
    assert all(s.speaker == "" for s in segs)


def test_pick_device_and_compute_returns_known_pair() -> None:
    device, compute = fw.pick_device_and_compute()
    assert device in {"cpu", "cuda"}
    assert compute in {"int8", "float16"}


def test_no_hugging_face_progress_helper_is_left() -> None:
    """Downloads come from QUILL's mirror with its own progress; the old
    Hugging Face tqdm helper was dead code that only tests called (#4694 row 43)."""
    assert not hasattr(fw, "_make_progress_tqdm")


def test_catalog_has_recommended_and_distil() -> None:
    ids = {m.id for m in catalog.FASTER_WHISPER_MODELS}
    assert catalog.FASTER_WHISPER_RECOMMENDED_MODEL_ID in ids
    assert "distil-large-v3" in ids
    small = catalog.fw_model_by_id("small")
    assert small is not None
    # download_url carries the Hugging Face repo id, not a file URL.
    assert small.download_url == "Systran/faster-whisper-small"


def test_provider_identity_and_unsupported_lookup() -> None:
    provider = fw.FasterWhisperProvider()
    assert provider.id == "fasterwhisper"
    assert "Faster Whisper" in provider.display_name
    assert catalog.fw_model_by_id("does-not-exist") is None


def test_registry_registers_faster_whisper_when_available() -> None:
    """faster_whisper is installed in the dev env, so it should register."""
    registry = default_registry()
    ids = registry.ids()
    assert "whispercpp" in ids  # bundled engine always present
    if fw.FasterWhisperProvider().is_available():
        assert "fasterwhisper" in ids
