"""#4699 D112: DAISY references resolve only to files the book owns.

An ``<audio src>`` is relative to the SMIL file that holds it, not to the
NCX; a percent-encoded name is that file; and a reference that is a URL, a
drive, a device or a stream, or that climbs out of the book, is refused and
counted so the player can say it left headings out.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.media.daisy import (
    DaisyHeading,
    book_relative,
    contained_headings,
    resolve_heading_times,
    resolve_within,
    unsupported_headings,
)


def _smil(audio_src: str) -> str:
    return (
        '<smil><body><seq><par id="h1">'
        f'<audio src="{audio_src}" clipBegin="npt=3.5s"/>'
        "</par></seq></body></smil>"
    )


def _heading(src: str) -> DaisyHeading:
    return DaisyHeading(title="One", play_order=1, src=src, depth=1)


def test_audio_resolves_relative_to_its_smil_file(tmp_path: Path) -> None:
    (tmp_path / "smil").mkdir()
    (tmp_path / "smil" / "a.mp3").write_bytes(b"audio")
    loaded: list[str] = []

    def load(name: str) -> str:
        loaded.append(name)
        return _smil("a.mp3")

    (resolved,) = resolve_heading_times([_heading("smil/ch%201.smil#h1")], load)
    assert loaded == ["smil/ch 1.smil"]
    assert resolved.audio_src == "smil/a.mp3"
    assert resolved.time_ms == 3500
    assert contained_headings([resolved], tmp_path) == [resolved]


def test_a_percent_encoded_audio_name_is_the_file(tmp_path: Path) -> None:
    (resolved,) = resolve_heading_times(
        [_heading("ch.smil#h1")], lambda _n: _smil("../book/part%20one.mp3")
    )
    assert resolved.audio_src == "../book/part one.mp3"
    assert unsupported_headings([resolved], tmp_path) == [resolved]


@pytest.mark.parametrize(
    "src",
    [
        "http://attacker.example/a.mp3",
        "file:///C:/Windows/win.ini",
        "C:/Windows/media/tada.wav",
        "a.mp3:hidden",
        "nul.mp3",
        "sub/CON",
        "../../outside.mp3",
        "//attacker.example/share/a.mp3",
    ],
)
def test_unsupported_references_are_refused_and_counted(tmp_path: Path, src: str) -> None:
    (resolved,) = resolve_heading_times([_heading("ch.smil#h1")], lambda _n: _smil(src))
    assert resolve_within(tmp_path, resolved.audio_src) is None
    assert contained_headings([resolved], tmp_path) == []
    assert unsupported_headings([resolved], tmp_path) == [resolved]


def test_book_relative_keeps_a_climb_out_visible_for_refusal() -> None:
    assert book_relative("smil/ch.smil", "../../x.mp3") == "../x.mp3"
    assert book_relative("smil/ch.smil", "../audio/x.mp3") == "audio/x.mp3"
    assert book_relative("", "x.mp3") == "x.mp3"
