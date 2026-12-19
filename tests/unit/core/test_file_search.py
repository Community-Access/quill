from __future__ import annotations

from pathlib import Path

from quill.core.file_search import (
    render_replace_preview,
    render_replace_report,
    render_search_report,
    replace_files,
    search_files,
)
from quill.core.search import SearchOptions


def test_search_files_finds_matches_by_pattern(tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    (root / "a.txt").write_text("alpha\nbeta alpha\n", encoding="utf-8")
    (root / "b.md").write_text("gamma\n", encoding="utf-8")

    report = search_files(root, "*.txt", "alpha", SearchOptions())

    assert report.scanned_files == 1
    assert report.total_matches == 2
    assert len(report.entries) == 1
    assert report.entries[0].path.name == "a.txt"
    assert "Line 2" in render_search_report(report, "context")


def test_replace_files_updates_content(tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    path = root / "a.txt"
    path.write_text("alpha beta alpha\n", encoding="utf-8")

    report = replace_files(root, "*.txt", "alpha", "omega", SearchOptions())

    assert report.total_replacements == 2
    assert path.read_text(encoding="utf-8") == "omega beta omega\n"
    assert "omega" in render_replace_report(report)


def test_replace_preview_includes_changed_files(tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    (root / "a.txt").write_text("alpha\n", encoding="utf-8")

    search_report = search_files(root, "*.txt", "alpha", SearchOptions())
    preview = render_replace_preview(search_report, "omega")

    assert "Replace Across Files Preview" in preview
    assert "a.txt" in preview


def test_search_groups_many_matches_to_correct_lines_without_quadratic_scan(
    tmp_path: Path,
) -> None:
    # PERF-14: a file with many lines and one match per line must map every match
    # to the right line number via the binary-search lookup, not a per-match scan.
    root = tmp_path / "big"
    root.mkdir()
    line_count = 5000
    content = "".join(f"needle line {index}\n" for index in range(line_count))
    (root / "big.txt").write_text(content, encoding="utf-8")

    report = search_files(root, "*.txt", "needle", SearchOptions())

    assert report.total_matches == line_count
    entry = report.entries[0]
    assert len(entry.lines) == line_count
    assert entry.lines[0].line_number == 1
    assert entry.lines[-1].line_number == line_count
    assert all(line.match_count == 1 for line in entry.lines)


def test_search_and_replace_skip_files_that_are_not_text(tmp_path: Path) -> None:
    root = tmp_path / "mixed"
    root.mkdir()
    (root / "a.txt").write_text("needle here\n", encoding="utf-8")
    (root / "b.bin").write_bytes(b"\xff\xfe\x00needle\x80")
    (root / "c.txt").write_text("another needle\n", encoding="utf-8")

    report = search_files(root, "*", "needle", SearchOptions())
    assert {e.path.name for e in report.entries} == {"a.txt", "c.txt"}

    replaced = replace_files(root, "*", "needle", "pin", SearchOptions())
    assert {e.path.name for e in replaced.entries} == {"a.txt", "c.txt"}
    assert (root / "a.txt").read_text(encoding="utf-8") == "pin here\n"
    assert (root / "b.bin").read_bytes() == b"\xff\xfe\x00needle\x80"


# --- #4694 row 11 -----------------------------------------------------------------


def test_replace_reports_a_file_it_could_not_write_and_keeps_going(
    tmp_path: Path, monkeypatch
) -> None:
    import quill.core.file_search as file_search

    for name in ("a.txt", "b.txt", "c.txt"):
        (tmp_path / name).write_text("needle\n", encoding="utf-8")
    real_write = file_search.write_text_atomic

    def locked_b(path, text, **kwargs):  # noqa: ANN001, ANN003, ANN202
        if Path(path).name == "b.txt":
            raise PermissionError(13, "Access is denied")
        return real_write(path, text, **kwargs)

    monkeypatch.setattr(file_search, "write_text_atomic", locked_b)
    report = replace_files(tmp_path, "*.txt", "needle", "pin", SearchOptions())

    assert {e.path.name for e in report.entries} == {"a.txt", "c.txt"}
    assert [(p.name, why) for p, why in report.failures] == [("b.txt", "Access is denied")]
    assert (tmp_path / "c.txt").read_text(encoding="utf-8") == "pin\n"  # after the failure
    rendered = render_replace_report(report)
    assert "Files not changed (could not be written): 1" in rendered
    assert "b.txt: not changed, Access is denied" in rendered


def test_replace_keeps_each_lines_own_ending_in_a_mixed_file(tmp_path: Path) -> None:
    target = tmp_path / "mixed.txt"
    target.write_bytes(b"one needle\r\ntwo\nthree\r\n")
    replace_files(tmp_path, "*.txt", "needle", "pin", SearchOptions())
    assert target.read_bytes() == b"one pin\r\ntwo\nthree\r\n"


def test_replace_still_keeps_a_single_style_file_in_its_style(tmp_path: Path) -> None:
    target = tmp_path / "crlf.txt"
    target.write_bytes(b"one needle\r\ntwo\r\n")
    replace_files(tmp_path, "*.txt", "needle", "pin", SearchOptions())
    assert target.read_bytes() == b"one pin\r\ntwo\r\n"


def test_search_skips_binary_and_oversized_files(tmp_path: Path, monkeypatch) -> None:
    import quill.core.file_search as file_search

    (tmp_path / "nul.dat").write_bytes(b"needle\x00\x00")  # valid UTF-8, still binary
    (tmp_path / "big.txt").write_text("needle " * 20, encoding="utf-8")
    (tmp_path / "ok.txt").write_text("needle", encoding="utf-8")
    monkeypatch.setattr(file_search, "MAX_SEARCH_FILE_BYTES", 64)
    report = search_files(tmp_path, "*", "needle", SearchOptions())
    assert {e.path.name for e in report.entries} == {"ok.txt"}
    replaced = replace_files(tmp_path, "*", "needle", "pin", SearchOptions())
    assert {e.path.name for e in replaced.entries} == {"ok.txt"}
    assert (tmp_path / "nul.dat").read_bytes() == b"needle\x00\x00"
