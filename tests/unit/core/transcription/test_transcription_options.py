"""Render options: defaults, validation, presets and Cast's old detail setting."""

from __future__ import annotations

from dataclasses import replace

import pytest

from quill.core.transcription import (
    PRESETS,
    TranscriptRenderOptions,
    from_legacy_detail,
    preset,
    preset_name,
)
from quill.core.transcription.options import CONTENTS_MIN_SECTIONS, PRESET_LABELS


def test_defaults_are_the_reading_preset_from_the_plan() -> None:
    options = TranscriptRenderOptions()
    assert options.show_speakers is True
    assert options.timestamps == "headings"
    assert options.label_style == "bold"
    assert options.repeat_speaker_on_continuation is False
    assert options.contents == "auto"
    assert options.summary == "top"
    assert options.verbatim == "clean"
    assert options.automatic_notice is True
    assert PRESETS["reading"] == options


@pytest.mark.parametrize(
    "field,value",
    [
        ("timestamps", "sometimes"),
        ("label_style", "italic"),
        ("contents", "maybe"),
        ("summary", "middle"),
        ("verbatim", "rough"),
        ("interval_minutes", 0),
    ],
)
def test_invalid_values_are_refused(field: str, value: object) -> None:
    with pytest.raises(ValueError):
        TranscriptRenderOptions(**{field: value})  # type: ignore[arg-type]


def test_contents_auto_at_four_sections() -> None:
    options = TranscriptRenderOptions()
    assert CONTENTS_MIN_SECTIONS == 4
    assert not options.wants_contents(3)
    assert options.wants_contents(4)
    assert TranscriptRenderOptions(contents="always").wants_contents(1)
    assert not TranscriptRenderOptions(contents="always").wants_contents(0)
    assert not TranscriptRenderOptions(contents="never").wants_contents(10)


def test_presets() -> None:
    assert list(PRESETS) == ["reading", "citing", "just_the_words", "captions"]
    assert list(PRESET_LABELS.values()) == ["Reading", "Citing", "Just the words", "Captions"]
    assert PRESETS["citing"].timestamps == "turn"
    words = PRESETS["just_the_words"]
    assert (words.show_speakers, words.timestamps) == (False, "none")
    assert PRESETS["captions"].timestamps == "paragraph"


def test_preset_lookup_and_name() -> None:
    assert preset("citing") == PRESETS["citing"]
    assert preset("nonsense") == PRESETS["reading"]
    for name, options in PRESETS.items():
        assert preset_name(options) == name
    assert preset_name(replace(PRESETS["reading"], label_style="plain")) == "custom"


@pytest.mark.parametrize(
    "stored,speakers,timestamps",
    [
        ("speakers", True, "headings"),
        ("timestamps", False, "turn"),
        ("both", True, "turn"),
        ("plain", False, "none"),
        ("junk", True, "headings"),
        (None, True, "headings"),
    ],
)
def test_legacy_detail_maps_across_as_c6_says(
    stored: object, speakers: bool, timestamps: str
) -> None:
    options = from_legacy_detail(stored)
    assert (options.show_speakers, options.timestamps) == (speakers, timestamps)


def test_legacy_detail_keeps_the_other_options_from_base() -> None:
    base = TranscriptRenderOptions(label_style="plain", summary="off")
    options = from_legacy_detail("both", base=base)
    assert (options.label_style, options.summary) == ("plain", "off")
