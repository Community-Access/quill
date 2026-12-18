"""The text and offset maps behind every transcript reader, independent of wx."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from quill.core.podcasts.transcripts import TranscriptCue, parse_transcript_cues
from quill.core.transcription import reader_keys, reader_store
from quill.core.transcription.build import BuildOptions, from_cues
from quill.core.transcription.document import Section, TranscriptMeta
from quill.core.transcription.edit import SpeakerEditError
from quill.core.transcription.options import TranscriptRenderOptions
from quill.core.transcription.reader_session import ReaderSession


@pytest.fixture
def reading(tmp_path, monkeypatch):
    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    cues = [
        TranscriptCue(0, 2500, "Hello 🌳.", "Ada"),
        TranscriptCue(3000, 4000, "First words.", "Ada"),
        TranscriptCue(24000, 25000, "Same voice.", "Ada"),
        TranscriptCue(61000, 64000, "Another speaker.", "Ben"),
        TranscriptCue(124000, 130000, "Last words.", "Ada"),
    ]
    doc = from_cues(
        cues,
        meta=TranscriptMeta(title="Review", automatic=True),
        sections=[Section("Welcome", 0), Section("Details", 60000)],
        options=BuildOptions(back_channels="keep"),
    )
    return ReaderSession.open(doc, cues=cues, store=reader_store.for_key("episode", doc.to_json()))


def test_one_source_of_reader_keys():
    table = [row for row in reader_keys.READER_KEYS if row.key]
    assert len({row.key for row in table}) == len(table)
    letters = [row.label.split("&")[1][0].lower() for row in table if "&" in row.label]
    assert len(set(letters)) == len(letters)
    for row in table:
        assert reader_keys.menu_label(row).endswith("\t" + row.key)
        cmd = reader_keys.command_for_chord(row.key)
        assert cmd == ("" if row.native else row.command)
        assert row.label.replace("&", "").rstrip(".") in reader_keys.describe_key(row.key)
    assert reader_keys.chord_for("s", alt=True, shift=True) == "Alt+Shift+S"
    assert reader_keys.chord_for("period", ctrl=True) == "Ctrl+."
    assert not reader_keys.command_for_chord("Ctrl+C")


def test_jumps_and_word_precision_inside_a_merged_turn(reading):
    s = reading
    index = s.view.text.index("First words")
    assert s.time_at(index) == 3000
    assert s.cue_index(index) == 1
    assert s.offset_for_time(3300) == index
    assert s.position(index) == (0, 0)
    assert s.position(s.move(index, "next_speaker_change")) == (1, 0)
    assert s.position(s.move(index, "next_same_speaker")) == (2, 0)
    assert s.move(index, "previous_same_speaker") is None
    at = s.move(index, "next_section")
    assert s.view.text.startswith("Section: Details", at)
    assert s.time_at(at) == 60000
    assert s.view.text.startswith("Section: Welcome", s.move(at, "previous_section"))
    assert s.time_at(s.view.text.index("Review")) is None


@pytest.mark.parametrize("mode", ("none", "headings", "turn", "paragraph", "interval"))
@pytest.mark.parametrize("names", (True, False))
def test_view_keeps_current_words_and_source_when_switches_change(reading, mode, names):
    s = reading
    original = s.doc
    before = s.anchor(s.view.text.index("Same voice") + 5)
    s.apply_options(replace(s.options, show_speakers=names, timestamps=mode, interval_minutes=2))
    offset = s.restore(before)
    assert s.view.text.startswith("voice", offset)
    assert s.doc is original
    first = next(line.text for line in s.view.lines if line.position == (0, 0))
    assert first.startswith("Ada") is names
    assert ("0:00" in first) == (mode in {"turn", "paragraph", "interval"})
    assert first.endswith("Hello 🌳. First words.")
    heading = s.view.lines[s.view.heading_lines()[1]]
    assert ("," in heading.text) == (mode != "none")
    assert "Ada" in s.where(offset) and "turn 1" in s.where(offset)
    assert "Ben" in s.where(s.move(offset, "next_speaker_change"))
    assert s.move(offset, "next_section") is not None
    saved = reader_store.load_options()
    assert saved == s.options
    assert s.doc.turns[0].paragraphs[1].start_ms == 24000


@pytest.mark.parametrize(
    ("detail", "show", "mode"),
    [
        ("speakers", True, "headings"),
        ("timestamps", False, "turn"),
        ("both", True, "turn"),
        ("plain", False, "none"),
    ],
)
def test_migrate_legacy_settings_and_keep_new_choice(reading, detail, show, mode):
    view = reader_store.load_options(detail)
    assert view.show_speakers is show and view.timestamps == mode
    changed = replace(view, timestamps="interval", interval_minutes=4)
    reading.apply_options(changed)
    reading.apply_options(replace(changed, timestamps="none"))
    assert reader_store.visible_timestamps() == "interval"
    assert reader_store.load_options(detail).interval_minutes == 4


def test_filter_then_rename_or_merge_keeps_the_source_safe(reading):
    s = reading
    original = s.doc
    speaker = s.speaker(s.view.text.index("Another speaker."))
    s.filter_to(speaker)
    assert "Hello" not in s.view.text and "Another speaker" in s.view.text
    assert "Hello" in s.export("txt")
    s.rename(speaker, "Dana")
    assert "Dana:" in s.view.text
    reopened = ReaderSession.open(original, store=s.store, cues=s.cues)
    assert "Dana:" in reopened.view.text
    with pytest.raises(SpeakerEditError):
        s.rename(speaker, "ada")
    with pytest.raises(SpeakerEditError):
        s.rename(speaker, "a\nb")
    s.rename(speaker, "Ada", merge="s1")
    assert len(s.doc.speakers) == 1 and s.view.speaker_filter == "s1"
    assert "Dana:" not in s.view.text and "Hello" in s.view.text
    assert original.speakers[speaker].display_name == "Ben"


@pytest.mark.parametrize(
    ("kind", "mime"),
    [("srt", "application/x-subrip"), ("vtt", "text/vtt"), ("json", "application/json")],
)
def test_caption_options_never_lose_supplied_times(reading, kind, mime):
    s = reading
    s.rename("s2", "Dana")
    options = TranscriptRenderOptions(show_speakers=False, timestamps="none")
    for show in (False, True):
        result = s.export(kind, replace(options, show_speakers=show))
        assert ("Dana" in result) == show
        cues = parse_transcript_cues(result.encode(), mime)
        assert [(c.start_ms, c.end_ms) for c in cues] == [(c.start_ms, c.end_ms) for c in s.cues]
    assert s.options != options


def test_sidecar_rejects_changed_source_and_leaves_original_json_alone(reading, tmp_path):
    text = reading.doc.to_json()
    path = tmp_path / "private.json"
    path.write_text(text, encoding="utf-8")
    stored = reader_store.for_file(path, text)
    stored.save(reading.doc)
    assert stored.path != path and path.read_text(encoding="utf-8") == text
    assert stored.load() == reading.doc
    assert reader_store.for_file(path, text + " ").load() is None
    stored.path.write_text(json.dumps({"source_sha256": stored.source, "schema": 999}))
    assert stored.load() is None


def test_corrupt_preferences_are_safe(reading, tmp_path):
    (tmp_path / reader_store.PREFERENCES_FILE).write_text(
        json.dumps({
            "show_speakers": "false",
            "timestamps": [],
            "interval_minutes": 0,
            "repeat_speaker": "true",
        })
    )
    assert reader_store.load_options() == TranscriptRenderOptions()


def test_overlapping_voices_keep_their_labels_after_rename_and_merge(tmp_path, monkeypatch):
    from quill.core.transcription.reader_source import from_recording

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    rows = [
        TranscriptCue(1000, 3000, "Words", "A"),
        TranscriptCue(1000, 2900, "Other", "B"),
        TranscriptCue(2500, 3900, "Last", "B"),
    ]
    reader = from_recording(rows, title="Overlap")
    assert reader.cue_index(reader.view.text.index("Words")) == 0
    assert reader.cue_index(reader.view.text.index("Other")) == 1
    reader.rename("s1", "Dana")
    assert [c.speaker for c in reader.labelled_cues()] == ["Dana", "B", "B"]
    reader.rename("s2", "Dana", merge="s1")
    assert [c.speaker for c in reader.labelled_cues()] == ["Dana"] * 3
    assert reader.time_at(reader.view.text.index("Last")) == 2500


def test_read_local_caption_edits_are_separate_and_expire_on_new_content(tmp_path, monkeypatch):
    from quill.core.transcription.reader_source import from_file

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    path = tmp_path / "Talk.vtt"
    body = "WEBVTT\n\n00:00.000 --> 00:05.000\n<v Ann>Opening</v>\n"
    path.write_text(body, encoding="utf-8")
    s = from_file(path)
    s.rename("s1", "Ada")
    assert from_file(path).doc.display_name("s1") == "Ada"
    assert path.read_text(encoding="utf-8") == body
    path.write_text(body.replace("Opening", "Other"), encoding="utf-8")
    assert from_file(path).doc.display_name("s1") == "Ann"


def test_untimed_text_has_no_made_up_timing(tmp_path, monkeypatch):
    from quill.core.transcription.reader_source import from_file

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    path = tmp_path / "Speech.txt"
    path.write_text("Hello\nLast", encoding="utf-8")
    s = from_file(path)
    s.apply_options(replace(s.options, timestamps="turn"))
    word = s.view.text.index("Hello")
    assert not s.timed and s.time_at(word) is None and s.offset_for_time(10) is None
    assert "seconds" not in s.where(word) and "0:00" not in s.view.text
    assert "0:00" not in s.export("md")
    with pytest.raises(ValueError, match="no caption timings"):
        s.export("json")


@pytest.mark.parametrize(
    ("ext", "data"),
    [
        ("vtt", b""),
        ("txt", b"a\x00b"),
        ("txt", b"\xff"),
        ("srt", b"nope"),
        ("json", b"{"),
        ("json", b"[]"),
        ("wav", b"not a transcript"),
    ],
)
def test_reader_refuses_unreadable_files(tmp_path, ext, data):
    from quill.core.transcription.document import TranscriptFormatError
    from quill.core.transcription.reader_source import from_file

    path = tmp_path / ("local." + ext)
    path.write_bytes(data)
    with pytest.raises(TranscriptFormatError):
        from_file(path)


def test_handoff_respects_view_but_includes_every_turn_and_caret_and_bookmarks(reading):
    from quill.core.editor_handoff import reader_document

    s = reading
    s.rename("s1", "Dana")
    s.apply_options(replace(s.options, show_speakers=False, timestamps="none"))
    s.filter_to("s1")
    doc, line = reader_document(
        s, s.view.text.index("Last words."), source_app="QUILL Cast", bookmarks=[(3000, "Test")]
    )
    assert doc.splitlines()[line - 1] == "Last words."
    assert "Another speaker." in doc and "Dana" not in doc and "Ben" not in doc
    assert "0:03: Test" in doc and "Sent from QUILL Cast at 2:04" in doc
    assert "### Details" in doc and "### Details (" not in doc


def test_monologue_preserves_sections_before_and_after_merging_voices(tmp_path, monkeypatch):
    from quill.core.transcription.reader_source import from_recording

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    rows = [
        TranscriptCue(0, 3000, "Start", "Sam"),
        TranscriptCue(3000, 4800, "Middle", "Sam"),
        TranscriptCue(5100, 7200, "Final", "Second"),
    ]
    s = from_recording(
        rows,
        title="Book",
        sections=[Section("One", 0), Section("Two", 3000), Section("Three", 5000)],
    )
    assert len(s.view.heading_lines()) == 3
    assert s.doc.next_speaker_change(0) == 2
    s.rename("s2", "Sam", merge="s1")
    assert len(s.view.heading_lines()) == 3 and s.doc.next_speaker_change(0) is None
    assert s.move(s.view.text.index("Middle"), "next_section") == s.view.text.index(
        "Section: Three"
    )
    assert s.export("md").index("### Three") < s.export("md").index("Final")
