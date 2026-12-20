"""SAPI 5 rendering speaks plain text literally and SSML as SSML (#4708 row 29)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core import read_aloud
from quill.platform.windows import sapi5


class _Stream:
    Format: object = None

    def Open(self, path: str, _mode: int, _events: bool) -> None:  # noqa: N802 - SAPI's name
        Path(path).write_bytes(b"RIFF")

    def Close(self) -> None:  # noqa: N802 - SAPI's name
        pass


class _Voice:
    AudioOutputStream: object = None

    def __init__(self, spoken: list[tuple[str, int]]) -> None:
        self._spoken = spoken

    def Speak(self, text: str, flags: int) -> None:  # noqa: N802 - SAPI's name
        self._spoken.append((text, flags))


class _Comtypes:
    def __init__(self) -> None:
        self.spoken: list[tuple[str, int]] = []

    def CreateObject(self, name: str) -> object:  # noqa: N802 - comtypes' name
        if name == "SAPI.SpVoice":
            return _Voice(self.spoken)
        if name == "SAPI.SpFileStream":
            return _Stream()
        return type("Fmt", (), {"Type": 0})()


@pytest.fixture
def fake_sapi(monkeypatch: pytest.MonkeyPatch) -> _Comtypes:
    fake = _Comtypes()
    monkeypatch.setattr(sapi5, "_cc", fake)
    monkeypatch.setattr(sapi5, "available", lambda: True)
    monkeypatch.setattr(sapi5, "apply_settings", lambda *_a, **_k: None)
    return fake


def test_plain_text_with_angle_brackets_is_spoken_literally(
    fake_sapi: _Comtypes, tmp_path: Path
) -> None:
    text = "If a < b and b > c, use <emph>this</emph> literally."
    read_aloud.synthesize_to_file_with_sapi5(text, tmp_path / "out.wav")
    assert fake_sapi.spoken == [(text, sapi5._SVSF_IS_NOT_XML)]


def test_ssml_still_goes_to_sapi_as_xml(fake_sapi: _Comtypes, tmp_path: Path) -> None:
    ssml = '<speak><phoneme alphabet="ipa" ph="kwɪl">QUILL</phoneme></speak>'
    read_aloud.synthesize_to_file_with_sapi5(ssml, tmp_path / "out.wav")
    assert fake_sapi.spoken == [(ssml, sapi5._SVSF_IS_XML)]


def test_explicit_plain_choice_overrides_a_speak_prefix(
    fake_sapi: _Comtypes, tmp_path: Path
) -> None:
    sapi5.synthesize_to_wav("<speak> is a tag name", tmp_path / "out.wav", as_ssml=False)
    assert fake_sapi.spoken == [("<speak> is a tag name", sapi5._SVSF_IS_NOT_XML)]
