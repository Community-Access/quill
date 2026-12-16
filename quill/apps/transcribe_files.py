"""Transcribe a Recording in QUILL Transcribe: QUILL's own pipeline, reviewed here.

Nothing about turning a recording into text is QUILL Transcribe's own. The
command, the window that asks for the recording and model, the background
queue, the progress and the notifications are QUILL's and QUILL Lite's
:class:`~quill.ui.windows_dictation_transcribe.DictationTranscribeMixin`, which
runs :class:`~quill.core.windows_dictation.file_transcribe.FileTranscriber` on
the task manager. This module only answers the hooks that mixin asks an app
for -- where to say things, which window is the parent, which task manager --
and gives the finished text somewhere to go that is not an editor:

**Review Transcript** shows it read-only, to arrow through, with five explicit
actions: Type into a Field, Copy All, Save As, Open in QUILL, Close. Nothing goes
to the clipboard or into another program unless you choose it. **Type into a
Field** (D-5) types the transcript -- or only the part selected -- into the
program you go back to, through Recent Phrases' Insert Again: the same wait for
another program to come forward, the same field checks and never-type list as a
dictated phrase, and a part Windows did not take is kept for Recent Phrases.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.windows_dictation_transcribe import DictationTranscribeMixin

__all__ = ["TranscribeFilesMixin", "TranscriptReviewDialog"]

_PAD = 8


class TranscriptReviewDialog(wx.Dialog):
    """A finished transcript, read-only, with what can be done with it."""

    def __init__(
        self,
        parent: Any,
        text: str,
        *,
        session: Any = None,
        announce: Any = None,
        modal: Any = None,
    ) -> None:
        super().__init__(
            parent, title="Review Transcript", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.action = ""
        #: What Type into a Field types: the selected part, or all of it.
        self.chosen_text = text
        root = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(self, label="&Transcript:")
        self.text = wx.TextCtrl(
            self, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP
        )
        self.text.SetName("Transcript")
        self.text.SetHelpText(
            "The transcript, read-only. Read it with the arrow keys; select part of "
            "it and press Ctrl+C to copy just that part."
        )
        from quill.core.transcription.reader_source import from_text
        from quill.ui.transcript_reader import TranscriptReader

        self.reader = TranscriptReader.attach(
            self,
            self.text,
            session or from_text(text),
            announce=announce or (lambda _text: None),
            modal=modal,
        )
        buttons = wx.WrapSizer(wx.HORIZONTAL)
        navigate = wx.Button(self, label="&Navigate...")
        navigate.SetHelpText(
            "Find, go to a speaker, rename speakers, show timestamps or learn the keys."
        )
        navigate.Bind(wx.EVT_BUTTON, lambda _e: self.reader.navigate_menu())
        type_in = wx.Button(self, label="Type into a &Field")
        type_in.SetHelpText(
            "Type the transcript, or only the part you selected, into another program. "
            "Switch to the field you want and it is typed there, with the same checks as "
            "dictation: never into a password field or a program on your never-type list."
        )
        copy = wx.Button(self, label="&Copy All")
        copy.SetHelpText("Put the whole transcript on the clipboard.")
        save = wx.Button(self, label="Save &As...")
        save.SetHelpText("Choose a format. Word is first. Include all turns, even when filtered.")
        quill = wx.Button(self, label="Open in &QUILL")
        quill.SetHelpText("Open the transcript in QUILL to edit it.")
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close the transcript. It stays in Notifications.")
        for button in (navigate, type_in, copy, save, quill, close):
            buttons.Add(button, 0, wx.RIGHT, _PAD)
        root.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.text, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, _PAD)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 780, 520))
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, escape_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        type_in.Bind(wx.EVT_BUTTON, lambda _e: self._finish("type"))
        copy.Bind(wx.EVT_BUTTON, lambda _e: self._finish("copy"))
        save.Bind(wx.EVT_BUTTON, lambda _e: self._finish("save"))
        quill.Bind(wx.EVT_BUTTON, lambda _e: self._finish("quill"))
        self.text.SetFocus()
        self.text.SetInsertionPoint(0)

    def _finish(self, action: str) -> None:
        self.action = action
        from quill.core.transcription.reader_view import build_view

        session = self.reader._session
        if session.timed:
            lines = build_view(session.doc, options=session.shown_options).lines
            self.chosen_text = "\n\n".join(row.text for row in lines if row.position is not None)
        part = str(self.text.GetStringSelection())
        if action == "type" and part.strip():
            self.chosen_text = part
        self.EndModal(wx.ID_OK)


class TranscribeFilesMixin(DictationTranscribeMixin):
    """The hooks QUILL's file transcription asks of its host."""

    frame: Any
    _task_manager: Any
    # F6 and the button on the Background work line reach the same window as Enter.
    has_progress_cell = True

    def _build_background_field(self, panel: Any, root: Any, pad: int) -> None:
        """Background work: its own read-only line (transcription plan 6).

        Its own field, not a line in What happens next, because a field the
        reader is in must not be rewritten under the caret every two seconds.
        No access key: this window has none left (GATE-14); Tab reaches it.
        """
        label = wx.StaticText(panel, label="Background work:")
        self._background_text = wx.TextCtrl(panel, style=wx.TE_READONLY | wx.TE_PROCESS_ENTER)
        self._background_text.SetName("Background work")
        self._background_text.SetHelpText(
            "Long work running in the background, such as a recording being "
            "transcribed or a speech model downloading, and how far it has got; "
            "shown while work is active. F6 moves here. Enter or Ctrl+Shift+PageUp "
            "opens the Progress window."
        )
        self._background_text.Bind(wx.EVT_KILL_FOCUS, self._on_background_blur)
        self._background_text.Bind(wx.EVT_TEXT_ENTER, lambda _event: self.cmd_open_transcriptions())
        self.frame.Bind(wx.EVT_CHAR_HOOK, self._on_background_key)
        self._progress_button = wx.Button(panel, label="Progress...")
        self._progress_button.SetHelpText(
            "Opens the Progress window on the running job. Ctrl+Shift+PageUp does the same."
        )
        self._progress_button.Bind(wx.EVT_BUTTON, lambda _event: self.cmd_open_transcriptions())
        self._progress_button.Bind(wx.EVT_KILL_FOCUS, self._on_background_blur)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        row.Add(self._background_text, 1)
        row.Add(self._progress_button, 0, wx.LEFT, 6)
        self._background_row = row
        self._background_panel = panel
        root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, pad)
        self._refresh_background_field()

    def _refresh_background_field(self) -> None:
        """Bring the line up to date, unless the reader is in it (caught up on leaving)."""
        field = getattr(self, "_background_text", None)
        if field is None or not field or field.HasFocus():
            return
        from quill.ui.work_progress_commands import cell_text

        text = cell_text(self)
        button = getattr(self, "_progress_button", None)
        if button and not button.HasFocus() and button.IsShown() != bool(text):
            self._background_row.ShowItems(bool(text))
            self._background_panel.Layout()
        if field.GetValue() != text:
            field.SetValue(text)

    def _on_background_key(self, event: Any) -> None:
        if event.GetKeyCode() != wx.WXK_F6 or event.HasAnyModifiers():
            event.Skip()
            return
        if self._background_text.HasFocus() or self._progress_button.HasFocus():
            self._start_button.SetFocus()  # type: ignore[attr-defined]
        elif self._background_text.IsShown():
            self._background_text.SetFocus()
        else:
            self.cmd_say_progress()

    def _on_background_blur(self, event: Any) -> None:
        event.Skip()
        wx.CallAfter(self._refresh_background_field)

    def _dictation_parent(self) -> Any:
        return self.frame

    def _dictation_run_modal(self, dialog: Any, label: str) -> int:
        return int(self._show_modal_dialog(dialog, label))  # type: ignore[attr-defined]

    def _dictation_say(self, text: str) -> None:
        self._announce(text, force=True)  # type: ignore[attr-defined]

    def _dictation_say_quietly(self, text: str) -> None:
        self._announce(text)  # type: ignore[attr-defined]

    def _dictation_status(self, text: str) -> None:
        self._set_status(text)  # type: ignore[attr-defined]

    def _dictation_cue(self, event: str) -> None:
        from quill.ui.sound_manager import post_sound

        try:
            post_sound(event)
        except Exception:  # noqa: BLE001 - a missing sound is never a failure
            pass

    def _dictation_task_manager(self) -> Any:
        return self._task_manager

    def _dictation_app_name(self) -> str:
        return "QUILL Transcribe"

    def _notification_settings(self) -> Any:
        return self._settings  # type: ignore[attr-defined]

    def _dictation_say_background(self, text: str) -> None:
        # Not forced: a result from while you were elsewhere waits its turn.
        self._announce(text)  # type: ignore[attr-defined]

    def _dictation_notifications_where(self) -> str:
        return "File, Notifications, Ctrl+Shift+N"

    def _transcribe_remember_speakers(self, value: bool) -> None:
        """Find speakers, kept in QUILL Transcribe's own dictation settings."""
        self._set_dictation_field("windows_dictation_find_speakers", bool(value))  # type: ignore[attr-defined]

    def _dictation_profile_path(self) -> Path:
        from quill.core.speech.dictation_profile import default_profile_path

        return default_profile_path()

    def transcribe_a_recording(self) -> None:
        """File > Transcribe a Recording...: QUILL's own command."""
        self.cmd_transcribe_audio_file()

    def _dictation_open_file(self, path: Path) -> None:
        """A saved transcript was opened from Progress."""
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError as error:
            self._dictation_say(f"The transcript could not be opened: {error.strerror or error}")
            return
        self._review_transcript(text, Path(path))

    def _dictation_new_document(self, text: str, name: str) -> None:
        """Review privately first. Opening a notice must not export or replace a file."""
        self._review_transcript(text, Path(name or "Transcript"), from_notice=True)

    def _review_saved_transcript(self, text: str, name: str, path: Path) -> None:
        self._review_transcript(text, Path(name), from_notice=True, source=path)

    def _review_transcript(
        self,
        text: str,
        path: Path,
        *,
        from_notice: bool = False,
        source: Path | None = None,
        session: Any = None,
        default: str = "",
    ) -> None:
        # Ask's facts (codex.md 10C.3): the transcript last reviewed, by file name.
        self._last_transcript = (Path(path).stem, text)
        from quill.core.transcription.reader_source import from_text

        if not text.strip():
            self._dictation_say("That transcript is empty.")
            return
        session = session or from_text(
            text, path.stem, source if from_notice else path, automatic=True
        )
        self._last_recording_session = session
        dialog = TranscriptReviewDialog(
            self.frame,
            text,
            session=session,
            announce=getattr(self, "_dictation_say", None),
            modal=self._dictation_run_modal,
        )
        try:
            self._dictation_run_modal(dialog, "Review Transcript")
            action, chosen = dialog.action, dialog.chosen_text
        finally:
            dialog.Destroy()
        if action == "type":
            self.insert_recent_phrase(chosen)  # type: ignore[attr-defined]
        elif action == "copy":
            copied = self._copy_to_clipboard(chosen)  # type: ignore[attr-defined]
            self._dictation_say("Transcript copied." if copied else "Could not copy.")
        elif action == "save":
            self._save_transcript_as(text, session=session, default=default)
        elif action == "quill":
            if from_notice or (session.timed and chosen != text):
                # Only an explicit Open in QUILL may make an editable copy.
                # An unrelated transcript with the same title must survive.
                try:
                    with tempfile.NamedTemporaryFile(
                        "w",
                        encoding="utf-8",
                        prefix="QUILL-transcript-",
                        suffix=".txt",
                        delete=False,
                    ) as target:
                        target.write(chosen if session.timed else text)
                        path = Path(target.name)
                except OSError:
                    self._dictation_say("Could not make an editor copy. Choose Save As instead.")
                    return
            self._open_transcript_in_editor(Path(path))

    def _open_transcript_in_editor(self, path: Path) -> None:
        """Review Transcript's Open in QUILL: said once, and never silent.

        FUX-02: this went through ``AppShell.open_in_quill``, which said
        nothing on success and never checked that an editor was there. The
        family's editor launcher is the one Scribe's Next Steps use: QUILL,
        else QUILL Lite.
        """
        from quill.ui import scribe_app_host

        # Launch first (it returns at once), then say the one true sentence.
        where = scribe_app_host.open_in_editor(path)
        if where:
            self._dictation_say(f"Opening the transcript in {where}.")
            return
        self._dictation_say(
            "Neither QUILL nor QUILL Lite could be opened, so the transcript was not "
            "opened. Save As keeps a copy where you choose."
        )

    def _save_transcript_as(self, text: str, *, session: Any = None, default: str = "") -> None:
        from quill.core.transcription.reader_source import from_text
        from quill.core.transcription.reader_store import recording_format
        from quill.ui.transcript_reader_save import save_as

        save_as(
            self.frame,
            session or from_text(text),
            self._dictation_say,
            modal=self._dictation_run_modal,
            default=default or recording_format("QUILL Transcribe", "docx"),
            app="QUILL Transcribe",
        )
