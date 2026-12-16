"""Markdown and plain-text rendering: golden files, every option, edge cases.

Regenerate the golden files after a deliberate change with
``QUILL_REGEN_TRANSCRIPT_GOLDEN=1 pytest tests/unit/core/transcription`` and
read the diff before committing it.
"""

from __future__ import annotations

import os
from dataclasses import replace

import pytest
from transcription_fixture import CUES, GOLDEN, META, sample

from quill.core.markdown_extensions import TOC_MARKER
from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.transcription import (
    PRESETS,
    Section,
    TranscriptDocument,
    TranscriptExtras,
    TranscriptMeta,
    TranscriptRenderOptions,
    from_cues,
    from_legacy_detail,
    from_paragraphs,
    render,
)
from quill.core.transcription.export import normalise_format
from quill.core.transcription.render_common import duration_words, recorded_date
from quill.core.transcription.render_markdown import render_markdown
from quill.core.transcription.render_text import render_text
from quill.core.windows_dictation.file_transcribe import Paragraph as FileParagraph

_REGEN = os.environ.get("QUILL_REGEN_TRANSCRIPT_GOLDEN") == "1"


def _golden(name: str, produced: str) -> None:
    path = GOLDEN / name
    data = produced.encode("utf-8")
    if _REGEN:
        GOLDEN.mkdir(exist_ok=True)
        path.write_bytes(data)
    assert path.read_bytes() == data, f"{name} differs from its golden file"


# -- golden files -----------------------------------------------------------


@pytest.mark.parametrize("name", list(PRESETS))
def test_markdown_golden(name: str) -> None:
    _golden(f"{name}.md", render(sample(), "md", PRESETS[name]))


@pytest.mark.parametrize("name", list(PRESETS))
def test_text_golden(name: str) -> None:
    _golden(f"{name}.txt", render(sample(), "txt", PRESETS[name]))


def test_default_render_is_the_reading_golden() -> None:
    assert render(sample(), "md") == (GOLDEN / "reading.md").read_text(encoding="utf-8")
    assert render_text(sample()).encode("utf-8") == (GOLDEN / "reading.txt").read_bytes()


@pytest.mark.parametrize("name", [None, *PRESETS])
def test_standalone_export_goldens(name: str | None) -> None:
    from bs4 import BeautifulSoup

    from tests.docx_checks import assert_accessible_docx

    options = PRESETS[name] if name else None
    doc = sample()
    html = render(doc, ".htm", options)
    assert isinstance(html, str)
    _golden(f"{name or 'reading'}.html", html)
    page = BeautifulSoup(html, "html.parser")
    assert page.html["lang"] == META.language
    assert len(page.select("main")) == len(page.select("h1")) == 1
    assert page.select_one("h1").get_text() == META.title
    assert not page.select("script, h3, h4, h5, h6")
    assert len(page.select("p.continued")) == sum(len(t.paragraphs) - 1 for t in doc.turns)
    assert all(p.get_text(strip=True) for p in page.select("p"))
    assert [
        h.get("id") for h in page.select("section > h2[id^=s]") if h.get("id", "")[1:].isdigit()
    ] == ["s1", "s2", "s3"]

    built = assert_accessible_docx(
        render(doc, "word", options), title=META.title, language=META.language
    )
    snapshot = "\n".join(f"{p.style.name}: {p.text}" for p in built.paragraphs) + "\n"
    _golden(f"{name or 'reading'}.docx.txt", snapshot)
    speaker_runs = [r for p in built.paragraphs for r in p.runs if r.style.name == "Speaker"]
    assert bool(speaker_runs) == (
        (options or PRESETS["reading"]).label_style == "bold"
        and (options or PRESETS["reading"]).show_speakers
    )


def test_linked_contents_and_times() -> None:
    from bs4 import BeautifulSoup
    from docx.oxml.ns import qn

    from tests.docx_checks import assert_accessible_docx

    doc = sample()
    doc = replace(doc, sections=(*doc.sections, Section("Welcome", 3_000_000)))
    page = BeautifulSoup(render(doc, "html"), "html.parser")
    links = page.select('nav[aria-label="Contents"] a')
    assert len(links) == 4
    assert all(page.select_one(link["href"]) for link in links)
    assert page.select_one('time[datetime="PT3M42S"]').get_text() == "3:42"
    built = assert_accessible_docx(render(doc, "docx"))
    assert built.element.xpath("//w:instrText")[0].text.strip() == r'TOC \o "2-2" \h \z \u \n'
    entries = ["".join(h.itertext()) for h in built.element.xpath("//w:hyperlink/w:r/w:t")]
    assert entries == [p.text for p in built.paragraphs if p.style.name == "Heading 2"]
    instruction = built.element.xpath("//w:instrText")[0].text.strip()
    _golden("contents.docx.txt", "\n".join([instruction, *entries]) + "\n")
    assert [h.get(qn("w:anchor")) for h in built.element.xpath("//w:hyperlink")] == [
        b.get(qn("w:name")) for b in built.element.xpath("//w:bookmarkStart")
    ]


# -- the C.5.3 Markdown shape -------------------------------------------------


def test_markdown_shape() -> None:
    md = render_markdown(sample())
    lines = md.split("\n")
    assert lines[0] == "# Episode 212: Screen Readers at Work"
    assert lines[2] == ("*The Accessible Desk* · 58 minutes · recorded 2026-12-10 · English")
    assert (
        lines[4] == "> This transcript was made automatically from the audio, so expect mistakes."
    )
    assert "## Speakers\n\n- Dana Lee, host\n- Sam Ortiz, guest\n- Speaker 3\n" in md
    assert md.index("## Summary") < md.index("## Transcript") < md.index("### Welcome (0:00)")
    assert "### Long documents (3:42)" in md
    assert "**Dana Lee:** Welcome back" in md
    # The continuation carries no label.
    assert "\n\nThe second thing is paragraphs.\n\n" in md
    assert md.endswith("\n") and not md.endswith("\n\n")
    assert "\r" not in md


def test_markdown_back_channel_is_folded_out_of_clean_text() -> None:
    assert "Mm-hmm" not in render_markdown(sample())


def test_markdown_contents_marker_at_four_sections_only() -> None:
    doc = sample()
    assert TOC_MARKER not in render_markdown(doc)
    four = replace(doc, sections=(*doc.sections, Section("Goodbye", 3_000_000)))
    md = render_markdown(four)
    assert f"## Contents\n\n{TOC_MARKER}\n\n## Transcript" in md
    assert TOC_MARKER not in render_markdown(four, TranscriptRenderOptions(contents="never"))
    assert TOC_MARKER in render_markdown(doc, TranscriptRenderOptions(contents="always"))


def test_markdown_per_turn_times_come_after_the_name() -> None:
    md = render_markdown(sample(), TranscriptRenderOptions(timestamps="turn"))
    assert "**Sam Ortiz** (4:10): Headings, every time." in md
    assert "\n\nThe second thing is paragraphs.\n" in md  # continuation: no time per turn


def test_markdown_per_paragraph_times() -> None:
    md = render_markdown(sample(), TranscriptRenderOptions(timestamps="paragraph"))
    assert "**Sam Ortiz** (4:10): Headings" in md
    assert "\n\n(4:38) The second thing is paragraphs.\n" in md


def test_markdown_plain_labels() -> None:
    md = render_markdown(sample(), TranscriptRenderOptions(label_style="plain"))
    assert "\nDana Lee: Welcome back" in md
    assert "**" not in md
    md = render_markdown(sample(), TranscriptRenderOptions(label_style="plain", timestamps="turn"))
    assert "\nSam Ortiz (4:10): Headings" in md


def test_markdown_repeat_speaker_on_continuation() -> None:
    md = render_markdown(sample(), TranscriptRenderOptions(repeat_speaker_on_continuation=True))
    assert "**Sam Ortiz:** The second thing is paragraphs." in md


def test_markdown_show_speakers_off_writes_no_labels_at_all() -> None:
    md = render_markdown(sample(), TranscriptRenderOptions(show_speakers=False))
    for name in ("Dana Lee:", "Sam Ortiz:", "Speaker 3", "## Speakers"):
        assert name not in md
    assert "\nWelcome back to The Accessible Desk." in md


def test_markdown_speakers_off_with_times() -> None:
    md = render_markdown(sample(), from_legacy_detail("timestamps"))
    assert "\n(4:10) Headings, every time." in md
    assert "Sam Ortiz:" not in md and "**" not in md


def test_markdown_timestamps_none_drops_heading_times() -> None:
    md = render_markdown(sample(), TranscriptRenderOptions(timestamps="none"))
    assert "### Long documents\n" in md
    assert "(3:42)" not in md


def test_markdown_interval_timestamps() -> None:
    options = TranscriptRenderOptions(timestamps="interval", interval_minutes=1)
    md = render_markdown(sample(), options)
    assert "**Dana Lee** (0:00): Welcome back" in md
    assert "**Sam Ortiz:** Thanks, Dana." in md  # same minute: no new stamp
    assert "**Dana Lee** (3:42): Let's start" in md
    assert "**Sam Ortiz** (4:10): Headings" in md
    assert "\n\nThe second thing is paragraphs.\n" in md  # 4:38: still minute 4
    assert "**Speaker 3:** Can I jump in there?" in md  # 4:51: still minute 4


def test_markdown_summary_bottom_and_off() -> None:
    bottom = render_markdown(sample(), TranscriptRenderOptions(summary="bottom"))
    assert bottom.index("## Transcript") < bottom.index("## Summary") < bottom.index("## Actions")
    off = render_markdown(sample(), TranscriptRenderOptions(summary="off"))
    assert "## Summary" not in off
    assert "## Actions" in off  # actions stay, at the top


def test_markdown_actions_highlights_keywords() -> None:
    doc = replace(
        sample(),
        extras=TranscriptExtras(
            actions=("Do a thing.",), highlights=("A moment.",), keywords=("NVDA", "JAWS")
        ),
    )
    md = render_markdown(doc)
    assert "## Actions\n\n- Do a thing.\n" in md
    assert "## Highlights" not in md and "## Keywords" not in md
    full = render_markdown(
        doc, TranscriptRenderOptions(actions=False, highlights=True, keywords=True)
    )
    assert "## Actions" not in full
    assert "## Highlights\n\n- A moment.\n" in full
    assert "## Keywords\n\nNVDA, JAWS\n" in full


def test_markdown_full_verbatim_writes_folded_back_channels() -> None:
    md = render_markdown(sample(), TranscriptRenderOptions(verbatim="full"))
    assert "H takes you through. [Dana Lee: Mm-hmm.]" in md
    hidden = render_markdown(
        sample(), TranscriptRenderOptions(verbatim="full", show_speakers=False)
    )
    assert "H takes you through. [Mm-hmm.]" in hidden


def test_markdown_escapes_text_that_would_become_markup() -> None:
    doc = from_cues([TranscriptCue(0, 1, "# not a heading"), TranscriptCue(9000, 9001, "x", "A")])
    md = render_markdown(doc)
    assert "\n\\# not a heading\n" in md


def test_markdown_not_automatic_has_no_notice() -> None:
    doc = replace(sample(), meta=replace(META, automatic=False))
    assert "made automatically" not in render_markdown(doc)


# -- the C.5.5 plain-text shape ------------------------------------------------


def test_text_shape() -> None:
    txt = render_text(sample())
    lines = txt.split("\r\n")
    assert lines[:4] == [
        "Episode 212: Screen Readers at Work",
        "The Accessible Desk, 58 minutes, recorded 2026-12-10.",
        "This transcript was made automatically from the audio, so expect mistakes.",
        "",
    ]
    assert "Section: Long documents, 3:42" in lines
    assert (
        "Sam Ortiz: Headings, every time. If the author used real headings, H takes you through."
        in lines
    )
    assert "  The second thing is paragraphs." in lines
    assert txt.endswith("\r\n") and "\n" not in txt.replace("\r\n", "")
    for marker in ("#", "**", "> "):
        assert marker not in txt


def test_text_blank_lines_only_before_sections() -> None:
    lines = render_text(sample()).split("\r\n")[:-1]
    for index, line in enumerate(lines):
        if line == "":
            assert lines[index + 1].startswith("Section: ")


def test_text_contents_is_a_list_with_times() -> None:
    doc = sample()
    four = replace(doc, sections=(*doc.sections, Section("Goodbye", 3_000_000)))
    txt = render_text(four)
    assert "Section: Contents\r\nWelcome, 0:00\r\nLong documents, 3:42\r\n" in txt
    plain = render_text(four, TranscriptRenderOptions(timestamps="none"))
    assert "Section: Contents\r\nWelcome\r\nLong documents\r\n" in plain
    assert "Section: Long documents\r\n" in plain


def test_text_per_turn_times_and_speakers_off() -> None:
    txt = render_text(sample(), from_legacy_detail("both"))
    assert "\r\nSam Ortiz (4:10): Headings" in txt
    off = render_text(sample(), from_legacy_detail("timestamps"))
    assert "\r\n(4:10) Headings" in off
    assert "Section: Speakers" not in off


def test_text_ignores_bold_label_style() -> None:
    assert render_text(sample(), TranscriptRenderOptions(label_style="bold")) == render_text(
        sample(), TranscriptRenderOptions(label_style="plain")
    )


def test_text_summary_bottom() -> None:
    txt = render_text(sample(), TranscriptRenderOptions(summary="bottom"))
    assert txt.index("Section: Listener questions") < txt.index("Section: Summary")


# -- edge cases -------------------------------------------------------------


def test_empty_transcript() -> None:
    doc = TranscriptDocument()
    assert render(doc, "md") == "# Transcript\n\n## Transcript\n\nNothing was transcribed.\n"
    assert (
        render(doc, "txt")
        == "Transcript\r\n\r\nSection: Transcript\r\nNothing was transcribed.\r\n"
    )


def test_one_speaker_no_sections_no_speaker_list() -> None:
    doc = from_cues(
        [TranscriptCue(0, 1000, "Just me talking.", "Solo")], TranscriptMeta(title="Solo")
    )
    md = render(doc, "md")
    assert "## Speakers" not in md
    assert md.endswith("## Transcript\n\n**Solo:** Just me talking.\n")
    assert render(doc, "txt").endswith("\r\n\r\nSection: Transcript\r\nSolo: Just me talking.\r\n")


def test_unknown_speaker_renders_without_a_label() -> None:
    doc = from_paragraphs([FileParagraph(0.0, "First."), FileParagraph(5.0, "Second.")])
    assert render(doc, "md").endswith("## Transcript\n\nFirst.\n\nSecond.\n")
    assert render(doc, "txt").endswith("Section: Transcript\r\nFirst.\r\nSecond.\r\n")
    timed = render(doc, "txt", TranscriptRenderOptions(timestamps="turn"))
    assert timed.endswith("(0:00) First.\r\n(0:05) Second.\r\n")


def test_unknown_duration_and_no_meta() -> None:
    doc = from_cues(CUES)
    md = render(doc, "md")
    assert md.startswith("# Transcript\n\n## Speakers")
    assert render(doc, "txt").startswith("Transcript\r\n\r\nSection: Speakers")


def test_turns_before_the_first_section() -> None:
    doc = from_cues(CUES, sections=[Section("Late start", 222_000)])
    md = render(doc, "md")
    head, tail = md.split("### Late start (3:42)")
    assert "Welcome back" in head and "Let's start" in tail
    txt = render(doc, "txt")
    assert txt.index("Section: Transcript") < txt.index("Section: Late start, 3:42")


def test_hours_appear_only_when_needed() -> None:
    doc = from_cues(
        [TranscriptCue(0, 1, "Start.", "A"), TranscriptCue(3_723_000, 3_724_000, "Late.", "B")],
        sections=[Section("Late", 3_723_000)],
    )
    assert "### Late (1:02:03)" in render(doc, "md")


def test_duration_words() -> None:
    assert duration_words(None) == ""
    assert duration_words(0) == ""
    assert duration_words(45_000) == "45 seconds"
    assert duration_words(58 * 60_000) == "58 minutes"
    assert duration_words(60 * 60_000) == "1 hour"
    assert duration_words(65 * 60_000) == "1 hour 5 minutes"
    assert duration_words(60_000) == "1 minute"


def test_recorded_date() -> None:
    assert recorded_date("2026-12-10T09:30:00Z") == "2026-12-10"
    assert recorded_date("last Tuesday") == "last Tuesday"


# -- the export entry point -------------------------------------------------


@pytest.mark.parametrize("fmt", ["md", "Markdown", ".md"])
def test_render_markdown_aliases(fmt: str) -> None:
    assert render(sample(), fmt) == render_markdown(sample())


@pytest.mark.parametrize("fmt", ["txt", "text", ".TXT"])
def test_render_text_aliases(fmt: str) -> None:
    assert render(sample(), fmt) == render_text(sample())


def test_unknown_format() -> None:
    with pytest.raises(ValueError):
        normalise_format("pdf")
