"""AI Document Q&A dialog for QUILL.

Supports both the current open document and external PDF/text files.
Multi-turn: the user can ask follow-up questions without starting over.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from quill.ui.dialog_contract import apply_modal_ids, dialog_alive
from quill.ui.dpi import dip, dip_size
from quill.ui.off_thread import LatestOnly, run_off_thread

_WORD_SUFFIXES = frozenset({".docx", ".docm"})


def read_document_for_questions(path: Path) -> str:
    """The text Document Q&A asks about, or :class:`ValueError` saying why not.

    A Word file is a ZIP package: it used to be read as UTF-8 text, so the AI
    was handed compressed bytes as if they were the document (#4699 D125). Word
    now goes through QUILL's own Word reader (guarded against decompression
    bombs), and a binary file that is not a supported format is refused rather
    than sent as noise.
    """
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        from quill.io.pdf import format_pdf_document

        return format_pdf_document(path)
    if suffix in _WORD_SUFFIXES:
        from quill.io.docx_text import read_docx_text, read_docx_xml_text

        text = read_docx_text(path) or read_docx_xml_text(path)
        if not text.strip() or text.strip() == "(no extractable text)":
            raise ValueError(f"{path.name} has no text to ask about.")
        return text
    raw = path.read_bytes()
    if b"\0" in raw[:8192]:
        raise ValueError(
            f"{path.name} is not a text document. Choose a PDF, Word, Markdown or text file."
        )
    text = raw.decode("utf-8", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")  # as read_text gave it


class AIDocumentQADialog:
    """Ask questions about a document and get AI answers grounded in the text.

    Operates as a persistent (non-modal) dialog:
    - Document source: current editor content or a file chosen by Browse.
    - Multi-turn: each answer is added to the history list.
    - Source excerpt: shown below the answer when one was found.
    - Copy/Insert buttons for the selected answer.
    """

    def __init__(
        self,
        parent: object,
        initial_document_text: str,
        document_title: str,
        show_modal_dialog: Callable,
        connection: object,
        api_key: str,
        on_insert_text: Callable[[str], None] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._connection = connection
        self._api_key = api_key
        self._on_insert = on_insert_text
        self._show_modal = show_modal_dialog
        self._working = False
        #: The file being read off the UI thread, or "" (#3516). A newer
        #: Browse, or Use Current Document, supersedes an older read.
        self._loading = ""
        self._loads = LatestOnly()

        from quill.core.ai.document_qa import ConversationContext

        self._context = ConversationContext(document_text=initial_document_text)
        self._document_title = document_title
        #: What the editor handed over, kept so Use Current Document can
        #: restore it after a Browse (#4708 row 32).
        self._editor_text = initial_document_text
        self._editor_title = document_title

        self.dialog = wx.Dialog(
            parent,
            title=f"Document Q&A - {document_title}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetSize(dip_size(self.dialog, 820, 660))
        self._build_ui()

    def _build_ui(self) -> None:
        from quill.ui.spoken_name import set_spoken_name

        wx = self._wx
        root = wx.BoxSizer(wx.VERTICAL)

        # Document source row
        src_box = wx.StaticBox(self.dialog, label="Document source")
        src_sizer = wx.StaticBoxSizer(src_box, wx.HORIZONTAL)
        self._doc_path_ctrl = wx.TextCtrl(
            self.dialog,
            value=self._document_title,
        )
        self._doc_path_ctrl.SetName("Document path or title")
        set_spoken_name(self._doc_path_ctrl, "Document path or title")
        browse_btn = wx.Button(self.dialog, label="&Browse File...")
        use_editor_btn = wx.Button(self.dialog, label="Use &Current Document")
        src_sizer.Add(self._doc_path_ctrl, 1, wx.EXPAND | wx.RIGHT, 6)
        src_sizer.Add(browse_btn, 0, wx.RIGHT, 4)
        src_sizer.Add(use_editor_btn, 0)
        root.Add(src_sizer, 0, wx.EXPAND | wx.ALL, 8)

        # Truncation notice
        char_count = len(self._context.document_text)
        if char_count > 80_000:
            notice = wx.StaticText(
                self.dialog,
                label=(
                    f"Document is {char_count:,} characters. Only the first 80,000 "
                    "characters will be analysed. Answers may not cover the full document."
                ),
            )
            notice.Wrap(760)
            root.Add(notice, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Q&A history list
        history_label = wx.StaticText(self.dialog, label="Conversation history:")
        root.Add(history_label, 0, wx.LEFT | wx.TOP, 8)
        self._history = wx.ListCtrl(
            self.dialog,
            style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_SIMPLE,
        )
        self._history.SetName("Q&A history")
        self._history.InsertColumn(0, "#", width=dip(self._history, 36))
        self._history.InsertColumn(1, "Question", width=dip(self._history, 280))
        self._history.InsertColumn(2, "Answer (preview)", width=dip(self._history, 360))
        root.Add(self._history, 1, wx.EXPAND | wx.ALL, 8)

        # Answer detail panel
        detail_box = wx.StaticBox(self.dialog, label="Answer")
        detail_sizer = wx.StaticBoxSizer(detail_box, wx.VERTICAL)
        self._answer_ctrl = wx.TextCtrl(
            self.dialog,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.BORDER_NONE,
        )
        self._answer_ctrl.SetName("Answer text")
        set_spoken_name(self._answer_ctrl, "Answer")
        self._excerpt_label = wx.StaticText(self.dialog, label="")
        self._excerpt_label.Wrap(760)
        detail_sizer.Add(self._answer_ctrl, 1, wx.EXPAND | wx.ALL, 4)
        detail_sizer.Add(self._excerpt_label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 4)
        root.Add(detail_sizer, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Question entry
        q_row = wx.BoxSizer(wx.HORIZONTAL)
        q_label = wx.StaticText(self.dialog, label="Ask a question:")
        self._question_ctrl = wx.TextCtrl(self.dialog, style=wx.TE_PROCESS_ENTER)
        self._question_ctrl.SetName("Question")
        self._ask_btn = wx.Button(self.dialog, label="&Ask (Enter)")
        q_row.Add(q_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        q_row.Add(self._question_ctrl, 1, wx.RIGHT, 6)
        q_row.Add(self._ask_btn, 0)
        root.Add(q_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Status
        self._status_label = wx.StaticText(self.dialog, label="Ready.")
        root.Add(self._status_label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Action buttons
        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        self._copy_btn = wx.Button(self.dialog, label="C&opy Answer")
        self._insert_btn = wx.Button(self.dialog, label="&Insert at Cursor")
        self._clear_btn = wx.Button(self.dialog, label="C&lear History")
        self._close_btn = wx.Button(self.dialog, label="Close")
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._close_btn.GetId(),
            escape_id=self._close_btn.GetId(),
        )
        self._copy_btn.Enable(False)
        if self._on_insert is None:
            self._insert_btn.Enable(False)
        else:
            self._insert_btn.Enable(False)
        for b in (self._copy_btn, self._insert_btn, self._clear_btn, self._close_btn):
            btn_row.Add(b, 0, wx.RIGHT, 6)
        root.Add(btn_row, 0, wx.ALL, 8)

        self.dialog.SetSizer(root)
        self._bind_events(browse_btn, use_editor_btn)
        wx.CallAfter(self._question_ctrl.SetFocus)

    def _bind_events(self, browse_btn: object, use_editor_btn: object) -> None:
        wx = self._wx
        browse_btn.Bind(wx.EVT_BUTTON, self._on_browse)
        use_editor_btn.Bind(wx.EVT_BUTTON, self._on_use_editor)
        self._question_ctrl.Bind(wx.EVT_TEXT_ENTER, self._on_ask)
        self._ask_btn.Bind(wx.EVT_BUTTON, self._on_ask)
        self._history.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_history_select)
        self._copy_btn.Bind(wx.EVT_BUTTON, self._on_copy)
        self._insert_btn.Bind(wx.EVT_BUTTON, self._on_insert_clicked)
        self._clear_btn.Bind(wx.EVT_BUTTON, self._on_clear)
        self._close_btn.Bind(
            wx.EVT_BUTTON,
            lambda _e: self.dialog.Destroy(),
        )

    def _on_browse(self, event: object) -> None:
        wx = self._wx
        wildcard = (
            "Documents and PDFs (*.pdf;*.txt;*.md;*.docx;*.docm)|*.pdf;*.txt;*.md;*.docx;*.docm"
            "|All files (*.*)|*.*"
        )
        with wx.FileDialog(
            self.dialog,
            message="Select document to ask questions about",
            wildcard=wildcard,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = Path(dlg.GetPath())
        self._load_file(path)

    def _load_file(self, path: Path) -> None:
        """Read *path* off the UI thread; it becomes the document when it arrives.

        A PDF or a Word file can take seconds to read, and reading it in the
        button handler froze the dialog (#3516). Until it arrives the current
        document stays the one questions are asked about, and nothing is sent.
        """
        if self._working:
            # The answer on its way belongs to the document it was asked about.
            self._set_status_spoken("Wait for the answer before choosing another document.")
            return
        self._loading = path.name
        self._set_status_spoken(f"Reading {path.name}...")
        run_off_thread(
            lambda: read_document_for_questions(path),
            lambda text: self._on_file_loaded(path, text),
            failed=lambda error: self._on_file_failed(path, error),
            name="document-qa-load",
            alive=lambda: dialog_alive(self.dialog),
            current=self._loads.issue(),
        )

    def _on_file_failed(self, path: Path, error: BaseException) -> None:
        if not dialog_alive(self.dialog):
            return
        self._loading = ""
        self._set_status_spoken(
            f"Could not open {path.name}: {error}. Questions still go to {self._document_title}."
        )

    def _set_status_spoken(self, message: str) -> None:
        self._status_label.SetLabel(message)
        self._announce_status(message)

    def _on_file_loaded(self, path: Path, text: str) -> None:
        if not dialog_alive(self.dialog):
            return
        self._loading = ""
        from quill.core.ai.document_qa import ConversationContext

        self._context = ConversationContext(document_text=text)
        self._document_title = path.name
        self.dialog.SetTitle(f"Document Q&A - {path.name}")
        self._doc_path_ctrl.SetValue(str(path))
        self._history.DeleteAllItems()
        self._answer_ctrl.SetValue("")
        self._set_status_spoken(
            f"Loaded {path.name} ({len(text):,} characters). Ask your first question."
        )

    def _on_use_editor(self, event: object) -> None:
        """Make the editor's own text the document again, and say so only if it is.

        The text was attached when the dialog opened; after a Browse the context
        holds the other file, so this puts the editor text back (clearing the
        conversation about the other file, which does not apply to it). With no
        editor text there is nothing to restore, and the dialog says that
        instead of claiming the current document is in use.
        """
        # A file still being read would otherwise replace the source (#3516).
        self._loads.issue()
        self._loading = ""
        if not self._editor_text.strip():
            self._set_status_spoken(
                "There is no current document text to use. "
                f"Questions still go to {self._document_title}."
            )
            return
        from quill.core.ai.document_qa import ConversationContext

        if self._context.document_text != self._editor_text:
            self._context = ConversationContext(document_text=self._editor_text)
            self._history.DeleteAllItems()
            self._answer_ctrl.SetValue("")
        self._document_title = self._editor_title
        self.dialog.SetTitle(f"Document Q&A - {self._editor_title}")
        self._doc_path_ctrl.SetValue(self._editor_title)
        self._set_status_spoken(f"Using current document ({len(self._editor_text):,} characters).")

    def _on_ask(self, event: object) -> None:
        if self._working:
            return
        question = self._question_ctrl.GetValue().strip()
        if not question:
            self._status_label.SetLabel("Type a question first.")
            return
        if self._loading:
            # Asked now, the question would go to the previous document.
            self._status_label.SetLabel(f"Still reading {self._loading}. Ask when it is loaded.")
            return
        if not self._context.document_text.strip():
            self._status_label.SetLabel("No document loaded. Browse or use current document.")
            return

        self._working = True
        self._ask_btn.Enable(False)
        self._status_label.SetLabel("Asking AI...")

        def _run() -> None:
            import wx as _wx

            try:
                answer = self._context.ask(question, self._connection, self._api_key)
                _wx.CallAfter(self._on_answer_done, question, answer)
            except Exception as exc:  # noqa: BLE001
                # user_facing_message: diagnosis plus the what-to-do hint for
                # the error code, not just the raw exception text.
                from quill.core.error_codes import user_facing_message

                _wx.CallAfter(self._on_answer_error, user_facing_message(exc))

        threading.Thread(target=_run, daemon=True).start()  # GATE-40-OK: AI bg thread

    def _on_answer_done(self, question: str, answer: object) -> None:
        if not dialog_alive(self.dialog):
            return  # dialog closed before the AI answered (#1067)
        row = self._history.GetItemCount()
        self._history.InsertItem(row, str(row + 1))
        self._history.SetItem(row, 1, question[:60])
        self._history.SetItem(row, 2, answer.answer[:80])
        self._history.SetItemState(
            row,
            self._wx.LIST_STATE_SELECTED | self._wx.LIST_STATE_FOCUSED,
            self._wx.LIST_STATE_SELECTED | self._wx.LIST_STATE_FOCUSED,
        )
        self._answer_ctrl.SetValue(answer.answer)
        if answer.source_excerpt:
            self._excerpt_label.SetLabel(f"Source: {answer.source_excerpt}")
        else:
            self._excerpt_label.SetLabel("")
        if answer.truncated and answer.total_chars:
            # State the working size, not just the fact of truncation: the
            # user must know how much of their document the answer covers.
            status = (
                "Answer received. The document is large, so the answer used the "
                f"first {answer.used_chars:,} of its {answer.total_chars:,} characters."
            )
        else:
            status = "Answer received."
        self._status_label.SetLabel(status)
        self._announce_status(status)
        self._copy_btn.Enable(True)
        if self._on_insert is not None:
            self._insert_btn.Enable(True)
        self._question_ctrl.SetValue("")
        self._working = False
        self._ask_btn.Enable(True)
        self._wx.CallAfter(self._question_ctrl.SetFocus)

    def _on_answer_error(self, message: str) -> None:
        if not dialog_alive(self.dialog):
            return  # dialog closed before the AI answered (#1067)
        self._status_label.SetLabel(f"Error: {message}")
        self._announce_status(f"Error: {message}")
        self._working = False
        self._ask_btn.Enable(True)

    def _announce_status(self, message: str) -> None:
        """Speak a status change; the label alone is invisible to a screen reader."""
        try:
            from quill.platform.sr_announce import announce

            announce(message)
        except Exception:  # noqa: BLE001 - status speech is best-effort
            pass

    def _on_history_select(self, event: object) -> None:
        row = self._history.GetFirstSelected()
        if row < 0 or row >= len(self._context.turns):
            return
        q, a = self._context.turns[row]
        self._answer_ctrl.SetValue(a)
        self._copy_btn.Enable(True)
        if self._on_insert is not None:
            self._insert_btn.Enable(True)

    def _on_copy(self, event: object) -> None:
        wx = self._wx
        text = self._answer_ctrl.GetValue()
        if text and wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(text))
            wx.TheClipboard.Close()
        self._status_label.SetLabel("Answer copied to clipboard.")

    def _on_insert_clicked(self, event: object) -> None:
        if self._on_insert is not None:
            text = self._answer_ctrl.GetValue()
            if text:
                self._on_insert(text)

    def _on_clear(self, event: object) -> None:
        self._context.clear_history()
        self._history.DeleteAllItems()
        self._answer_ctrl.SetValue("")
        self._excerpt_label.SetLabel("")
        self._status_label.SetLabel("History cleared. Ask a new question.")
        self._copy_btn.Enable(False)
        self._insert_btn.Enable(False)

    def show(self) -> None:
        self.dialog.Show()
        self._wx.CallAfter(self._question_ctrl.SetFocus)
