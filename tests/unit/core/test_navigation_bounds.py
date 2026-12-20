"""Measure work at the common editor commands without timing a particular PC."""

from unittest.mock import patch

from quill.core import line_ops, list_style, navigation


class _Document(str):
    splits = 0
    reads = 0

    def __iter__(self):
        raise AssertionError("walking every character")

    def __getitem__(self, index):
        if isinstance(index, int):
            self.reads += 1
        return super().__getitem__(index)

    def split(self, *args, **kwargs):
        self.splits += 1
        return super().split(*args, **kwargs)


def test_remove_list_reads_only_the_local_block():
    prefix = "unrelated\n" * 10000
    doc = _Document(prefix + "- one\n\n- two\nplain\n- other")
    start = len(prefix)
    assert list_style.strip_list_block(doc, start, start) == (start, start + 12, "one\n\ntwo", 2)
    assert list_style.list_block_span(doc, start + 12, start) == (start, start + 12)


def test_line_location_skips_over_long_content():
    doc = _Document("x" * 50000 + "\nend")
    assert line_ops._line_start(doc, 1) == 50001
    assert doc.reads < 10
    assert line_ops.move_lines_up(doc, 50001, len(doc))[0].startswith("end\n")


def test_real_page_status_and_page_jump_do_not_walk_characters():
    doc = _Document("a" * 50000 + "\f\fend")
    assert navigation.page_position(doc, 50001) == (2, 3)
    starts = navigation.page_starts(doc)
    starts.clear()
    assert navigation.page_start_for_number(doc, 3) == 50002
    assert navigation.page_position(doc + "\f", 50004) == (3, 4)


def test_estimated_page_lookup_scans_words_once_per_command():
    with patch.object(navigation, "_word_starts", wraps=navigation._word_starts) as scan:
        assert navigation.estimate_page_for_position("one two three four", 9, 2) == 2
        assert scan.call_count == 1
        scan.reset_mock()
        assert navigation.estimate_page_start_for_number("one two three four", 2, 2) == 8
        assert scan.call_count <= 1


def test_heading_steps_reuse_offsets_until_the_text_or_format_changes():
    doc = _Document("# First\nbody\n# Last")
    assert navigation.next_heading_start(doc, 0, "markdown") == 13
    assert navigation.previous_heading_start(doc, 14, "markdown") == 13
    assert doc.splits <= 1
    assert navigation.next_heading_start(doc, 0, "html") is None
    assert navigation.next_heading_start(doc.replace("body", "x"), 0, "markdown") == 10
