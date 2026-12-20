"""Unit tests for quill.core.markdown_extensions (issue #257)."""

from __future__ import annotations

from quill.core.markdown_extensions import (
    apply_nl2br,
    check_heading_structure,
    extract_headings,
    generate_toc,
    insert_toc,
    slugify,
)


class TestSlugify:
    def test_lowercases_and_dashes(self) -> None:
        assert slugify("Hello, World!") == "hello-world"

    def test_empty_falls_back(self) -> None:
        assert slugify("   ") == "section"


class TestExtractHeadings:
    def test_extracts_levels_and_titles(self) -> None:
        text = "# Title\n\nIntro text.\n\n## Section One\n\nMore.\n"
        headings = extract_headings(text)
        assert [(h.level, h.title) for h in headings] == [(1, "Title"), (2, "Section One")]

    def test_duplicate_titles_get_unique_slugs(self) -> None:
        text = "# Intro\n\n## Notes\n\n## Notes\n"
        headings = extract_headings(text)
        assert [h.slug for h in headings] == ["intro", "notes", "notes-2"]

    def test_ignores_non_heading_hashes(self) -> None:
        assert extract_headings("not a # heading because no space\n") == []
        assert extract_headings("#NoSpace\n") == []


class TestCheckHeadingStructure:
    def test_no_headings_is_clean(self) -> None:
        assert check_heading_structure("just text\n") == []

    def test_flags_non_h1_start(self) -> None:
        diagnostics = check_heading_structure("## Section\n")
        assert any("level 2" in d.message for d in diagnostics)

    def test_flags_skipped_level(self) -> None:
        diagnostics = check_heading_structure("# Title\n\n#### Too Deep\n")
        assert any("skipped from 1 to 4" in d.message for d in diagnostics)

    def test_well_formed_document_has_no_warnings(self) -> None:
        text = "# Title\n\n## Section\n\n### Subsection\n"
        assert check_heading_structure(text) == []


class TestGenerateToc:
    def test_empty_when_no_headings(self) -> None:
        assert generate_toc("no headings here\n") == ""

    def test_builds_nested_links(self) -> None:
        text = "# Title\n\n## Section One\n\n## Section Two\n"
        toc = generate_toc(text)
        assert "- [Title](#title)" in toc
        assert "  - [Section One](#section-one)" in toc
        assert "  - [Section Two](#section-two)" in toc


class TestInsertToc:
    def test_replaces_marker(self) -> None:
        text = "# Title\n\n[TOC]\n\n## Section\n"
        updated, count = insert_toc(text)
        assert count == 2
        assert "[TOC]" not in updated
        assert "- [Title](#title)" in updated

    def test_inserts_after_first_heading_when_no_marker(self) -> None:
        text = "# Title\n\nBody text.\n\n## Section\n"
        updated, count = insert_toc(text)
        assert count == 2
        lines = updated.splitlines()
        assert lines[0] == "# Title"
        assert "[Section](#section)" in updated

    def test_no_headings_returns_unchanged(self) -> None:
        text = "just a paragraph\n"
        updated, count = insert_toc(text)
        assert updated == text
        assert count == 0


class TestApplyNl2br:
    def test_preserves_blank_line_paragraphs(self) -> None:
        text = "Paragraph one.\n\nParagraph two."
        assert apply_nl2br(text) == text

    def test_adds_hard_break_within_paragraph(self) -> None:
        text = "Line one\nLine two\n\nNext paragraph"
        result = apply_nl2br(text, "spaces")
        assert "Line one  \nLine two" in result
        assert "Next paragraph" in result
        assert "Next paragraph  " not in result

    def test_skips_code_fences(self) -> None:
        text = "```\nline a\nline b\n```"
        assert apply_nl2br(text) == text

    def test_skips_tilde_fences(self) -> None:
        text = "~~~\nline a\nline b\n~~~"
        assert apply_nl2br(text) == text

    def test_four_backtick_fence_preserves_contents(self) -> None:
        text = "````\nline a\nline b\n````"
        assert apply_nl2br(text) == text

    def test_closing_fence_must_match_opener_character(self) -> None:
        # Tilde opener, backtick closer - the closer is ignored; backticks
        # inside are still treated as code content, and the backticks
        # themselves do not close the tilde fence.
        text = "~~~\n```\nstill inside\n```\n~~~\n"
        result = apply_nl2br(text)
        assert result == text
        assert "still inside" in result

    def test_closing_fence_must_be_at_least_as_long(self) -> None:
        # Three backticks open, three tildes do NOT close (different char);
        # a shorter backtick run also does not close.
        text = "```\nline a\n~~\nstill inside\n```"
        assert apply_nl2br(text) == text


class TestLineEndingsAndHardBreakStyle:
    """#3058: both commands keep the final newline, the line endings and fences."""

    def test_nl2br_keeps_trailing_newline(self) -> None:
        assert apply_nl2br("a\nb\n") == "a\\\nb\n"

    def test_nl2br_keeps_crlf_endings(self) -> None:
        assert apply_nl2br("a\r\nb\r\n") == "a\\\r\nb\r\n"

    def test_nl2br_writes_the_chosen_style(self) -> None:
        assert apply_nl2br("a\nb", "backslash") == "a\\\nb"
        assert apply_nl2br("a\nb", "spaces") == "a  \nb"
        assert apply_nl2br("a\nb", "nonsense") == "a\\\nb"

    def test_nl2br_converts_rather_than_doubles_existing_breaks(self) -> None:
        assert apply_nl2br("a  \nb\\\nc", "backslash") == "a\\\nb\\\nc"
        assert apply_nl2br(apply_nl2br("a\nb\nc")) == apply_nl2br("a\nb\nc")

    def test_nl2br_leaves_headings_lists_tables_and_setext_alone(self) -> None:
        text = (
            "# Heading\nText under it\n\n"
            "- one\n- two\n\n"
            "| a | b |\n|---|---|\n| 1 | 2 |\n\n"
            "Title\n=====\n\n"
            "Lead in\n> quoted\n"
        )
        assert apply_nl2br(text) == text

    def test_nl2br_skips_fence_with_info_string(self) -> None:
        text = "Intro\n```python\nx = 1\ny = 2\n```\nOutro\n"
        assert apply_nl2br(text) == text

    def test_insert_toc_keeps_trailing_newline(self) -> None:
        updated, count = insert_toc("# Title\n\nBody.\n")
        assert count == 1
        assert updated.startswith("# Title\n\n- [Title](#title)\n\n")
        assert updated.endswith("\nBody.\n")

    def test_insert_toc_heading_last_line_without_newline(self) -> None:
        updated, _count = insert_toc("# Title")
        assert updated == "# Title\n\n- [Title](#title)\n"

    def test_insert_toc_marker_keeps_crlf(self) -> None:
        updated, count = insert_toc("# T\r\n\r\n[TOC]\r\n\r\n## S\r\n")
        assert count == 2
        assert updated == "# T\r\n\r\n- [T](#t)\r\n  - [S](#s)\r\n\r\n## S\r\n"
        assert "\n" not in updated.replace("\r\n", "")

    def test_preserve_line_breaks_command_uses_the_setting(self) -> None:
        from types import SimpleNamespace

        from quill.ui.main_frame_power_tools import PowerToolsActionsMixin

        calls: list[tuple[object, str]] = []
        frame = SimpleNamespace(
            settings=SimpleNamespace(markdown_hard_break_style="spaces"),
            _power_tools_transform_selection_or_document=lambda t, s: calls.append((t, s)),
        )
        PowerToolsActionsMixin.toggle_preserve_line_breaks(frame)  # type: ignore[arg-type]
        transform, _status = calls[0]
        assert transform("a\nb\n") == "a  \nb\n"  # type: ignore[operator]

    def test_insert_toc_ignores_marker_in_fence(self) -> None:
        text = "# T\n\n```\n[TOC]\n```\n"
        updated, _count = insert_toc(text)
        assert "```\n[TOC]\n```\n" in updated
        assert updated.endswith("\n")
