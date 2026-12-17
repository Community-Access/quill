"""Convert File engine choice: applicability policy and dialog/source contracts."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.ui.main_frame import MainFrame

_ROOT = Path(__file__).resolve().parents[3]
# Convert File moved to its own mixin under F-08 (2026-10-03).
_FRAME_SOURCE = (_ROOT / "quill" / "ui" / "main_frame_convert_file.py").read_text(encoding="utf-8")
_DIALOG_SOURCE = (_ROOT / "quill" / "ui" / "convert_file_dialog.py").read_text(encoding="utf-8")


def _request(source: str, token: str) -> SimpleNamespace:
    return SimpleNamespace(source_path=Path(source), output_token=token)


def test_markitdown_applies_to_office_and_pdf_into_markdown() -> None:
    assert MainFrame._markitdown_convert_applies(_request("a.docx", "gfm"))
    assert MainFrame._markitdown_convert_applies(_request("a.pptx", "markdown"))
    assert MainFrame._markitdown_convert_applies(_request("a.xlsx", "commonmark"))
    assert MainFrame._markitdown_convert_applies(_request("a.pdf", "plain"))


def test_markitdown_refused_for_other_routes() -> None:
    # Wrong source: MarkItDown cannot read Markdown or HTML.
    assert not MainFrame._markitdown_convert_applies(_request("a.md", "gfm"))
    assert not MainFrame._markitdown_convert_applies(_request("a.html", "plain"))
    # Wrong output: MarkItDown only produces Markdown/plain text.
    assert not MainFrame._markitdown_convert_applies(_request("a.docx", "docx"))
    assert not MainFrame._markitdown_convert_applies(_request("a.pdf", "epub"))


def test_convert_file_honors_engine_choice() -> None:
    # The handler must consult the request's engine, never silently substitute
    # one the user did not pick, and route MarkItDown conversions to the bridge.
    start = _FRAME_SOURCE.index("def convert_file(")
    body = _FRAME_SOURCE[start : _FRAME_SOURCE.index("\n    def ", start + 1)]
    assert 'getattr(request, "engine", "auto")' in body
    assert "_markitdown_convert_applies(request)" in body
    # 2026-10-16: through the helper that names the stand-in reader when
    # MarkItDown cannot run (a shipped build), rather than failing outright.
    assert "markitdown_or_own_reader(request.source_path)" in body
    assert "MarkItDown could not run here" in body
    assert "Convert with Pandoc instead?" in body


def test_dialog_offers_engine_choice_with_descriptions() -> None:
    # The dialog exposes an accessible engine choice whose description text
    # follows the selection, and the request carries the chosen engine token.
    assert "Conversion &engine" in _DIALOG_SOURCE
    assert "_sync_engine_description" in _DIALOG_SOURCE
    assert "engine=self._current_engine()" in _DIALOG_SOURCE
    assert 'engine: str = "auto"' in _DIALOG_SOURCE
    assert 'getattr(self, "_task_manager", None)' in _FRAME_SOURCE


def test_validation_errors_are_announced_as_well_as_shown(wx_session_app, tmp_path: Path) -> None:
    from quill.ui.convert_file_dialog import ConvertFileDialog

    said: list[str] = []
    dialog = ConvertFileDialog(
        None,
        default_output_dir=str(tmp_path),
        default_format="gfm",
        announce=said.append,
    )
    try:
        message = "The output folder does not exist."
        dialog._fail(message, dialog.output_field)
        assert dialog.validation_text.GetLabel() == message
        assert said == [message]
    finally:
        dialog.dialog.Destroy()


def test_all_pandoc_formats_are_probed_off_the_ui_thread(
    wx_session_app, tmp_path: Path, wx_call_after
) -> None:
    from quill.ui.convert_file_dialog import ConvertFileDialog

    wx_call_after(lambda fn, *args, **kwargs: fn(*args, **kwargs))
    jobs: list[dict] = []

    def submit(name: str, work, **kwargs) -> None:
        jobs.append({"name": name, "work": work, **kwargs})

    said: list[str] = []
    dialog = ConvertFileDialog(
        None,
        default_output_dir=str(tmp_path),
        default_format="gfm",
        announce=said.append,
        submit_task=submit,
    )
    try:
        dialog.all_formats_check.SetValue(True)
        dialog._on_toggle_all_formats()
        assert jobs[-1]["name"] == "convert-file-pandoc-formats"
        assert "Loading" in dialog.validation_text.GetLabel()

        job = jobs[-1]
        job["on_success"]("op", ["gfm", "docx", "html5"])
        assert dialog._tokens == ["gfm", "docx", "html5"]
        assert said[-1] == "3 Pandoc formats loaded."
    finally:
        dialog.dialog.Destroy()


def test_a_failed_pandoc_probe_returns_to_standard_formats(
    wx_session_app, tmp_path: Path, wx_call_after
) -> None:
    from quill.ui.convert_file_dialog import ConvertFileDialog

    wx_call_after(lambda fn, *args, **kwargs: fn(*args, **kwargs))
    jobs: list[dict] = []
    said: list[str] = []
    dialog = ConvertFileDialog(
        None,
        default_output_dir=str(tmp_path),
        default_format="gfm",
        announce=said.append,
        submit_task=lambda name, work, **kwargs: jobs.append({
            "name": name,
            "work": work,
            **kwargs,
        }),
    )
    try:
        dialog.all_formats_check.SetValue(True)
        dialog._on_toggle_all_formats()
        jobs[-1]["on_failure"]("op", TimeoutError("pandoc slow"))
        assert not dialog.all_formats_check.GetValue()
        assert "standard formats" in dialog.validation_text.GetLabel()
        assert "Could not list all Pandoc formats" in said[-1]
    finally:
        dialog.dialog.Destroy()


def test_successful_pandoc_format_probe_is_cached(monkeypatch) -> None:
    from quill.core import convert_formats, external_tools
    from quill.stability import safe_subprocess

    calls: list[list[str]] = []
    monkeypatch.setattr(
        external_tools,
        "get_external_tool_status",
        lambda _name: SimpleNamespace(installed=True, path=Path("C:/Tools/pandoc.exe")),
    )
    monkeypatch.setattr(
        safe_subprocess,
        "run_subprocess_safely",
        lambda command, **_kwargs: (
            calls.append(command) or SimpleNamespace(returncode=0, stdout="html5\ngfm\n")
        ),
    )
    convert_formats.clear_runtime_format_cache()
    try:
        assert convert_formats.runtime_output_formats() == ["gfm", "html5"]
        assert convert_formats.runtime_output_formats() == ["gfm", "html5"]
        assert len(calls) == 1
    finally:
        convert_formats.clear_runtime_format_cache()
