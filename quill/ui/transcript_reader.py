"""One transcript reader, shared by every host.

**Why a plain read-only text control and not a list.** A transcript is prose. A
text control gives arrow keys, word and line movement, selection, the screen
reader's own review cursor, and Find, all for nothing and all behaving exactly
the way they behave everywhere else. A custom list would take those away and give
back nothing a listener asked for. The timings live alongside the text rather
than in it: the caret's line is the cue, and the cue knows when it starts.

Four rules this window keeps:

* **Playback never moves your caret.** You are reading; the audio can wait.
  There was once a Follow the Audio checkbox that dragged the cursor along with
  playback, and it was removed (2026-08-18): a caret that moves while you are
  reading is a caret you are fighting, and everything it offered is better
  served by Find, which takes you to a moment you chose rather than to the one
  that happens to be playing.
* **Every position is spoken as words.** "4 minutes 12 seconds", never "4:12",
  which a screen reader reads as an ambiguous pair of numbers.
  ``bounded_playback_ui.spoken_duration`` is the single source for that, here as
  everywhere else.
* **A control that cannot work says why.** Jump to a line needs a player that can
  seek; where there is none, Enter says so rather than doing nothing.
* **Saving keeps the timings.** Plain text, WebVTT and SubRip, because somebody
  who wants to keep a transcript very often wants it in a form another player can
  follow -- writing only flat text would repeat the mistake this whole feature
  exists to correct.
"""

from __future__ import annotations

import re
import sys
from array import array
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Sequence
from typing import Any

from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.transcription.document import Section
from quill.core.transcription.reader_session import ReaderSession
from quill.core.transcription.reader_source import from_recording
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
)
from quill.ui.dialog_contract import show_modal_dialog as default_modal
from quill.ui.dpi import dip_size
from quill.ui.radio.bounded_playback_ui import spoken_duration
from quill.ui.transcript_reader_commands import ReaderCommands, prompt_for_text


def line_starts(cues: Sequence[TranscriptCue]) -> list[int]:
    """The character offset each cue's line begins at, in the flattened text.

    Pure, and the whole bridge between the two halves of this window: the text
    control knows about characters and the player knows about milliseconds, and
    this is what lets one be turned into the other in both directions without
    either of them learning about the other.

    Built from :func:`cues_to_text`'s own rule -- one line per cue with text --
    so the two can never disagree about which line is which cue.
    """
    offsets: list[int] = []
    position = 0
    for cue in cues:
        if not cue.text.strip():
            # cues_to_text drops these, so they occupy no line. Point them at
            # the line that follows, which is where a listener would land.
            offsets.append(position)
            continue
        offsets.append(position)
        position += len(cue.spoken_label) + 1  # the line, plus its newline
    return offsets


def cue_index_for_offset(offsets: Sequence[int], cues: Sequence[TranscriptCue], offset: int) -> int:
    """Which cue the character at *offset* belongs to, or ``-1``.

    The inverse of :func:`line_starts`, and the reason Enter on any line can seek
    to the right moment however the caret got there -- arrowed, clicked,
    searched, or moved by the screen reader's own review cursor.
    """
    found = -1
    for index, start in enumerate(offsets):
        if start <= offset and cues[index].text.strip():
            found = index
        elif start > offset:
            break
    return found


#: What a plain multi-line edit control on Windows charges two positions for:
#: a line break (it holds CR LF while ``GetValue`` returns ``\n``) and an
#: astral character such as an emoji (two UTF-16 code units).
_TWO_UNITS = re.compile("[\n\U00010000-\U0010ffff]")


class _TextPositions:
    """Translate between Python text and a native multiline edit control.

    Only a Windows newline (CRLF) or an astral character (a UTF-16 pair)
    needs an extra position. Record the character indices and the control
    positions after those pairs once for this immutable, read-only view.
    """

    def __init__(self, text: str, platform: str | None) -> None:
        self.text = text
        self.platform = platform
        # A transcript can be 32 MB. A packed integer costs far less than a
        # Python object for each newline and emoji in a large caption file.
        self._pairs = array("I")
        if (platform or sys.platform) == "win32":
            self._pairs.extend(m.start() for m in _TWO_UNITS.finditer(text))
        self._after = array("I", (i + 2 + earlier for earlier, i in enumerate(self._pairs)))

    def to_control(self, index: int) -> int:
        index = max(0, min(index, len(self.text)))
        return index + bisect_left(self._pairs, index)

    def to_text(self, position: int) -> int:
        # A caret between the two units means the next character. Only
        # discount a pair once its second unit has been passed.
        position = max(0, position)
        return min(position - bisect_right(self._after, position), len(self.text))


def control_offset(text: str, index: int, *, platform: str | None = None) -> int:
    """The reader's native text-control position for a Python character index."""
    return _TextPositions(text, platform).to_control(index)


def text_offset(text: str, position: int, *, platform: str | None = None) -> int:
    """The Python character index for a native position, clamped to the text."""
    return _TextPositions(text, platform).to_text(position)


def describe_position(cue: TranscriptCue) -> str:
    """Where a cue sits, as a listener hears it."""
    return spoken_duration(cue.start_ms)


class TranscriptReader(ReaderCommands):
    """The transcript window itself.

    The player is injected as two callables rather than as an object, so this
    module knows nothing about either app's player: ``position_ms`` answers where
    playback is, and ``seek_to_ms`` moves it. Either may be ``None`` -- a
    transcript for something that is not playing is still worth reading, and the
    window says plainly which commands that costs.
    """

    #: Whose position rules the text control follows; ``None`` is this
    #: machine's. A seam for tests that stand in for the control.
    _platform: str | None = None

    def __init__(
        self,
        parent: Any,
        *,
        title: str,
        cues: Sequence[TranscriptCue],
        position_ms: Callable[[], int] | None = None,
        seek_to_ms: Callable[[int], bool] | None = None,
        announce: Callable[[str], None] | None = None,
        show_modal_dialog: Callable[[Any, str], int] | None = None,
        on_send_to_quill: Callable[..., None] | None = None,
        is_automatic: bool = False,
        show_title: str = "",
        source_url: str = "",
        transcript_detail: str = "",
        source_app: str = "",
        speaker_names: Sequence[str] = (),
        bookmarks: Sequence[tuple[int, str]] = (),
        session: ReaderSession | None = None,
        sections: Sequence[Section] = (),
    ) -> None:
        import wx

        self._wx = wx
        self._session = session or from_recording(
            cues,
            title=title,
            show=show_title,
            key=source_url,
            automatic=is_automatic,
            legacy=transcript_detail,
            sections=sections,
        )
        self._cues = list(self._session.cues)
        # For the exported file: what it is called, what it came from, and how
        # much scaffolding to keep. The host supplies the last one from its own
        # preference (RadioHistory / PodcastHistory), so a transcript saved
        # from either app comes out the same shape.
        self._title = title
        self._show_title = show_title
        self._source_url = source_url
        self._is_automatic = is_automatic
        self._transcript_detail = transcript_detail
        self._offsets = line_starts(self._cues)
        self._position_ms = position_ms
        self._seek_to_ms = seek_to_ms
        self._announce = announce or (lambda _m: None)
        self._show_modal_dialog = show_modal_dialog or default_modal
        self._on_send_to_quill = on_send_to_quill
        # FUX-02: which app this is ("Quill Radio"), for the document's origin
        # line and folder; and this episode's bookmarks, which travel with it.
        self._source_app = source_app
        self._speaker_names = tuple(speaker_names)
        self._bookmarks = tuple(bookmarks)

        # A peer window hands over a panel to build into instead (Cast,
        # quill/ui/podcasts/transcript_window.py; qc.md Phase 4).
        panel = self._peer_panel(parent)
        self._dialog = (
            panel
            if panel is not None
            else wx.Dialog(
                parent,
                title=f"Transcript: {title}",
                style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            )
        )
        # A real size, not just a floor: the window used to open at whatever
        # its sizer's minimum happened to be, which showed a dozen lines of
        # something that is often an hour of speech ("can we make the
        # transcript window larger to show more text?", 2026-08-18). It is
        # resizable, and this is a starting point worth reading in.
        self._dialog.SetMinSize(dip_size(self._dialog, 640, 520))
        self._dialog.SetSize(dip_size(self._dialog, 1000, 760))
        root = wx.BoxSizer(wx.VERTICAL)

        heading = "&Transcript"
        if is_automatic:
            # Said out loud, not implied. A machine transcript presented as a
            # human one is a confident wrong answer, which is the one kind of
            # output this app refuses to produce.
            heading = "&Transcript (automatic captions -- machine-generated, so expect mistakes)"
        root.Add(wx.StaticText(self._dialog, label=heading), 0, wx.LEFT | wx.TOP, 10)

        self._text = wx.TextCtrl(
            self._dialog,
            value="",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP,
        )
        self._text.SetName("Transcript. Enter on a line plays from there; Ctrl+F finds")
        self._text.SetMinSize(dip_size(self._text, -1, 180))
        root.Add(self._text, 1, wx.EXPAND | wx.ALL, 10)

        buttons = wx.WrapSizer(wx.HORIZONTAL)
        self._navigate_btn = wx.Button(self._dialog, label="&Navigate...")
        self._navigate_btn.SetHelpText("List reader keys, speaker names, filters and timestamps.")
        self._jump_btn = wx.Button(self._dialog, label="&Play from Here")
        self._jump_btn.SetHelpText("Enter plays this line in the active recording.")
        self._find_btn = wx.Button(self._dialog, label="F&ind...")
        self._find_btn.SetHelpText("Search visible words. F3 repeats. Shift+F3 goes back.")
        self._copy_btn = wx.Button(self._dialog, label="&Copy")
        self._copy_btn.SetHelpText("Copy the selection or all visible text.")
        self._links_btn = wx.Button(self._dialog, label="&Links...")
        self._links_btn.SetName("List every web address in this transcript")
        self._links_btn.SetHelpText("List links in the visible transcript to open or copy.")
        self._save_btn = wx.Button(self._dialog, label="Save &As...")
        self._save_btn.SetHelpText(
            "Save all turns. Choose the format, names and times for this file."
        )
        self._quill_btn = wx.Button(self._dialog, label="Open in &QUILL")
        self._close_btn = wx.Button(self._dialog, wx.ID_CANCEL, "Close")
        self._close_btn.SetHelpText("Close the transcript and return to where you were.")
        for button in (
            self._navigate_btn,
            self._jump_btn,
            self._find_btn,
            self._copy_btn,
            self._links_btn,
            self._save_btn,
            self._quill_btn,
            self._close_btn,
        ):
            buttons.Add(button, 0, wx.RIGHT, 6)
        self._jump_btn.Enable(seek_to_ms is not None)
        self._quill_btn.SetHelpText(self._quill_help())
        self._quill_btn.Enable(on_send_to_quill is not None or bool(source_app))
        root.Add(buttons, 0, wx.ALL | wx.EXPAND, 10)

        self._dialog.SetSizer(root)
        if panel is None:
            apply_modal_ids(self._dialog, cancel_id=wx.ID_CANCEL, escape_id=wx.ID_CANCEL)
            bind_close_button(self._dialog, self._close_btn, modeless=False)
        self._install_reader_keys()
        self._navigate_btn.Bind(wx.EVT_BUTTON, lambda _e: self.navigate_menu())
        self._jump_btn.Bind(wx.EVT_BUTTON, lambda _e: self.jump_to_caret())
        self._find_btn.Bind(wx.EVT_BUTTON, lambda _e: self.find())
        self._copy_btn.Bind(wx.EVT_BUTTON, lambda _e: self.copy())
        self._links_btn.Bind(wx.EVT_BUTTON, lambda _e: self.show_links())
        self._save_btn.Bind(wx.EVT_BUTTON, lambda _e: self.save_as())
        self._quill_btn.Bind(wx.EVT_BUTTON, lambda _e: self.send_to_quill())
        self._dialog.Bind(wx.EVT_CLOSE, self._on_close)

        self._text.SetFocus()

    # -- the window ------------------------------------------------------------

    def _peer_panel(self, parent: Any) -> Any:
        """None here: the reader is its own dialog. A peer returns its panel."""
        return None

    @property
    def dialog(self) -> Any:
        return self._dialog

    def show(self) -> int:
        """Show the reader, through the host's modal helper where there is one."""
        title = self._dialog.GetTitle()
        try:
            return int(self._show_modal_dialog(self._dialog, title))
        finally:
            self._dialog.Destroy()

    def _on_close(self, event: Any) -> None:
        event.Skip()

    @classmethod
    def attach(
        cls, parent: Any, text: Any, session: ReaderSession, *, announce: Any, modal: Any = None
    ) -> TranscriptReader:
        """Put these exact commands on Transcribe's existing Review field."""
        import wx

        reader = cls.__new__(cls)
        reader._wx = wx
        reader._dialog = parent
        reader._text = text
        reader._session = session
        reader._announce = announce
        reader._show_modal_dialog = modal or default_modal
        reader._position_ms = reader._seek_to_ms = None
        reader._cues = list(session.cues)
        reader._install_reader_keys()
        return reader

    def _install_reader_keys(self) -> None:
        self._text.SetHelpText(
            "Read one paragraph per line. S changes speaker, H moves by section, "
            "W says where you are. D describes reader keys. Alt+N lists commands."
        )
        self._text.Bind(self._wx.EVT_CHAR_HOOK, self._on_char_hook)
        self._text.ChangeValue(self._session.view.text)
        self._text.SetInsertionPoint(0)

    def _coordinates(self, text: str) -> _TextPositions:
        cached = getattr(self, "_text_positions", None)
        if cached is None or cached.text is not text or cached.platform != self._platform:
            cached = self._text_positions = _TextPositions(text, self._platform)
        return cached

    def _visible_text(self) -> str:
        # The control is read-only. Reuse the exact string supplied on redraw
        # instead of copying a long recording for every seek or search.
        return self._session.view.text if getattr(self, "_session", None) else self._text.GetValue()

    def _caret_index(self, text: str) -> int:
        """The caret as a character index into the visible text."""
        return self._coordinates(text).to_text(self._text.GetInsertionPoint())

    def caret_cue_index(self) -> int:
        """Which cue the caret is in, however it got there."""
        caret = self._caret_index(self._visible_text())
        if getattr(self, "_session", None):
            return self._session.cue_index(caret)
        return cue_index_for_offset(self._offsets, self._cues, caret)

    def jump_to_caret(self) -> bool:
        """Play from the line the caret is on. True when playback moved."""
        if self._seek_to_ms is None:
            self._announce("There is nothing playing to move, so this line cannot be played from.")
            return False
        if getattr(self, "_session", None):
            ms = self._session.time_at(self._current())
        else:
            index = self.caret_cue_index()
            ms = self._cues[index].start_ms if index >= 0 else None
        if ms is None:
            self._announce("Move to a timed line of the transcript first.")
            return False
        if not self._seek_to_ms(ms):
            self._announce("That position could not be played.")
            return False
        self._announce(f"Playing from {spoken_duration(ms)}.")
        return True

    def find(self, query: str = "", *, reverse: bool = False) -> int:
        """Find in the visible text. Keep offsets in the original Unicode string."""
        query = query or self._ask_for_query()
        if not query:
            return -1
        self._query = query
        text = self._visible_text()
        pattern = re.compile(re.escape(query), re.IGNORECASE)
        caret = self._caret_index(text)
        if self._text.GetStringSelection():
            selection = getattr(self._text, "GetSelection", lambda: ())()
            if selection:
                caret = self._coordinates(text).to_text(min(selection))
        wrapped = ""
        if reverse:
            match = None
            last = None
            for hit in pattern.finditer(text):
                if hit.start() < caret:
                    match = hit
                last = hit
            if match is None:
                wrapped = "Searched from the end. "
                match = last
        else:
            match = pattern.search(text, caret + 1)
            if match is None:
                match = pattern.search(text)
                wrapped = "Searched from the beginning. "
        if match is None:
            self._announce(f"{query} was not found in this view.")
            return -1
        offset = match.start()
        start = self._coordinates(text).to_control(offset)
        end = self._coordinates(text).to_control(match.end())
        self._text.SetInsertionPoint(start)
        self._text.SetSelection(start, end)
        self._text.ShowPosition(start)
        if getattr(self, "_session", None):
            index = self._session.cue_index(offset)
            said = (
                self._session.where(offset)
                if self._session.position(offset) is not None
                else "Found."
            )
        else:
            index = cue_index_for_offset(self._offsets, self._cues, offset)
            said = f"Found at {describe_position(self._cues[index])}." if index >= 0 else "Found."
        self._announce(wrapped + said)
        return index

    def _ask_for_query(self) -> str:
        return (
            prompt_for_text(
                self._dialog,
                "Find",
                "Find in transcript:",
                self._query,
                modal=self._show_modal_dialog,
            )
            or ""
        )

    def show_links(self) -> int:
        """List every web address in the transcript, to open or copy.

        A transcript is read-only prose in a text box, so an address in it was
        something to read out and retype. Ctrl+Shift+L, or the Links button.
        """
        from quill.core.text_links import find_links
        from quill.ui.link_list_dialog import LinkListDialog

        links = find_links(self._text.GetValue())
        if not links:
            self._announce("There are no web addresses in this transcript.")
            return 0
        LinkListDialog(
            self._dialog,
            links=links,
            title="Links in This Transcript",
            announce_cb=self._announce,
            show_modal_dialog=self._show_modal_dialog,
        ).show()
        return len(links)

    def copy(self) -> str:
        """Copy the selection, or the whole transcript when nothing is selected."""
        wx = self._wx
        selected = self._text.GetStringSelection()
        text = selected or self._text.GetValue()
        try:
            if not wx.TheClipboard.Open():
                self._announce("The clipboard is busy. Try Copy again.")
                return ""
            try:
                if not wx.TheClipboard.SetData(wx.TextDataObject(text)):
                    self._announce("The transcript could not be copied.")
                    return ""
            finally:
                wx.TheClipboard.Close()
        except Exception:  # noqa: BLE001 - a clipboard is never worth an exception
            self._announce("The transcript could not be copied.")
            return ""
        self._announce("Copied the selection." if selected else "Copied the visible transcript.")
        return text

    def suggested_filename(self, extension: str = "md") -> str:
        """``Show - Episode.md`` -- what the Save dialog should start with.

        A transcript lands in a folder among a hundred others and has to be
        recognisable there a month later, which "transcript.md" never is.
        """
        from quill.core.podcasts import transcript_export

        return transcript_export.safe_filename(self._show_title, self._title, extension=extension)

    def save_as(self) -> str:
        from quill.core.transcription.reader_store import recording_format
        from quill.ui.transcript_reader_save import save_as

        app = self._source_app if self._source_app == "QUILL Cast" else ""
        return save_as(
            self._dialog,
            self._session,
            self._announce,
            modal=self._show_modal_dialog,
            app=app,
            default=recording_format(app, "md") if app else "md",
        )

    def _quill_help(self) -> str:
        """Open in QUILL's F1 help: what it does here, in this app."""
        marks = ", and lists your bookmarks in it" if self._bookmarks else ""
        if not self._source_app:  # QUILL itself
            return (
                "Opens this transcript as a new, unsaved document, with the cursor "
                f"on the line you are reading. The document names the episode{marks}."
            )
        return (
            f"Saves this transcript in Documents, in the {self._source_app} folder, "
            "and opens it in QUILL with the cursor on the line you are reading. "
            f"The document names the episode and where you were{marks}."
        )

    def send_to_quill(self) -> bool:
        """Open the transcript as a QUILL document (FUX-02).

        The document is Save As's Markdown plus where it came from: the app,
        the moment the caret is on, and this episode's bookmarks. The host's
        callback receives it with its title and the line to open at; with no
        callback, the reader hands it over itself (Quill Radio).
        """
        if self._on_send_to_quill is None and not self._source_app:
            self._announce("Opening in QUILL is not available here.")
            return False
        from quill.core.editor_handoff import reader_document

        document, line = reader_document(
            self._session,
            self._current(),
            source_app=self._source_app or "QUILL",
            bookmarks=self._bookmarks,
        )
        if self._on_send_to_quill is not None:
            self._on_send_to_quill(
                document,
                kind="transcript",
                title=self._title,
                show=self._show_title,
                line=line,
                wrapped=True,
            )

            return True
        from quill.ui.editor_handoff import hand_to_editor

        hand_to_editor(
            document,
            filename=self.suggested_filename("md"),
            kind="the transcript",
            source_app=self._source_app,
            announce=self._announce,
            line=line,
        )
        return True
