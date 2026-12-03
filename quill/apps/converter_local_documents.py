"""Converter's local Pandoc workflow, separate from online Scribe."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import wx

from quill.core import convert_formats
from quill.core.converter_documents import convert_document
from quill.core.external_tools import get_external_tool_status
from quill.io.pandoc import PandocCancelledError
from quill.ui.dialog_contract import apply_modal_ids

_TITLE = "Convert documents locally"


class _CancellationEvent(threading.Event):
    """Event accepted by the document engine and by Converter's Stop command."""

    stop_granularity = "pandoc"
    defer_shutdown_until_finished = True

    def __init__(self) -> None:
        super().__init__()
        self._closing = threading.Event()
        self._current_file = threading.Event()
        self._counts_lock = threading.Lock()
        self._batch_counts: tuple[int, int] | None = None

    def cancel(self) -> None:
        self.set()

    def request_shutdown(self) -> None:
        self._closing.set()
        self.set()

    @property
    def shutting_down(self) -> bool:
        return self._closing.is_set()

    @property
    def stop_announcement(self) -> str:
        if self._current_file.is_set():
            return (
                "Stop requested. Pandoc cannot be interrupted once a run starts; wait for the "
                "current file to finish. Its output is discarded if the stop arrives before it "
                "is published. Finished files stay saved, and remaining files will not start."
            )
        return "Stop requested. No new Pandoc conversion will start; completed files stay saved."

    def start_file(self) -> None:
        self._current_file.set()

    def finish_file(self) -> None:
        self._current_file.clear()

    def set_batch_counts(self, completed: int, total: int) -> None:
        with self._counts_lock:
            self._batch_counts = (completed, total)

    @property
    def batch_counts(self) -> tuple[int, int] | None:
        with self._counts_lock:
            return self._batch_counts


def _available_outputs() -> list[convert_formats.ConvertFormat]:
    """Curated formats first, then every other installed non-PDF writer."""
    installed = set(convert_formats.runtime_output_formats())
    installed.discard("pdf")
    ordered: list[convert_formats.ConvertFormat] = []
    seen: set[str] = set()
    for item in convert_formats.CURATED_OUTPUTS:
        if item.token in installed and item.token not in seen:
            ordered.append(item)
            seen.add(item.token)
    for token in sorted(installed - seen):
        ordered.append(
            convert_formats.ConvertFormat(
                token, convert_formats.label_for(token), convert_formats.extension_for(token)
            )
        )
    return ordered


def _show_stock(host: Any, dialog: Any, title: str) -> int:
    apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
    return host._show_modal_dialog(dialog, title)


def _pick_sources(host: Any) -> list[Path]:
    dialog = wx.FileDialog(
        host.frame,
        "Choose documents",
        wildcard=convert_formats.input_wildcard(),
        style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST,
    )
    try:
        if _show_stock(host, dialog, "Choose documents") != wx.ID_OK:
            return []
        return [Path(value) for value in dialog.GetPaths()]
    finally:
        dialog.Destroy()


def _pick_output(host: Any, formats: list[convert_formats.ConvertFormat]) -> str | None:
    choices = [f"{item.label} ({item.token}; {item.extension})" for item in formats]
    dialog = wx.SingleChoiceDialog(
        host.frame,
        "Choose an output format available in the installed Pandoc.",
        "Choose document output format",
        choices,
    )
    try:
        if _show_stock(host, dialog, "Choose document output format") != wx.ID_OK:
            return None
        selected = dialog.GetSelection()
        return formats[selected].token if 0 <= selected < len(formats) else None
    finally:
        dialog.Destroy()


def _pick_folder(host: Any, sources: list[Path]) -> Path | None:
    typed = host._dest.GetValue().strip()
    default = Path(typed) if typed and Path(typed).is_dir() else sources[0].parent
    dialog = wx.DirDialog(
        host.frame,
        "Choose output folder for documents",
        defaultPath=str(default),
        style=wx.DD_DIR_MUST_EXIST,
    )
    try:
        if _show_stock(host, dialog, "Choose output folder for documents") != wx.ID_OK:
            return None
        return Path(dialog.GetPath())
    finally:
        dialog.Destroy()


def _confirm_limits(host: Any) -> bool:
    answer = host._show_message_box(
        "This conversion runs locally and does not send files online. Pandoc's "
        "sandbox may omit images or other linked resources; check the report "
        "warnings. PDF input and output are not supported by this workflow. "
        "Scribe for Documents is a separate online alternative; files are sent "
        "only after you approve.\n\nContinue?",
        _TITLE,
        wx.ICON_WARNING | wx.YES_NO | wx.NO_DEFAULT,
    )
    return answer in (wx.YES, wx.ID_YES)


def open_dialog(host: Any) -> None:
    """Select multiple documents and an installed Pandoc writer, then convert."""
    if host._busy:
        host._announce("A job is already running.")
        return
    focus = wx.Window.FindFocus() or getattr(host, "_list", None)
    status = get_external_tool_status("pandoc")
    if not status.installed:
        message = (
            "Local document conversion needs Pandoc, which is not installed. "
            "No files were sent or changed. Install Pandoc and try again."
        )
        host._set_status(message)
        host._announce(message)
        return

    sources = _pick_sources(host)
    if not sources:
        _focus(focus)
        return
    if not _confirm_limits(host):
        host._announce("Local document conversion cancelled; no files were changed.")
        _focus(focus)
        return
    cancel = _CancellationEvent()
    host._begin_work("Checking Pandoc output formats", cancel, quiet=True)
    host._announce(
        "Checking Pandoc output formats. Stop requests are cooperative; a running Pandoc "
        "operation cannot be interrupted."
    )
    host._background_label = "Checking Pandoc output formats"

    def worker() -> None:
        try:
            formats = _available_outputs()
        except Exception as error:  # noqa: BLE001 - delivered on the UI thread
            _call_ui(host, cancel, _after_format_probe, sources, cancel, None, error, focus)
            return
        _call_ui(host, cancel, _after_format_probe, sources, cancel, formats, None, focus)

    host._work_thread = threading.Thread(
        target=worker, daemon=True, name="converter-pandoc-format-probe"
    )
    host._work_thread.start()


def _after_format_probe(
    host: Any,
    sources: list[Path],
    cancel: _CancellationEvent,
    formats: list[convert_formats.ConvertFormat] | None,
    error: Exception | None,
    focus: Any = None,
) -> None:
    if not _alive(host):
        return
    if cancel.shutting_down:
        return
    if not cancel.is_set() and error is None and formats and not _active(host):
        message = "Pandoc formats are ready. Return to Converter to choose an output."
        host._set_status(message)
        host._announce(message)

        def activated(event: Any) -> None:
            event.Skip()
            if cancel.shutting_down or not _alive(host):
                host.frame.Unbind(wx.EVT_ACTIVATE, handler=activated)
                return
            if event.GetActive():
                host.frame.Unbind(wx.EVT_ACTIVATE, handler=activated)
                _call_ui(host, cancel, _after_format_probe, sources, cancel, formats, None, focus)

        host.frame.Bind(wx.EVT_ACTIVATE, activated)
        if _active(host):
            host.frame.Unbind(wx.EVT_ACTIVATE, handler=activated)
            _call_ui(host, cancel, _after_format_probe, sources, cancel, formats, None, focus)
        return
    host._end_work()
    host._background_label = ""
    if cancel.is_set():
        host._announce("Stopped before conversion; no files were changed.")
        if _active(host):
            _focus(focus)
        return
    if error is not None or not formats:
        message = (
            f"Could not list Pandoc output formats: {error}"
            if error is not None
            else "Pandoc is installed, but its output formats could not be listed."
        )
        host._set_status(message)
        host._announce(message)
        if _active(host):
            _focus(focus)
        return
    try:
        writer = _pick_output(host, formats)
        if writer is None:
            return
        folder = _pick_folder(host, sources)
        if folder is None:
            return
    finally:
        _focus(focus)
    _run(host, sources, writer, folder)


def _active(host: Any) -> bool:
    try:
        return bool(host.frame.IsActive())
    except RuntimeError:
        return False


def _focus(window: Any) -> None:
    if window:
        try:
            window.SetFocus()
        except RuntimeError:
            pass


def _alive(host: Any) -> bool:
    try:
        return not host.frame.IsBeingDeleted()
    except RuntimeError:
        return False


def _call_ui(host: Any, cancel: _CancellationEvent, callback: Any, *args: Any) -> None:
    if not cancel.shutting_down:
        wx.CallAfter(_deliver_ui, host, cancel, callback, args)


def _deliver_ui(
    host: Any, cancel: _CancellationEvent, callback: Any, args: tuple[Any, ...]
) -> None:
    if not cancel.shutting_down and _alive(host):
        callback(host, *args)


def _run(host: Any, sources: list[Path], writer: str, folder: Path) -> None:
    """Convert sequentially off the UI thread; retain one outcome per input."""
    cancel = _CancellationEvent()
    total = len(sources)
    host._batch_counts = (0, total)
    cancel.set_batch_counts(0, total)
    host._begin_work(f"Converting {total} document(s) locally", cancel, quiet=True)
    host._announce(
        "Converting documents locally. Stop is cooperative: Pandoc must finish the current "
        "file before stopping. Completed outputs are kept."
    )
    host._background_label = "Converting documents locally"

    def worker() -> None:
        outcomes: list[str] = []
        converted = failed = cancelled = 0
        extension = convert_formats.extension_for(writer)
        for index, source in enumerate(sources, start=1):
            if cancel.is_set():
                outcomes.extend(f"Not started (stopped): {path}" for path in sources[index - 1 :])
                cancelled += total - index + 1
                break
            cancel.set_batch_counts(index - 1, total)
            _call_ui(
                host,
                cancel,
                _note_progress,
                f"Converting document {index} of {total}: {source.name}",
                index - 1,
                total,
            )
            output = folder / f"{source.stem}-converted{extension}"
            cancel.start_file()
            try:
                result = convert_document(source, output, writer, cancel=cancel)
            except PandocCancelledError:
                outcomes.append(f"Cancelled (no output published): {source}")
                cancelled += 1
                outcomes.extend(f"Not started (stopped): {path}" for path in sources[index:])
                cancelled += total - index
                break
            except Exception as error:  # noqa: BLE001 - individual outcomes go in the report
                outcomes.append(f"FAILED: {source}\n  Reason: {error}")
                failed += 1
            else:
                outcomes.append(f"Converted: {source} -> {result.output}")
                outcomes.extend(f"  Warning: {diagnostic}" for diagnostic in result.diagnostics)
                converted += 1
            finally:
                cancel.finish_file()
            cancel.set_batch_counts(index, total)
            _call_ui(
                host,
                cancel,
                _note_progress,
                f"Processed document {index} of {total}: {source.name}",
                index,
                total,
            )

        report = "\n".join([
            f"Local document conversion report ({writer})",
            f"Output folder: {folder}",
            f"Converted: {converted}; failed: {failed}; stopped or not started: {cancelled}",
            "Images and other linked resources may be omitted by Pandoc's sandbox.",
            "PDF input and output are not supported by this local Pandoc workflow.",
            "Scribe for Documents is a separate online alternative; files are sent only after "
            "approval.",
            "",
            *outcomes,
        ])
        _call_ui(host, cancel, _finish, report, folder, converted, failed, cancelled)

    host._work_thread = threading.Thread(
        target=worker, daemon=True, name="converter-local-documents"
    )
    host._work_thread.start()


def _note_progress(host: Any, text: str, current: int, total: int) -> None:
    host._note_progress(text, current, total)


def _finish(
    host: Any, report: str, folder: Path, converted: int, failed: int, cancelled: int
) -> None:
    if not _alive(host):
        return
    host._end_work()
    host._background_label = ""
    host._last_output = folder
    host._last_report = report
    summary = (
        f"Local document conversion finished: {converted} converted, {failed} failed, "
        f"{cancelled} stopped or not started. Full per-file results and warnings "
        "are in Conversion Report (Ctrl+R)."
    )
    host._set_status(summary)
    host._announce(summary, force=True)


__all__ = ["open_dialog"]
