"""The Chapter List: one window for an episode's chapters (Podcast PR 5).

It replaces Cast's modal Chapters dialog. It is a peer window, so it stays open
and follows playback instead of blocking it, and it is built over
:mod:`quill.core.podcasts.chapter_list`, which owns what a row says and what each
verb does.

* Each row reads "Listener mail, 12:34, 6 minutes 30 seconds, 3 of 12", with
  ", playing" and ", heard" added in words, never colour.
* **Enter** (or a double click) plays from the start of the chapter. Typing a
  title jumps to it.
* **Several chapters** can be selected with Shift and Ctrl and acted on together
  (mark heard, copy).
* The **context menu** (Applications key, Shift+F10 or right click) has Play,
  Skip, Share and Details groups. Transcript, AI and audio verbs arrive with the
  transcript, summary and clip work (podcast PRs 6, 7 and 8) and are not offered
  until they exist.
* The list follows playback: the "playing" mark moves, the selection does not.

GATE-13: nothing is announced on focus; the list is what the reader reads.
Announcements here are outcomes only ("Looping Listener mail").
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import wx

from quill.core.podcasts import chapter_list as cl
from quill.ui.dpi import dip_size

__all__ = ["ChapterListSource", "ChapterListWindow"]

_TICK_MS = 500


@dataclass(slots=True)
class ChapterListSource:
    """What the window needs from whoever plays: Cast, Radio or a test."""

    episode_title: str
    chapters: Callable[[], list[Any]]
    position_ms: Callable[[], int]
    duration_ms: Callable[[], int]
    #: Seek the playing episode (or start it, if it is not the one playing).
    play_from: Callable[[int], None]
    announce: Callable[[str], None]
    #: Pause playback (the end of a "this chapter only" play).
    pause: Callable[[], None] = lambda: None
    #: Whether this is the episode that is playing now.
    is_playing: Callable[[], bool] = lambda: True
    episode_url: str = ""
    source_label: str = ""
    #: A ``ChapterSkipState`` for the playing episode, or ``None``.
    skip_state: Any = None
    show_modal: Callable[[Any, str], int] | None = None
    extras: dict[str, Any] = field(default_factory=dict)
    #: The episode's audio file on disk, or "" (streamed, not downloaded).
    audio_path: Callable[[], str] = lambda: ""
    podcast_title: str = ""
    show_id: str = ""
    episode_guid: str = ""
    #: The episode's own transcript cues, if it has any.
    cues: Callable[[], list[Any]] = lambda: []
    transcribe: Callable[[cl.ChapterRow], None] | None = None
    #: Run slow work off the UI thread: ``submit(name, fn)``; None uses a thread.
    submit: Callable[..., Any] | None = None
    #: The file-name pattern for saved chapters.
    file_pattern: Callable[[], str] = lambda: "{podcast} - {episode} - {chapter}"
    #: Whether AI help is switched on; the AI menu is only offered when it is.
    ai_on: Callable[[], bool] = lambda: False
    #: ``ai_ask(prompt, on_answer)`` sends through Cast's shared AI; False if it may not run.
    ai_ask: Callable[[str, Callable[[str], None]], bool] | None = None
    #: Show an answer in the app's answer window: ``show_answer(title, text)``.
    show_answer: Callable[[str, str], None] | None = None
    #: "short" or "medium".
    summary_length: Callable[[], str] = lambda: "short"


class ChapterListWindow:
    """A peer window listing the chapters; see the module docstring."""

    TITLE = "Chapter List"
    MENU_TITLE = "C&hapters"

    def __init__(self, parent: Any, *, source: ChapterListSource) -> None:
        self._source = source
        self._session = cl.ChapterSession()
        self._rows: list[cl.ChapterRow] = []
        self._chapters: list[Any] = []
        self._shown: list[str] = []
        self.frame = wx.Frame(parent, title="Chapter List", size=dip_size(parent, 560, 520))
        self.frame.SetMinSize(dip_size(self.frame, 420, 360))
        panel = wx.Panel(self.frame, style=wx.TAB_TRAVERSAL)
        root = wx.BoxSizer(wx.VERTICAL)
        self._caption = wx.StaticText(panel, label="&Chapters:")
        root.Add(self._caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        self.list = wx.ListBox(panel, style=wx.LB_EXTENDED)
        self.list.SetHelpText(
            "This episode's chapters, title first and then the time. Enter plays from "
            "the start of the selected chapter. Type a title to jump to it. Shift and "
            "Ctrl select several. The Applications key opens the menu of things to do "
            "with the chapter. The list follows playback without moving your place."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.ALL, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._play_btn = wx.Button(panel, label="&Play")
        self._play_btn.SetHelpText("Plays from the start of the selected chapter.")
        close_btn = wx.Button(panel, label="Close")
        close_btn.SetHelpText("Closes the chapter list and returns to where you were.")
        row.Add(self._play_btn, 0, wx.RIGHT, 6)
        row.AddStretchSpacer()
        row.Add(close_btn)
        root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        panel.SetSizer(root)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(panel, 1, wx.EXPAND)
        self.frame.SetSizer(sizer)
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(self.frame, close_btn, modeless=True)

        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self.play_selected())
        self.list.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.list.Bind(wx.EVT_CONTEXT_MENU, self._on_context_menu)
        self._play_btn.Bind(wx.EVT_BUTTON, lambda _e: self.play_selected())
        self._timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, lambda _e: self.tick(), self._timer)
        self.frame.Bind(wx.EVT_CLOSE, self._on_close_event)
        self.refresh()
        self.frame.CentreOnParent()

    # -- the peer-window contract ---------------------------------------------

    def focus_target(self) -> Any:
        return self.list

    def menu_rows(self) -> list[tuple[str, Callable[[], None]]]:
        return []

    def retarget(self, source: ChapterListSource) -> None:
        """Show another episode's chapters in this same window."""
        self._source = source
        self._session = cl.ChapterSession()
        self.refresh()

    def refresh(self) -> None:
        """Re-read the chapters and redraw, keeping the selection by place."""
        self.frame.SetTitle(self._title())
        if not self._timer.IsRunning():
            self._timer.Start(_TICK_MS)
        self._chapters = list(self._source.chapters() or [])
        self._rows = cl.chapter_bounds(self._chapters, self._duration())
        self._caption.SetLabel(
            f"&Chapters ({len(self._rows)}) -- {self._source.source_label}:"
            if self._source.source_label
            else f"&Chapters ({len(self._rows)}):"
        )
        selected = list(self.list.GetSelections())
        texts = self._texts()
        self.list.Set(texts)
        self._shown = texts
        for index in selected:
            if 0 <= index < len(texts):
                self.list.SetSelection(index)
        if not selected and texts:
            self.list.SetSelection(max(0, self._playing_index()))
        self._play_btn.Enable(bool(texts))

    def _title(self) -> str:
        return f"Chapter List -- {self._source.episode_title}"

    def _duration(self) -> int:
        try:
            return max(0, int(self._source.duration_ms()))
        except Exception:  # noqa: BLE001 - nothing loaded, or no length yet
            return 0

    def _position(self) -> int:
        try:
            return max(0, int(self._source.position_ms()))
        except Exception:  # noqa: BLE001
            return 0

    def _playing_index(self) -> int:
        if not self._source.is_playing():
            return -1
        position = self._position()
        current = -1
        for row in self._rows:
            if row.start_ms <= position:
                current = row.index
        return current

    def _texts(self) -> list[str]:
        playing = self._playing_index()
        return [
            cl.row_text(row, playing=row.index == playing, heard=row.index in self._session.heard)
            for row in self._rows
        ]

    # -- following playback -----------------------------------------------------

    def tick(self) -> None:
        """Move the playing mark and honour a bounded play; never moves the selection."""
        if not self._rows:
            return
        position = self._position()
        if self._source.is_playing():
            self._session.note_position(self._rows, position)
            action = self._session.tick(position)
            if action == "loop" and self._session.range is not None:
                self._source.play_from(self._session.range[0])
            elif action == "stop":
                self._source.pause()
        texts = self._texts()
        for index, text in enumerate(texts):
            if index < len(self._shown) and self._shown[index] != text:
                self.list.SetString(index, text)
        self._shown = texts

    # -- verbs ----------------------------------------------------------------------

    def selected_rows(self) -> list[cl.ChapterRow]:
        return [self._rows[i] for i in self.list.GetSelections() if 0 <= i < len(self._rows)]

    def _say(self, text: str) -> None:
        self._source.announce(text)

    def play_selected(self) -> None:
        rows = self.selected_rows()
        if not rows:
            return
        self._session.clear_range()
        self._source.play_from(rows[0].start_ms)
        self._say(f"Playing {rows[0].title}")

    def play_only(self, *, loop: bool = False) -> None:
        rows = self.selected_rows()
        if not rows:
            return
        row = rows[0]
        if row.end_ms <= row.start_ms:
            self._say("This chapter's end is not known, so it cannot be bounded.")
            return
        self._source.play_from(self._session.play_only(row, loop=loop))
        self._say(f"{'Looping' if loop else 'Playing only'} {row.title}")

    def replay_last_30(self) -> None:
        self._source.play_from(self._session.replay_target(self._position()))
        self._say("Replaying the last 30 seconds")

    def skip_now(self) -> None:
        rows = self.selected_rows()
        if not rows:
            return
        row = rows[0]
        if row.index != self._playing_index() or row.end_ms <= row.start_ms:
            self._say(f"{row.title} is not the chapter playing.")
            return
        self._session.clear_range()
        self._source.play_from(row.end_ms)
        self._say(f"Skipped {row.title}")

    def toggle_skip_marks(self) -> None:
        state = self._source.skip_state
        rows = self.selected_rows()
        if state is None or not rows:
            self._say("Skipping is only offered for the episode that is playing.")
            return
        now = [state.toggle(row.index) for row in rows]
        if len(rows) == 1:
            self._say(
                f"Skipping {rows[0].title}" if now[0] else f"No longer skipping {rows[0].title}"
            )
        else:
            self._say(f"{sum(now)} chapters will be skipped; {len(now) - sum(now)} will not.")

    def clear_skip_marks(self) -> None:
        state = self._source.skip_state
        if state is None:
            self._say("Skipping is only offered for the episode that is playing.")
            return
        state.clear()
        self._say("No chapters are being skipped")

    def mark_heard(self, heard: bool) -> None:
        rows = self.selected_rows()
        if not rows:
            return
        self._session.mark_heard([row.index for row in rows], heard)
        self.tick()
        what = rows[0].title if len(rows) == 1 else f"{len(rows)} chapters"
        self._say(f"{what} marked {'heard' if heard else 'not heard'}")

    def _copy(self, text: str, said: str) -> None:
        if not text:
            self._say("There is nothing to copy.")
            return
        if not wx.TheClipboard.Open():
            self._say("The clipboard is busy; nothing was copied.")
            return
        try:
            wx.TheClipboard.SetData(wx.TextDataObject(text))
        finally:
            wx.TheClipboard.Close()
        self._say(said)

    def copy_title_and_time(self) -> None:
        rows = self.selected_rows()
        self._copy("\n".join(cl.copy_text(r) for r in rows), f"Copied {len(rows)} chapter(s).")

    def copy_link(self) -> None:
        rows = self.selected_rows()
        if not rows:
            return
        row = rows[0]
        link = cl.chapter_link(self._source.episode_url, row, self._chapters[row.index])
        self._copy(link, f"Copied the link at {row.title}.")

    def show_details(self) -> None:
        rows = self.selected_rows()
        if not rows:
            return
        text = cl.details_text(rows[0], self._chapters[rows[0].index])
        dialog = wx.MessageDialog(self.frame, text, "Chapter Details", wx.OK)
        try:
            self._show(dialog, "Chapter Details")
        finally:
            dialog.Destroy()

    def _show(self, dialog: Any, title: str) -> int:
        if self._source.show_modal is not None:
            return int(self._source.show_modal(dialog, title))
        from quill.ui.dialog_contract import show_modal_dialog

        return int(show_modal_dialog(dialog, title, announce=self._source.announce))

    # -- keys and menu -------------------------------------------------------------

    def _on_key(self, event: Any) -> None:
        key = event.GetKeyCode()
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and not event.HasAnyModifiers():
            self.play_selected()
            return
        if key == wx.WXK_ESCAPE:
            from quill.ui.podcasts.chapter_list_actions import cancel_job

            if cancel_job(self):
                return
        event.Skip()

    def _on_context_menu(self, _event: Any) -> None:
        if not self.selected_rows():
            return
        menu = self.build_menu()
        self.list.PopupMenu(menu)
        menu.Destroy()

    def build_menu(self) -> Any:
        """The context menu. Each group is a submenu; every item has a letter."""
        many = len(self.selected_rows()) > 1
        menu = wx.Menu()
        play = wx.Menu()
        self._item(play, "Play From &Here", self.play_selected)
        self._item(play, "Play This Chapter &Only", self.play_only, enabled=not many)
        self._item(play, "&Loop This Chapter", lambda: self.play_only(loop=True), enabled=not many)
        self._item(play, "&Replay the Last 30 Seconds", self.replay_last_30)
        menu.AppendSubMenu(play, "&Play")
        skip = wx.Menu()
        self._item(skip, "Skip This Chapter &Now", self.skip_now, enabled=not many)
        self._item(skip, "Skip While &Playing", self.toggle_skip_marks)
        self._item(skip, "Stop Skipping &Any", self.clear_skip_marks)
        self._item(skip, "Mark &Heard", lambda: self.mark_heard(True))
        self._item(skip, "Mark N&ot Heard", lambda: self.mark_heard(False))
        menu.AppendSubMenu(skip, "&Skip")
        share = wx.Menu()
        self._item(share, "Copy &Title and Time", self.copy_title_and_time)
        self._item(share, "Copy &Link at This Time", self.copy_link, enabled=not many)
        menu.AppendSubMenu(share, "S&hare")
        self._build_work_menus(menu, many)
        self._item(menu, "&Details...", self.show_details, enabled=not many)
        return menu

    def _build_work_menus(self, menu: Any, many: bool) -> None:
        """Transcript and Audio: the verbs that make something from a chapter's sound."""
        from quill.core.podcasts import chapter_audio as ca
        from quill.ui.podcasts import chapter_list_actions as act

        rows = self.selected_rows()
        first = rows[0] if rows else None
        transcript = wx.Menu()
        self._item(
            transcript,
            "&Make a Transcript of This Chapter...",
            lambda: first and act.make_transcript(self, first),
            enabled=not many,
        )
        self._item(
            transcript,
            "&Copy This Chapter's Transcript",
            lambda: first and act.copy_transcript(self, first),
            enabled=not many,
        )
        menu.AppendSubMenu(transcript, "&Transcript")
        audio = wx.Menu()
        self._item(
            audio,
            "Save as &MP3...",
            lambda: act.save_chapters(self, rows, fmt=ca.FORMAT_MP3),
        )
        self._item(
            audio,
            "Save in the &Original Format...",
            lambda: act.save_chapters(self, rows, fmt=ca.FORMAT_ORIGINAL),
        )
        self._item(
            audio,
            "&Join the Selected Chapters into One File...",
            lambda: act.save_chapters(self, rows, fmt=ca.FORMAT_MP3, join=True),
            enabled=many,
        )
        menu.AppendSubMenu(audio, "&Audio")
        if self._source.ai_on():
            self._build_ai_menu(menu, many, rows, first)

    def _build_ai_menu(self, menu: Any, many: bool, rows: list[Any], first: Any) -> None:
        """AI: only offered when AI help is on; every answer is the AI's, and says so."""
        from quill.ui.podcasts import chapter_list_ai as ai

        sub = wx.Menu()
        self._item(sub, "&Summarise the Selected Chapters", lambda: ai.summarise(self, rows))
        self._item(
            sub,
            "Summarise the &Whole Episode",
            lambda: ai.summarise(self, list(self._rows)),
        )
        self._item(
            sub,
            "&Ask About This Chapter...",
            lambda: first and ai.ask_about(self, first),
            enabled=not many,
        )
        self._item(
            sub,
            "S&uggest Titles for Untitled Chapters",
            lambda: ai.suggest_titles(self, rows),
        )
        menu.AppendSubMenu(sub, "A&I")

    def _item(
        self, menu: Any, label: str, handler: Callable[[], None], *, enabled: bool = True
    ) -> None:
        item = menu.Append(wx.ID_ANY, label)
        item.Enable(enabled)
        menu.Bind(wx.EVT_MENU, lambda _e: handler(), item)

    def _on_close_event(self, event: Any) -> None:
        self._timer.Stop()
        event.Skip()
