from __future__ import annotations

from quill.ui.main_frame_story_studio import StoryStudioMixin, offset_to_line


def test_offset_at_start_is_line_one() -> None:
    assert offset_to_line("# Title\n\nBody\n", 0) == 1


def test_offset_counts_preceding_newlines() -> None:
    text = "# Part\n\n## Chapter\n\n### Scene\n"
    assert offset_to_line(text, text.index("## Chapter")) == 3
    assert offset_to_line(text, text.index("### Scene")) == 5


def test_negative_or_zero_offset_clamps_to_line_one() -> None:
    assert offset_to_line("abc", -5) == 1


def test_offset_past_end_clamps_to_last_line() -> None:
    assert offset_to_line("a\nb\nc", 999) == 3


def test_story_element_write_is_atomic_and_reports_success(tmp_path) -> None:
    path = tmp_path / "elena.md"
    path.write_text("---\nname: Elena\n---\nOld body", encoding="utf-8")
    statuses: list[str] = []
    owner = type("Owner", (), {"_set_status": lambda self, text: statuses.append(text)})()

    saved = StoryStudioMixin._write_story_element(owner, path, {"name": "Elena"}, "New body")

    assert saved is True
    assert path.read_text(encoding="utf-8").endswith("New body")
    assert statuses == []


def test_story_element_write_failure_preserves_original(tmp_path, monkeypatch) -> None:
    path = tmp_path / "elena.md"
    original = "---\nname: Elena\n---\nOld body"
    path.write_text(original, encoding="utf-8")
    statuses: list[str] = []
    owner = type("Owner", (), {"_set_status": lambda self, text: statuses.append(text)})()

    def fail_replace(source, destination):
        raise OSError("replace failed")

    monkeypatch.setattr("quill.core.atomic_io.os.replace", fail_replace)
    saved = StoryStudioMixin._write_story_element(owner, path, {"name": "Elena"}, "New body")

    assert saved is False
    assert path.read_text(encoding="utf-8") == original
    assert statuses and statuses[0].startswith("Could not save details:")
