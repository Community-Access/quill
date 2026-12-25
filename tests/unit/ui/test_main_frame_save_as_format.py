from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.ui.main_frame import MainFrame


def _frame() -> MainFrame:
    return MainFrame.__new__(MainFrame)


def test_typed_extension_is_honored_over_filter() -> None:
    frame = _frame()
    # User typed .txt but the HTML filter (index 2) was highlighted: keep .txt.
    assert frame._resolve_save_target(Path("notes.txt"), 2) == Path("notes.txt")


def test_missing_extension_uses_text_filter() -> None:
    frame = _frame()
    assert frame._resolve_save_target(Path("notes"), 0) == Path("notes.txt")


def test_missing_extension_uses_markdown_filter() -> None:
    frame = _frame()
    assert frame._resolve_save_target(Path("notes"), 1) == Path("notes.md")


def test_missing_extension_uses_html_filter() -> None:
    frame = _frame()
    assert frame._resolve_save_target(Path("notes"), 2) == Path("notes.html")


def test_missing_extension_uses_rtf_filter() -> None:
    frame = _frame()
    assert frame._resolve_save_target(Path("notes"), 3) == Path("notes.rtf")


def test_missing_extension_uses_word_filter() -> None:
    frame = _frame()
    assert frame._resolve_save_target(Path("notes"), 4) == Path("notes.docx")


def test_all_files_filter_defaults_to_markdown() -> None:
    frame = _frame()
    # "All files" is now filter index 5 (after Word at 4); unknown indices fall
    # back to Markdown.
    assert frame._resolve_save_target(Path("notes"), 5) == Path("notes.md")
    assert frame._resolve_save_target(Path("notes"), -1) == Path("notes.md")


def test_no_double_extension_created() -> None:
    frame = _frame()
    result = frame._resolve_save_target(Path("report.txt"), 2)
    assert result.suffix == ".txt"
    assert str(result).count(".") == 1


def test_default_file_dialog_folder_uses_the_user_setting(tmp_path: Path) -> None:
    folder = tmp_path / "writing"
    folder.mkdir()
    frame = _frame()
    frame._last_file_dir = ""
    frame.settings = SimpleNamespace(startup_folder=str(folder))
    frame._wx = SimpleNamespace(
        StandardPaths=SimpleNamespace(
            Get=lambda: SimpleNamespace(GetDocumentsDir=lambda: str(tmp_path))
        )
    )

    assert MainFrame._file_dialog_default_dir(frame) == str(folder)


# --------------------------------------------------------------------------- #
# source contract: save wiring
# --------------------------------------------------------------------------- #
_UI_DIR = Path(__file__).resolve().parents[3] / "quill" / "ui"
_SOURCE = (_UI_DIR / "main_frame.py").read_text(encoding="utf-8")


def test_surface_sync_machinery_stays_retired() -> None:
    # The post-Save-As surface reload sync retired with the Rich text lens
    # (One Editor, Every Format): retargeting is now the Document Format
    # switcher's explicit job. Pin the absence so it does not creep back.
    assert "_maybe_reload_surface_after_save_as" not in _SOURCE
    assert "_resolve_surface_sync" not in _SOURCE
    assert "save_as_surface_sync" not in _SOURCE


def test_save_file_redirects_when_format_retargeted() -> None:
    # The Document Format switcher retargets the file type; Save must propose
    # the renamed path through Save As, never silently rewrite in place.
    start = _SOURCE.index("def save_file(")
    body = _SOURCE[start : _SOURCE.index("\n    def ", start + 1)]
    assert "_pending_format_redirect" in body


def test_export_route_for_suffix() -> None:
    # Pandoc-capable targets get routed to File > Export; the rest are refused.
    assert MainFrame._export_route_for_suffix(".pdf") == "pdf"
    assert MainFrame._export_route_for_suffix(".ODT") == "odt"
    assert MainFrame._export_route_for_suffix(".epub") == "epub"
    assert MainFrame._export_route_for_suffix(".xlsx") is None
    assert MainFrame._export_route_for_suffix(".docx") is None


def test_save_file_guards_export_only_originals() -> None:
    # Ctrl-S on an opened PDF/EPUB/spreadsheet must never write text over the
    # binary original; it explains and routes to Save As instead.
    start = _SOURCE.index("def save_file(")
    body = _SOURCE[start : _SOURCE.index("\n    def ", start + 1)]
    assert "EXPORT_ONLY_SUFFIXES" in body
    assert "self.save_file_as()" in body


def test_save_file_as_offers_export_for_export_only_suffixes() -> None:
    start = _SOURCE.index("def save_file_as(")
    body = _SOURCE[start : _SOURCE.index("\n    def ", start + 1)]
    assert "EXPORT_ONLY_SUFFIXES" in body
    assert "_export_route_for_suffix" in body
    assert "self.export_document(" in body


def test_save_file_as_reports_write_failures() -> None:
    # A failed conversion/write must not crash or claim success. The wording
    # lives in _report_save_failure since #1390, which is also what gives
    # ENOSPC and read-only their own sentence.
    start = _SOURCE.index("def save_file_as(")
    body = _SOURCE[start : _SOURCE.index("\n    def ", start + 1)]
    assert "except OSError" in body
    assert "_report_save_failure(" in body
    helper = (_UI_DIR / "main_frame_write_safety.py").read_text(encoding="utf-8")
    assert "save_failure_sentence" in helper  # shared with QUILL Lite since FUX-16
    from quill.core.command_failure import save_failure_sentence

    assert "The disk is full" in save_failure_sentence("a.md", OSError(28, "No space"))


def test_save_file_as_announces_format_conversion() -> None:
    # After a converting Save As (.docx/.rtf/HTML) the screen reader hears what
    # actually happened: the file is Word/RTF/HTML on disk, but the editor still
    # holds QUILL text and each save re-converts.
    start = _SOURCE.index("def save_file_as(")
    body = _SOURCE[start : _SOURCE.index("\n    def ", start + 1)]
    assert "_announce_save_as_conversion(target)" in body


def test_announce_save_as_conversion_wording() -> None:
    spoken: list[str] = []
    frame = _frame()
    frame._announce = spoken.append  # type: ignore[method-assign]
    frame._announce_save_as_conversion(Path("report.docx"))
    assert spoken == [
        "Saved as report.docx, Word format. You are still editing QUILL text; "
        "each save converts it to Word."
    ]
    spoken.clear()
    # The folder too, when there is one (FUX-04): a picked folder is not obvious later.
    frame._announce_save_as_conversion(Path("Documents") / "report.rtf")
    assert spoken == [
        "Saved as report.rtf in Documents, rich text format. You are still editing QUILL "
        "text; each save converts it to rich text."
    ]
    spoken.clear()
    # Non-converting formats stay quiet: the status line already covers them.
    frame._announce_save_as_conversion(Path("notes.md"))
    frame._announce_save_as_conversion(Path("notes.txt"))
    assert spoken == []


def test_save_as_plain_text_uses_the_default_document_folder() -> None:
    start = _SOURCE.index("def save_as_plain_text(")
    body = _SOURCE[start : _SOURCE.index("\n    def ", start + 1)]
    assert "defaultDir=self._file_dialog_default_dir()" in body


def test_export_document_preserves_editor_line_breaks(monkeypatch) -> None:
    # The editor is line-oriented: one editor line is one paragraph. Bare "gfm"
    # treats a single newline as a soft wrap, which joined all of a user's lines
    # into one long paragraph in every Pandoc export (Caroline's report). Since
    # #4706 row 1 the conversion runs off the UI thread in
    # PandocRoutesMixin._start_pandoc_export, so the call is checked there.
    import contextlib

    from quill.io import export as export_module
    from quill.io import pandoc
    from quill.ui import main_frame_pandoc_routes as routes

    calls: list[dict[str, object]] = []

    def fake_convert(source, target, *, from_format, to_format):
        calls.append({"source": source, "target": target, "from": from_format, "to": to_format})

    @contextlib.contextmanager
    def fake_input(document):
        yield Path("buffer.md")

    def run_now(host, name, work, done, failed):
        done(work())

    monkeypatch.setattr(pandoc, "convert_file_with_pandoc", fake_convert)
    monkeypatch.setattr(export_module, "pandoc_export_input", fake_input)
    monkeypatch.setattr(routes, "run_off_ui_thread", run_now)

    class _Host(routes.PandocRoutesMixin):
        document = object()

        def __init__(self) -> None:
            self.status: list[str] = []
            self.finished: list[tuple[Path, str]] = []

        def _set_status(self, text: str) -> None:
            self.status.append(text)

        def _pandoc_export_finished(self, target: Path, format_name: str) -> None:
            self.finished.append((target, format_name))

    host = _Host()
    host._start_pandoc_export(Path("out.docx"), "docx")
    assert calls == [
        {
            "source": Path("buffer.md"),
            "target": Path("out.docx"),
            "from": "gfm+hard_line_breaks",
            "to": "docx",
        }
    ]
    assert host.finished == [(Path("out.docx"), "docx")]


def test_reload_in_place_reads_before_closing() -> None:
    start = _SOURCE.index("def _reload_in_place(")
    body = _SOURCE[start : _SOURCE.index("\n    def ", start + 1)]
    # The file must be read before the current tab is deleted so a read failure
    # leaves the live document intact.
    read_at = body.index("read_open_document(")
    delete_at = body.index("DeletePage(")
    assert read_at < delete_at


# --------------------------------------------------------------------------- #
# which type row an untitled document opens on
# --------------------------------------------------------------------------- #


class _Tab:
    def __init__(self, kind: str | None) -> None:
        self._language_profile_pinned = kind is not None
        self._language_profile = type("_Profile", (), {"markup_kind": kind})()


def _frame_with(kind: str | None, setting: str = "markdown") -> MainFrame:
    frame = _frame()
    # _current_tab is a property over _active_tab(), so the tab goes in there.
    frame._active_tab = lambda: _Tab(kind)  # type: ignore[assignment,method-assign]
    frame.settings = type("_Settings", (), {"default_new_document_format": setting})()
    return frame


def test_new_document_opens_on_the_format_setting() -> None:
    assert _frame_with(None, "markdown")._save_filter_index_for_new_document() == 1
    assert _frame_with(None, "text")._save_filter_index_for_new_document() == 0
    assert _frame_with(None, "html")._save_filter_index_for_new_document() == 2


def test_a_pinned_markup_kind_outranks_the_setting() -> None:
    """Somebody who has said "this is HTML" has said it; the setting is only
    what to do when nobody has. wx appends the selected row's extension to a
    name typed without one, so this row decides the file's name."""
    assert _frame_with("html", "markdown")._save_filter_index_for_new_document() == 2
    assert _frame_with("plain", "markdown")._save_filter_index_for_new_document() == 0
    assert _frame_with("markdown", "text")._save_filter_index_for_new_document() == 1
