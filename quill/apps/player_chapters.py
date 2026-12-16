"""Winamp-style chapter editing on Player's existing Chapters tree."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quill.core.media.player_chapters import ChapterDraft


class PlayerChapterMixin:
    _chapter_drafts: dict[Path, ChapterDraft] | None = None
    _saving_chapters = False
    _suggesting_chapters = False

    def _chapter_menu(self, parent: Any) -> None:
        import wx

        menu = wx.Menu()

        def action(label: str, callback: Any) -> None:
            ref = wx.NewIdRef()
            menu.Append(ref, label)
            self._keep_menu_ids(ref)
            self.frame.Bind(wx.EVT_MENU, lambda _e: callback(), id=ref)

        for label, command in (
            ("&Insert at Current Position", "insert"),
            ("&Rename...", "rename"),
            ("&Delete", "delete"),
            ("&Undo", "undo"),
            ("R&edo", "redo"),
        ):
            action(label, lambda command=command: self._edit_chapter(command))
        menu.AppendSeparator()
        action("Suggest from &Audio", lambda: self._suggest_chapters(False))
        action("Suggest from &Transcript...", lambda: self._suggest_chapters(True))
        action("&Save Chapters", lambda: self._edit_chapter("save"))
        parent.AppendSubMenu(menu, "Cha&pter Edits")

    def _chapter_keys(self, code: int, ctrl: bool, shift: bool, alt: bool) -> bool:
        import wx

        tree = getattr(self, "_chapter_tree", None)
        if shift or ctrl and alt or tree is None or not tree.HasFocus():
            return False
        if ctrl:
            command = {ord("Z"): "undo", ord("Y"): "redo", ord("S"): "save"}.get(code)
        elif alt:
            delta = {
                wx.WXK_UP: -250,
                wx.WXK_DOWN: 250,
                wx.WXK_PAGEUP: -5000,
                wx.WXK_PAGEDOWN: 5000,
            }.get(code)
            if delta is None:
                return False
            self._edit_chapter("move", delta)
            return True
        else:
            command = {wx.WXK_INSERT: "insert", wx.WXK_F2: "rename", wx.WXK_DELETE: "delete"}.get(
                code
            )
        if not command:
            return False
        self._edit_chapter(command)
        return True

    def _chapter_path(self) -> Path | None:
        item = getattr(self._player, "item", None)
        if item and item.local and not item.whole_book and not item.cue:
            return Path(item.path)
        return None

    def _chapter_state(self) -> ChapterDraft:
        from quill.core.media.player_chapter_files import cue_revision
        from quill.core.media.player_chapters import ChapterDraft
        from quill.core.media.player_edits import revision

        if self._saving_chapters or self._editing_tags or self._pending_tags:
            raise ValueError("Finish the pending file edit before editing chapters.")
        path = self._chapter_path()
        panel = self._player
        if not path or not panel.has_media() or panel.awaiting_audio:
            raise ValueError(
                "Open a local recording first. DAISY, folder books and imported CUE sheets "
                "keep their own chapters."
            )
        if self._chapter_drafts is None:
            self._chapter_drafts = {}
        if path not in self._chapter_drafts:
            self._chapter_drafts[path] = ChapterDraft(
                path, revision(path), panel.length_ms(), tuple(self._chapters), cue_revision(path)
            )
        state = self._chapter_drafts[path]
        tree = self._chapter_tree
        item = tree.GetSelection()
        if item and item.IsOk():
            self._select_chapter_index(state, tree.GetItemData(item))
        return state

    @staticmethod
    def _select_chapter_index(state: ChapterDraft, payload: Any) -> None:
        for i, c in enumerate(state.rows):
            if payload == ("seek", c.start_ms):
                state.focus = i
                return

    def _chapter_overlay(self) -> ChapterDraft | None:
        if not self._chapter_drafts:
            return None
        path = self._chapter_path()
        state = self._chapter_drafts.get(path) if path is not None else None
        if state and not state.changed:
            from quill.core.media.player_edits import revision

            # Once a clean draft is stale, show the newly loaded file's own markers.
            try:
                same = revision(state.path) == state.original
            except OSError:
                same = False
            if not same:
                del self._chapter_drafts[state.path]
                state = None
        if state:
            self._chapters = list(state.rows)
            self._player.set_chapters(self._chapters)
            self._chapter_nodes = [(c.title, ("seek", c.start_ms), 1) for c in state.rows]
        label = "Chapters (changed)" if state and state.changed else "Chapters"
        if self._notebook.GetPageText(0) != label:
            self._notebook.SetPageText(0, label)
        return state

    def _edit_chapter(self, command: str, delta: int = 0) -> None:
        from quill.core.speech.chapters import ChapterEditError

        try:
            state = self._chapter_state()
            if command == "save":
                if state.changed:
                    self._write_chapters([state])
                else:
                    self._announce("No chapter changes to save.")
                return
            if command == "insert":
                text = state.insert(self._player.playhead_ms())
            elif command == "rename":
                name = self._prompt_text("Rename Chapter", "Chapter &name:", state.selected().title)
                if name is None:
                    return
                text = state.rename(name)
            elif command == "delete":
                text = state.remove()
            elif command == "move":
                text = state.retime(delta)
            else:
                text = state.history(redo=command == "redo")
        except (OSError, ValueError, ChapterEditError) as exc:
            self._announce(str(exc))
            return
        self._display_draft()
        self._announce(text)

    def _display_draft(self) -> None:
        self._discard_mix()
        self._refresh_chapters()
        self._sync_skip_controls()
        if not self._chapter_tree.HasFocus():
            self._show_page(0)

    def _suggest_chapters(self, transcript: bool) -> None:
        import wx

        from quill.core.media.player_chapters import proposed

        if self._suggesting_chapters:
            self._announce("Player is already looking for chapters.")
            return
        try:
            state = self._chapter_state()
        except (OSError, ValueError) as exc:
            self._announce(str(exc))
            return
        document = None
        if transcript:
            with wx.FileDialog(
                self.frame,
                "Open Timed Transcript",
                wildcard="Timed transcripts|*.vtt;*.srt;*.json|All files|*.*",
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
            ) as dialog:
                if self._show_modal_dialog(dialog, "Open Timed Transcript") != wx.ID_OK:
                    return
                document = Path(dialog.GetPath())
        previous = state.rows
        self._suggesting_chapters = True
        self._announce("Looking for chapters on this computer.")

        def failed(_op: Any, error: BaseException) -> None:
            self._suggesting_chapters = False
            self._announce(f"Could not suggest chapters. {error}")

        def ready(_op: Any, rows: list[Any]) -> None:
            self._suggesting_chapters = False
            if (
                self._chapter_path() != state.path
                or self._saving_chapters
                or state.rows != previous
                or (self._chapter_drafts or {}).get(state.path) is not state
            ):
                self._announce("The recording or chapters changed. Run suggestions again.")
                return
            if not rows:
                self._announce("No chapter breaks found. Press Insert to add one.")
                return
            if (
                self._show_message_box(
                    f"Preview {len(rows)} suggested chapters in place of the current list? "
                    "Ctrl+Z undoes this. Only Save Chapters writes the file.",
                    "Preview Suggested Chapters",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                )
                != wx.YES
            ):
                return
            state.apply(rows, 0, "using suggested chapters")
            self._display_draft()
            self._announce(f"{len(rows)} suggestions. Enter previews, F2 renames, Ctrl+S saves.")

        self._task_manager.submit(
            "player-suggest-chapters",
            lambda **_: proposed(state.path, state.duration, document),
            on_success=ready,
            on_failure=failed,
        )

    def _dirty_chapters(self) -> list[ChapterDraft]:
        return [draft for draft in (self._chapter_drafts or {}).values() if draft.changed]

    def _chapters_allow_close(self, event: Any) -> bool:
        import wx

        if self._saving_chapters:
            if event.CanVeto():
                event.Veto()
                self._announce("Saving chapters. Close Player when the save finishes.")
                return False
            return True
        dirty = self._dirty_chapters()
        if not dirty or not event.CanVeto():
            return True
        reply = self._show_message_box(
            f"Save chapter changes in {len(dirty)} recording{'s' if len(dirty) > 1 else ''} "
            "before closing? Yes saves all changes. No discards them. Cancel keeps Player open.",
            "Save Chapter Changes",
            wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION,
        )
        if reply == wx.NO:
            return True
        event.Veto()
        if reply == wx.YES:
            self._write_chapters(dirty, closing=True)
        return False

    def _write_chapters(self, states: list[ChapterDraft], *, closing: bool = False) -> None:
        from quill.core.media.player_chapter_files import save_chapters

        if self._saving_chapters or self._editing_tags or self._pending_tags:
            self._announce("Finish the pending file edit before saving chapters.")
            return
        panel = self._player
        active = next((d for d in states if d.path == self._chapter_path()), None)
        item = panel.item if active and panel.has_media() else None
        position = panel.playhead_ms() if item else 0
        playing = bool(item and panel.is_playing())
        if item:
            self._save_resume()
            self._discard_mix()
            self._cancel_fade()
            try:
                panel.shutdown()
            except OSError as exc:
                self._announce(f"Could not release the recording. {exc}")
                return
        self._saving_chapters = True
        self.frame.Enable(False)
        self._announce("Saving chapters.")

        def save(**_: Any) -> tuple[list[Any], list[str]]:
            completed = []
            errors = []
            for state in states:
                try:
                    completed.append((state, save_chapters(state)))
                except Exception as exc:  # noqa: BLE001 - give each failed file its own result
                    errors.append(f"{state.path.name}: {exc}")
            return completed, errors

        def finish(_op: Any, result: tuple[list[Any], list[str]]) -> None:
            completed, errors = result
            self._saving_chapters = False
            self.frame.Enable(True)
            for state, saved in completed:
                state.original = saved.original
                state.cue_original = saved.cue_original
                state.saved = state.rows = saved.rows
            if item and active and self._chapter_path() == active.path:
                self._reopen_edited(item, position, playing, list(active.rows))
                self._refresh_chapters()
                self._chapter_tree.SetFocus()
            if errors:
                self._announce("Some chapters could not be saved. Your changes are still here.")
                self._show_report("Chapter Save Results", "\n".join(errors), "&Files to check:")
                return
            self._announce(" ".join(saved.message() for _, saved in completed))
            if closing:
                self.frame.Close()

        try:
            self._task_manager.submit(
                "player-save-chapters",
                save,
                safe_to_cancel=False,
                on_success=finish,
                on_failure=lambda op, exc: finish(op, ([], [str(exc)])),
            )
        except RuntimeError as exc:
            if not self._saving_chapters:
                raise
            finish(None, ([], [str(exc)]))
