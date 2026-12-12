"""The Clips window: every clip made from an episode, and what to do with each (PR 8).

A peer window (``peer_window.open_peer``). It lists the clips of the episode that
is playing, or, with **All Clips**, of the whole library, title first and then the
time ("Listener mail, 18:30, 45 seconds"). The Applications key opens the verbs:
play, loop, edit, save the audio (MP3, or the original format), copy the
transcript, copy the quote with credit, copy the link at that time, delete.
Saving writes exactly the range and fades Preview plays
(:class:`~quill.core.podcasts.clips.ClipRender`).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import wx

from quill.core.media.timecode import format_timecode
from quill.core.podcasts import chapter_audio as ca
from quill.core.podcasts import clips as cl
from quill.ui.dpi import dip_size

__all__ = ["ClipsWindow", "open_clips"]


def _row(clip: cl.Clip) -> str:
    return f"{clip.title}, {format_timecode(clip.start_ms)}, {cl.spoken_length(clip.length_ms)}"


class ClipsWindow:
    TITLE = "Clips"
    MENU_TITLE = "C&lips"

    def __init__(self, parent: Any, *, host: Any) -> None:
        self._host = host
        self._all = False
        self._shown: list[cl.Clip] = []
        self.job: Any = None
        self._source = SimpleNamespace(submit=self._submitter())
        self.frame = wx.Frame(parent, title="Clips", size=dip_size(parent, 560, 460))
        self.frame.SetMinSize(dip_size(self.frame, 400, 320))
        panel = wx.Panel(self.frame, style=wx.TAB_TRAVERSAL)
        root = wx.BoxSizer(wx.VERTICAL)
        self._caption = wx.StaticText(panel, label="&Clips:")
        root.Add(self._caption, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        self.list = wx.ListBox(panel, style=wx.LB_EXTENDED)
        self.list.SetHelpText(
            "The clips you have made, title first and then the time and length. Enter "
            "plays the selected clip. The Applications key opens what you can do with it: "
            "loop, edit, save the audio, copy the transcript, the quote or the link, delete."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.ALL, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._play_btn = wx.Button(panel, label="&Play")
        self._play_btn.SetHelpText("Plays the selected clip, then returns to where you were.")
        self._scope_btn = wx.Button(panel, label="&All Clips")
        self._scope_btn.SetHelpText(
            "Switches between the clips of the playing episode and every clip you have made."
        )
        close_btn = wx.Button(panel, label="Close")
        close_btn.SetHelpText("Closes the clips window.")
        row.Add(self._play_btn, 0, wx.RIGHT, 6)
        row.Add(self._scope_btn, 0, wx.RIGHT, 6)
        row.AddStretchSpacer()
        row.Add(close_btn)
        root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        panel.SetSizer(root)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(panel, 1, wx.EXPAND)
        self.frame.SetSizer(sizer)
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(self.frame, close_btn, modeless=True)
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self.play())
        self.list.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.list.Bind(wx.EVT_CONTEXT_MENU, self._on_context_menu)
        self._play_btn.Bind(wx.EVT_BUTTON, lambda _e: self.play())
        self._scope_btn.Bind(wx.EVT_BUTTON, lambda _e: self.toggle_scope())
        self.refresh()
        self.frame.CentreOnParent()

    # -- the peer-window contract ---------------------------------------------

    def focus_target(self) -> Any:
        return self.list

    def menu_rows(self) -> list[tuple[str, Callable[[], None]]]:
        return []

    def _submitter(self) -> Any:
        manager = getattr(self._host, "_task_manager", None)
        return (lambda name, fn: manager.submit(name, fn)) if manager is not None else None

    def _say(self, text: str) -> None:
        self._host._announce(text)

    def refresh(self) -> None:
        from quill.ui.podcasts.clip_host import store

        clips = store(self._host).clips
        if not self._all:
            state = getattr(getattr(self._host, "_podcast_controller", None), "state", None)
            key = (getattr(state, "show_id", None), getattr(state, "episode_guid", None))
            clips = [c for c in clips if (c.show_id, c.episode_guid) == key]
        self._shown = sorted(clips, key=lambda c: (c.show_id, c.episode_guid, c.start_ms))
        selected = list(self.list.GetSelections())
        self.list.Set([_row(c) for c in self._shown])
        for index in selected:
            if 0 <= index < len(self._shown):
                self.list.SetSelection(index)
        if not selected and self._shown:
            self.list.SetSelection(0)
        scope = "every episode" if self._all else "this episode"
        self._caption.SetLabel(f"&Clips ({len(self._shown)}) from {scope}:")
        self._scope_btn.SetLabel("This &Episode" if self._all else "&All Clips")
        self._play_btn.Enable(bool(self._shown))

    def toggle_scope(self) -> None:
        self._all = not self._all
        self.refresh()
        self._say("Showing every clip" if self._all else "Showing this episode's clips")

    # -- selection ------------------------------------------------------------

    def selected(self) -> list[cl.Clip]:
        return [self._shown[i] for i in self.list.GetSelections() if i < len(self._shown)]

    def _one(self) -> cl.Clip | None:
        chosen = self.selected()
        return chosen[0] if chosen else None

    def _resolve(self, clip: cl.Clip) -> tuple[Any, Any] | None:
        show = self._host._podcast_library.find_show(clip.show_id)
        episode = show.find_episode(clip.episode_guid) if show is not None else None
        return (show, episode) if show is not None and episode is not None else None

    def _playing(self, clip: cl.Clip) -> bool:
        state = getattr(getattr(self._host, "_podcast_controller", None), "state", None)
        return (getattr(state, "show_id", None), getattr(state, "episode_guid", None)) == (
            clip.show_id,
            clip.episode_guid,
        )

    # -- keys and menu ----------------------------------------------------------

    def _on_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_RETURN and not event.HasAnyModifiers():
            self.play()
        elif event.GetKeyCode() == wx.WXK_DELETE and not event.HasAnyModifiers():
            self.delete()
        else:
            event.Skip()

    def _on_context_menu(self, _event: Any) -> None:
        menu = self.build_menu()
        self.list.PopupMenu(menu)
        menu.Destroy()

    def build_menu(self) -> Any:
        menu = wx.Menu()
        many = len(self.selected()) != 1
        for label, handler, single in (
            ("&Play", self.play, True),
            ("&Loop", lambda: self.play(loop=True), True),
            ("&Edit...", self.edit, True),
            ("Save as &MP3...", lambda: self.save(ca.FORMAT_MP3), False),
            ("Save in the &Original Format...", lambda: self.save(ca.FORMAT_ORIGINAL), False),
            ("Copy the &Transcript", self.copy_transcript, True),
            ("Copy the &Quote", self.copy_quote, True),
            ("Copy the Lin&k", self.copy_link, True),
            ("Post to Masto&don...", self.post, True),
            ("&Delete", self.delete, False),
        ):
            item = menu.Append(wx.ID_ANY, label)
            item.Enable(not (single and many) and bool(self.selected()))
            menu.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), item)
        return menu

    # -- verbs -----------------------------------------------------------------

    def play(self, *, loop: bool = False) -> None:
        clip = self._one()
        if clip is None:
            return
        if not self._playing(clip):
            self._say("Play this episode first; a clip plays inside the episode that is playing.")
            return
        from quill.ui.podcasts.clip_host import preview, stop_preview

        stop_preview(self._host, quiet=True)
        preview(self._host, clip, loop=loop)

    def edit(self) -> None:
        clip = self._one()
        if clip is None:
            return
        pair = self._resolve(clip)
        if pair is None or not self._playing(clip):
            self._say("Play this episode first; the editor plays the edges as you move them.")
            return
        from quill.ui.podcasts.clip_editor_dialog import edit_clip
        from quill.ui.podcasts.clip_host import Context, store

        ctx = Context(self._host, self._host._podcast_controller, *pair)
        edited = edit_clip(ctx, clip)
        if edited is not None:
            store(self._host).update(edited)
            self.refresh()
            self._say(f"Saved {edited.title}, {cl.spoken_length(edited.length_ms)}")

    def delete(self) -> None:
        from quill.ui.podcasts.clip_host import store

        chosen = self.selected()
        if not chosen:
            return
        if not self._confirm_delete(chosen):
            self._say("Nothing deleted")
            return
        for clip in chosen:
            store(self._host).remove(clip.id)
        self.refresh()
        self._say(f"Deleted {len(chosen)} clip{'s' if len(chosen) != 1 else ''}")

    def _confirm_delete(self, chosen: list[cl.Clip]) -> bool:
        """Deleting clips cannot be undone, and Delete sits one key from Ctrl+A."""
        from quill.ui.dialog_contract import show_message_box

        what = f"Delete {chosen[0].title}?" if len(chosen) == 1 else f"Delete {len(chosen)} clips?"
        answer = show_message_box(
            f"{what} The audio is not touched; only the clip marks are removed, "
            "and this cannot be undone.",
            "Delete Clips",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self.frame,
            announce=self._say,
        )
        return bool(answer == wx.YES)

    def _copy(self, text: str, said: str) -> None:
        if not text:
            self._say("There is nothing to copy.")
            return
        if wx.TheClipboard.Open():
            try:
                wx.TheClipboard.SetData(wx.TextDataObject(text))
            finally:
                wx.TheClipboard.Close()
            self._say(said)

    def _words(self, clip: cl.Clip) -> str:
        from quill.ui.podcasts.chapter_list_open import _episode_cues

        cues = ca.cues_between(
            _episode_cues(clip.show_id, clip.episode_guid), clip.start_ms, clip.end_ms
        )
        return " ".join(c.text for c in cues)

    def copy_transcript(self) -> None:
        clip = self._one()
        if clip is not None:
            words = self._words(clip)
            self._copy(words, f"Copied the transcript of {clip.title}.")

    def copy_quote(self) -> None:
        clip = self._one()
        pair = self._resolve(clip) if clip is not None else None
        if clip is None or pair is None:
            return
        quote = cl.clip_quote(clip, str(pair[0].title), str(pair[1].title), self._words(clip))
        self._copy(quote, f"Copied the quote from {clip.title}.")

    def copy_link(self) -> None:
        clip = self._one()
        pair = self._resolve(clip) if clip is not None else None
        if clip is None or pair is None:
            return
        link = cl.clip_link(str(getattr(pair[1], "link", "") or ""), clip)
        self._copy(link, f"Copied the link at {format_timecode(clip.start_ms)}.")

    def post(self) -> None:
        clip = self._one()
        if clip is not None:
            from quill.ui.podcasts.clip_post_flow import post_clip

            post_clip(self, clip)

    def _show(self, dialog: Any, name: str) -> int:
        from quill.ui.dialog_contract import show_modal_dialog

        return int(show_modal_dialog(dialog, name))

    # -- saving audio ------------------------------------------------------------

    def save(self, fmt: str) -> None:
        """Save the selected clips as files, cut with Preview's own range and fades."""
        from quill.ui.podcasts import chapter_list_actions as act
        from quill.ui.podcasts.clip_host import render_for

        chosen = self.selected()
        if not chosen:
            return
        pairs = [(c, self._resolve(c)) for c in chosen]
        usable = [(c, p) for c, p in pairs if p is not None and p[1].downloaded_path]
        if not usable or not all(Path(p[1].downloaded_path).is_file() for _c, p in usable):
            self._say("Download the episode first; a clip is cut from the saved file.")
            return
        folder = self._ask_target(usable, fmt)
        if folder is None:
            return

        replace = len(usable) == 1 and folder[usable[0][0].id].exists()

        def work(job: Any) -> list[Path]:
            done: list[Path] = []
            for step, (clip, pair) in enumerate(usable, 1):
                if job.cancel.is_set():
                    raise ca.ChapterAudioError("Cancelled.")
                show, episode = pair
                render = render_for(clip, int(float(episode.duration_seconds or 0) * 1000))
                target = folder[clip.id]
                tags = ca.ChapterTags(str(show.title), str(episode.title), clip.title)
                act._say_later(self, f"Saving clip {step} of {len(usable)}: {clip.title}.")
                done.append(
                    ca.save_cut(
                        Path(episode.downloaded_path),
                        target,
                        render.start_ms,
                        render.end_ms,
                        fmt=fmt,
                        tags=tags,
                        audio_filter=render.audio_filter(),
                        replace=replace,
                    )
                )
            return done

        act._spawn(
            self,
            "clip-audio",
            work,
            lambda paths: self._say(
                f"Saved {paths[0].name}." if len(paths) == 1 else f"Saved {len(paths)} clips."
            ),
        )

    def _ask_target(self, usable: list[Any], fmt: str) -> dict[str, Path] | None:
        from quill.ui.podcasts.chapter_list_actions import _ext

        names = {
            c.id: ca.chapter_file_name(
                ca.DEFAULT_PATTERN,
                podcast=str(p[0].title),
                episode=str(p[1].title),
                chapter=c.title,
                ext=_ext(Path(p[1].downloaded_path), fmt),
            )  # fmt: skip
            for c, p in usable
        }
        from quill.ui.dialog_contract import show_modal_dialog

        if len(usable) == 1:
            clip = usable[0][0]
            dialog: Any = wx.FileDialog(
                self.frame,
                "Save the clip as",
                defaultFile=names[clip.id],
                style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            )
            try:
                if show_modal_dialog(dialog, "Save Clip") != wx.ID_OK:
                    return None
                return {clip.id: Path(dialog.GetPath())}
            finally:
                dialog.Destroy()
        dialog = wx.DirDialog(self.frame, "Save the clips in which folder?")
        try:
            if show_modal_dialog(dialog, "Save Clips") != wx.ID_OK:
                return None
            return {cid: Path(dialog.GetPath()) / name for cid, name in names.items()}
        finally:
            dialog.Destroy()


def open_clips(host: Any) -> Any:
    from quill.ui.podcasts.peer_window import open_peer

    return open_peer(host, "_clips_window", lambda _owner: ClipsWindow(host.frame, host=host))
