"""The Play Queue dialog: an ordered, accessibly-reorderable episode list.

Reordering offers both the single-slot nudge (Move Up / Move Down) and
mark-and-move (Mark for Move, then Move Marked Above / Below the selection)
-- the same pattern Interactive Rebase's commit list uses, because nudging
an item twenty slots one press at a time is keyboard-hostile. Stale slots
(an unsubscribed show, a pruned episode) display as such and are skipped at
play time; they never crash anything.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.podcasts import queue as queue_ops
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size
from quill.ui.podcasts import queue_catch_up, queue_row_context
from quill.ui.podcasts.play_queue_view import QueueView


class PlayQueueDialog:
    """Play/reorder/remove queued episodes; ``show()`` blocks modally."""

    def __init__(
        self,
        parent: object,
        *,
        library: PodcastLibrary,
        announce_cb: Callable[[str], None] | None = None,
        on_library_changed: Callable[[], None] | None = None,
        on_play: Callable[[PodcastShow, PodcastEpisode], None] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._library = library
        self._announce = announce_cb or (lambda _m: None)
        self._on_library_changed = on_library_changed or (lambda: None)
        self._on_play = on_play
        self._marked_index: int | None = None
        #: A whole group picked up by its heading (earshot.md E10): its slots.
        self._marked_group: list[Any] | None = None

        self.dialog = wx.Dialog(
            parent, title="Play Queue", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 560, 420))
        root = wx.BoxSizer(wx.VERTICAL)

        group_row = wx.BoxSizer(wx.HORIZONTAL)
        group_row.Add(
            wx.StaticText(self.dialog, label="&Group by:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self._group_choice = wx.Choice(
            self.dialog, choices=["Nothing", "Podcast", "Library folder"]
        )
        self._group_choice.SetName(
            "How the queue is read. Grouping never changes the play order, only how it is listed."
        )
        self._group_choice.SetSelection(self._group_index())
        group_row.Add(self._group_choice, 1, wx.EXPAND)
        root.Add(group_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)

        # Extended, not multiple (list.md 2.4): Shift and Ctrl behave the way
        # they do in every other list on the system, and a single click still
        # replaces the selection -- LB_MULTIPLE toggles on plain arrow keys,
        # which silently turns "move down the queue" into "select the queue".
        # The heading is created immediately before the list, because that
        # adjacency in creation order is what wxMSW gives the reader as the
        # list's name. The sentence below was a SetName, which no reader sees,
        # so the queue announced as a bare "list box"; it is now the F1 answer.
        queue_label = wx.StaticText(self.dialog, label="Play &Queue:")
        self._list = wx.ListBox(self.dialog, style=wx.LB_EXTENDED)
        self._list.SetHelpText(
            "The queue in play order; Enter plays the selected episode now. "
            "Shift and arrow extend the selection, Ctrl and Space adds one, "
            "and Remove takes everything selected. Shift+F10 opens the row actions."
        )
        root.Add(queue_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, 8)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        # Three-tuples, so every button answers F1 with what it does rather than
        # with the list's name. These ten are built in a loop and are therefore
        # *one* help site to the audit: adding buttons to the table adds no key,
        # so the gate would have stayed green while five new buttons said nothing
        # useful. Passing helpText here makes the one site real help instead.
        from quill.ui.podcasts import queue_group_commands as group

        specs = (
            (
                "&Play Now",
                "Play the highlighted episode. With several selected, they move to the "
                "front of the queue and play in the order shown.",
                lambda: group.play_selection(self),
            ),
            (
                "Move &Up",
                "Move the highlighted episode one place earlier.",
                lambda: self._nudge(-1),
            ),
            ("Move &Down", "Move the highlighted episode one place later.", lambda: self._nudge(1)),
            (
                "Move to &Top",
                "Move everything selected to the front of the queue, keeping the order it "
                "is in now.",
                lambda: group.move_to_top(self),
            ),
            (
                "Mo&ve to Bottom",
                "Move everything selected to the end of the queue, keeping the order it is in now.",
                lambda: group.move_to_bottom(self),
            ),
            (
                "Sort &Oldest First",
                "Reorder just the selected episodes by date, oldest first, in the places "
                "they already occupy.",
                lambda: group.sort_selected_by_date(self, newest_first=False),
            ),
            (
                "Sort &Newest First",
                "Reorder just the selected episodes by date, newest first, in the places "
                "they already occupy.",
                lambda: group.sort_selected_by_date(self, newest_first=True),
            ),
            (
                "S&huffle Selected",
                "Shuffle the selected episodes among their own places. Nothing else moves.",
                lambda: group.shuffle_selected(self),
            ),
            (
                "&Mark for Move",
                "Mark this episode, then use Move Marked Above or Below.",
                self._on_mark,
            ),
            (
                "Move Marked &Above",
                "Move the marked episode above the highlighted one.",
                lambda: self._move_marked(above=True),
            ),
            (
                "Move Marked &Below",
                "Move the marked episode below the highlighted one.",
                lambda: self._move_marked(above=False),
            ),
            ("&Remove", "Take the selected episodes out of the queue.", self._on_remove),
            (
                "&Clear Queue",
                "Empty the whole queue. The episodes themselves are kept.",
                self._on_clear,
            ),
            # Lineups: the order you listen in, saved (list.md 2.3).
            (
                "&Save Lineup...",
                "Save this running order as a QUILL Lineup, under a name.",
                self._on_save_lineup,
            ),
            (
                "Appl&y Lineup...",
                "Put a lineup's episodes at the front of the queue, in its order.",
                self._on_apply_lineup,
            ),
        )
        for label, help_text, handler in specs:
            button = wx.Button(self.dialog, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, lambda _e, h=handler: h())
            buttons.Add(button, 0, wx.RIGHT, 4)
        root.Add(buttons, 0, wx.ALL, 8)

        close_row = wx.BoxSizer(wx.HORIZONTAL)
        close_btn = wx.Button(self.dialog, id=wx.ID_CANCEL, label="Close")
        close_row.AddStretchSpacer()
        close_row.Add(close_btn, 0)
        root.Add(close_row, 0, wx.EXPAND | wx.ALL, 8)

        self.dialog.SetSizer(root)
        self._group_choice.Bind(wx.EVT_CHOICE, lambda _e: self._on_group_changed())
        self._list.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self._on_play_now())
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        self._list.Bind(
            wx.EVT_CONTEXT_MENU, lambda event: queue_row_context.show_dialog_menu(self, event)
        )
        self._queue_view = QueueView(self, root)
        self._reload()

    # -- rendering -------------------------------------------------------------

    def _slot_label(self, index: int) -> str:
        item = self._library.queue[index]
        resolved = queue_ops.resolve(self._library, item)
        marker = " (marked for move)" if index == self._marked_index else ""
        if resolved is None:
            return f"{index + 1}. (no longer available){marker}"
        show, episode = resolved
        # A finished episode kept in the queue says so (earshot.md E4).
        played = ", played" if getattr(episode, "played", False) else ""
        return f"{index + 1}. {episode.title} — {show.title}{played}{marker}"

    def _group_index(self) -> int:
        settings = getattr(self._library, "settings", None)
        mode = str(getattr(settings, "queue_group_mode", "none") or "none")
        return queue_ops.GROUP_MODES.index(mode) if mode in queue_ops.GROUP_MODES else 0

    def _on_group_changed(self) -> None:
        """Remember the choice, redraw, and say how the list now reads."""
        mode = queue_ops.GROUP_MODES[max(0, self._group_choice.GetSelection())]
        settings = getattr(self._library, "settings", None)
        if settings is not None:
            settings.queue_group_mode = mode
            self._on_library_changed()
        self._reload()
        if self._list.GetCount():
            self._list.SetSelection(0)
        groups = len([row for row in self._rows if row[0] is None])
        if mode == "none":
            self._announce(f"{len(self._library.queue)} episodes, ungrouped.")
        else:
            self._announce(f"{groups} group{'' if groups == 1 else 's'}.")

    def _reload(self, select: int | None = None, *, select_many: list[int] | None = None) -> None:
        """Rebuild the visible list, which may now carry group headers.

        ``self._rows`` maps every visible line back to a queue index, or to
        ``None`` for a header. Every action reads the queue index from there
        rather than from the list position, so a header can never be played,
        moved or removed by an action that thought it was an episode.

        *select* is a **queue index**, not a row: an episode that moved should
        be followed, and in a grouped list its row number is not its position.

        *select_many* is a list of queue indexes, for a group action that moved a
        block. Restoring the whole block matters more than it looks: without it a
        reload lands on one row, so a second Move to Top moves one item while the
        listener believes they are still moving three -- silently, because the
        reader dutifully reads the one row that is selected.
        """
        current_row = self._first_selected_row()
        labels = self._fill_rows()
        if not labels:
            return
        if select_many:
            self._select_rows([
                row for row, (index, _label) in enumerate(self._rows) if index in set(select_many)
            ])
            return
        if select is None:
            self._select_only(max(0, min(current_row, len(labels) - 1)))
            return
        for row, (index, _label) in enumerate(self._rows):
            if index == select:
                self._select_only(row)
                return
        # *select* resolved to nothing, and there is only one way that happens:
        # the queue index it names is past the end, because the rows it pointed
        # at were just removed. So land on the new last row, never on row 0.
        #
        # Row 0 was the old answer and it was a real defect: remove the tail of a
        # forty-item queue and focus jumped to the top, where the screen reader
        # dutifully read row 1 as though that were where the listener had asked
        # to be. Silent, and it loses their place in the run.
        self._select_only(len(labels) - 1)

    def _fill_rows(self) -> list[str]:
        """Draw the queue as it is now, and remember which queue that was (FUX-06)."""
        view = getattr(self, "_queue_view", None)
        if view is not None and view.tree_active():
            return view.fill()
        mode = queue_ops.GROUP_MODES[max(0, self._group_choice.GetSelection())]
        matches = None
        if view is not None:
            mode, matches = view.flat_group(mode), view.match()
        labels: list[str] = []
        self._rows: list[tuple[int | None, str]] = []
        for group_label, indices in queue_ops.group_queue_by(self._library, mode):
            if matches is not None:
                indices = [index for index in indices if index in matches]
            if not indices:
                continue
            if group_label:
                count = len(indices)
                labels.append(f"{group_label}, group, {count} episode{'' if count == 1 else 's'}")
                self._rows.append((None, group_label))
            for index in indices:
                labels.append(("    " if group_label else "") + self._slot_label(index))
                self._rows.append((index, group_label))
        self._list.Set(labels)
        self._shown_keys = queue_catch_up.queue_keys(self._library)
        return labels

    def _select_rows(self, rows: list[int]) -> None:
        """Select every row in *rows*, landing the caret on the first.

        The caret goes last and on the top of the block, so the reader reads the
        row the listener will act on next rather than whichever happened to be
        selected last.
        """
        for selected in list(self._list.GetSelections()):
            self._list.Deselect(selected)
        for row in rows:
            self._list.SetSelection(row)
        if rows:
            self._list.SetSelection(rows[0])

    def _select_only(self, row: int) -> None:
        """Land on exactly one row.

        ``SetSelection`` *adds* on an extended list rather than replacing, so
        without clearing first a reload accumulates every row it ever landed
        on -- and the next Remove takes the lot. ``wx.ListBox`` offers no
        DeselectAll, only ``Deselect`` per row, so the clear is a loop over
        what is actually selected rather than over the whole list.
        """
        for selected in list(self._list.GetSelections()):
            self._list.Deselect(selected)
        self._list.SetSelection(row)

    # -- actions ---------------------------------------------------------------

    def _first_selected_row(self) -> int:
        """The topmost selected line, or -1.

        ``GetSelection`` answers ``wxNOT_FOUND`` on an extended-selection
        list, whatever is highlighted -- so every single-row verb here reads
        the selection list instead. Missing that is how making a list
        multi-select silently disables half its buttons.
        """
        selections = self._list.GetSelections()
        return min(selections) if selections else -1

    def _selected(self) -> int:
        """The queue index of the selected line, or -1 on a header or nothing.

        Headers answer -1 rather than the next episode's index: acting on a
        header because it happened to be selected is how somebody removes an
        episode they never chose.
        """
        queue_catch_up.catch_up(self)  # a verb never acts on a stale row (FUX-06)
        row = self._first_selected_row()
        rows = getattr(self, "_rows", [])
        if not (0 <= row < len(rows)):
            return -1
        index = rows[row][0]
        return -1 if index is None else int(index)

    def _heading_group(self) -> tuple[str, list[int]] | None:
        """``(label, queue indexes)`` when the one selected row is a group heading.

        A heading stands for its whole group in Move to Top, Move to Bottom and
        Mark for Move (earshot.md E10), never for the row beneath it.
        """
        queue_catch_up.catch_up(self)
        view = getattr(self, "_queue_view", None)
        if view is not None and view.tree_active():
            return view.heading()
        rows = getattr(self, "_rows", [])
        selections = list(self._list.GetSelections())
        if len(selections) != 1 or not (0 <= selections[0] < len(rows)):
            return None
        row = selections[0]
        index, label = rows[row]
        if index is not None:
            return None
        members: list[int] = []
        for member, member_label in rows[row + 1 :]:
            if member is None or member_label != label:
                break
            members.append(int(member))
        return (label, members) if members else None

    def _selected_indexes(self) -> list[int]:
        """Every selected episode's queue index, in queue order.

        Headers are dropped rather than mapped to the row beneath them, for
        the same reason :meth:`_selected` answers -1 on one: a selection
        somebody made by dragging past a group title must not act on an
        episode they never chose.
        """
        queue_catch_up.catch_up(self)
        rows = getattr(self, "_rows", [])
        found: list[int] = []
        for row in self._list.GetSelections():
            if not (0 <= row < len(rows)):
                continue
            index = rows[row][0]
            if index is not None:
                found.append(int(index))
        return sorted(set(found))

    def _on_play_now(self) -> None:
        index = self._selected()
        if not (0 <= index < len(self._library.queue)) or self._on_play is None:
            return
        resolved = queue_ops.resolve(self._library, self._library.queue[index])
        if resolved is None:
            self._announce("That episode is no longer available; removing its slot.")
            queue_ops.remove_at(self._library, index)
            self._on_library_changed()
            self._reload()
            return
        queue_ops.remove_at(self._library, index)
        self._on_library_changed()
        show, episode = resolved
        self._on_play(show, episode)
        self._announce(f"Playing {episode.title}")
        self._reload()

    def _nudge(self, delta: int) -> None:
        index = self._selected()
        if index < 0:
            return
        new_index = queue_ops.move(self._library, index, delta)
        if new_index != index:
            self._on_library_changed()
            if self._marked_index == index:
                self._marked_index = new_index
            self._reload(select=new_index)
            self._announce(f"Moved to position {new_index + 1} of {len(self._library.queue)}")

    def _on_mark(self) -> None:
        heading = self._heading_group()
        if heading is not None:
            label, members = heading
            self._marked_group = [self._library.queue[i] for i in members]
            self._marked_index = None
            self._announce(
                f"Marked the {label} group, {len(members)} episodes. Select where it "
                "should go, then Move Marked Above or Below."
            )
            return
        index = self._selected()
        if index < 0:
            return
        self._marked_group = None
        self._marked_index = index
        self._reload(select=index)
        self._announce(
            f"Marked position {index + 1}. Select where it should go, then "
            "Move Marked Above or Below."
        )

    def _move_marked(self, *, above: bool) -> None:
        if self._marked_group:
            self._move_marked_group(above=above)
            return
        anchor = self._selected()
        marked = self._marked_index
        if marked is None:
            self._announce("Nothing is marked. Use Mark for Move first.")
            return
        if anchor < 0 or anchor == marked:
            return
        new_index = queue_ops.move_relative_to(self._library, marked, anchor, above=above)
        self._marked_index = None
        self._on_library_changed()
        self._reload(select=new_index)
        self._announce(f"Moved to position {new_index + 1} of {len(self._library.queue)}")

    def _move_marked_group(self, *, above: bool) -> None:
        from quill.core.podcasts.queue_selection import move_block_next_to

        heading = self._heading_group()
        anchor = heading[1] if heading is not None else [self._selected()]
        queue = self._library.queue
        block = [
            i for i, item in enumerate(queue) if any(item is m for m in self._marked_group or [])
        ]
        moved = move_block_next_to(self._library, block, anchor, above=above)
        if not moved:
            self._announce("Select a different group or episode to move it next to.")
            return
        self._marked_group = None
        self._on_library_changed()
        self._reload(select_many=moved)
        self._announce(f"Moved {len(moved)} episodes.")

    def _on_remove(self) -> None:
        """Remove everything selected -- one row or twenty (list.md 2.4)."""
        from quill.core.counted import Counted

        indexes = self._selected_indexes()
        if not indexes:
            self._announce("Nothing is selected.")
            return
        # Back to front, because removing position 2 renumbers everything
        # after it: front to back would take out the wrong slots from the
        # second one onward, and quietly.
        removed = 0
        for index in reversed(indexes):
            if queue_ops.remove_at(self._library, index):
                removed += 1
                if self._marked_index == index:
                    self._marked_index = None
        if not removed:
            return
        self._on_library_changed()
        self._reload(select=min(indexes))
        counted = Counted(done=removed, _eligible=len(indexes))
        self._announce(counted.sentence("Removed", noun="episode"))

    def _confirm_clear(self, question: str) -> bool:
        """One key press must not empty a carefully ordered queue."""
        from quill.ui.dialog_contract import show_message_box

        answer = show_message_box(
            question,
            "Clear the Play Queue",
            self._wx.YES_NO | self._wx.NO_DEFAULT | self._wx.ICON_QUESTION,
            self.dialog,
            announce=self._announce,
        )
        return bool(answer == self._wx.YES)

    def _on_clear(self) -> None:
        from quill.core.podcasts import quick_plays

        question = quick_plays.clear_queue_confirm(self._library)
        if not question:
            self._announce("The queue is already empty.")
            return
        if not self._confirm_clear(question):
            self._announce("The queue was left as it was.")
            return
        removed = queue_ops.clear_queue(self._library)
        self._marked_index = None
        self._on_library_changed()
        self._reload()
        self._announce(f"Queue cleared ({removed} item(s) removed)")

    # -- lineups ---------------------------------------------------------------

    def _on_save_lineup(self) -> None:
        """Keep this order as a QUILL Lineup, so it can be put back next Tuesday."""
        from quill.ui.podcasts.lineups_queue import save_queue_lineup

        host = getattr(self, "_transport_host", None) or getattr(self, "_host", None)
        save_queue_lineup(host, self._library, self.dialog, announce=self._announce)

    def _on_apply_lineup(self) -> None:
        """Put a Lineup's episodes back at the front, leaving the rest alone."""
        from quill.ui.podcasts.lineups_queue import apply_queue_lineup

        host = getattr(self, "_transport_host", None) or getattr(self, "_host", None)
        if apply_queue_lineup(host, self._library, self.dialog, announce=self._announce):
            self._on_library_changed()
            self._reload(select=0)

    def _on_list_key(self, event: object) -> None:
        """Keys on the list, so a group action never needs the button row.

        Tab to a button, Enter, Tab back, for every action, is the friction that
        makes people stop using a multiple selection at all -- and the selection
        lives in the list, which is where the hands already are. The buttons stay
        for discovery; these are for use.

        Shift+F10 opens the row menu, because the Podcast Manager already teaches
        that key on any row and somebody who learned it there will try it here.
        """
        wx = self._wx
        code = event.GetKeyCode()
        ctrl, shift = event.ControlDown(), event.ShiftDown()
        if (shift and code == wx.WXK_F10) or code == getattr(wx, "WXK_WINDOWS_MENU", -1):
            queue_row_context.show_dialog_menu(self, None)
            return
        if code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            from quill.ui.podcasts import queue_group_commands as group

            group.play_selection(self)
            return
        if code == wx.WXK_DELETE:
            self._on_remove()
            return
        if ctrl and code in (wx.WXK_HOME, wx.WXK_END):
            from quill.ui.podcasts import queue_group_commands as group

            if code == wx.WXK_HOME:
                group.move_to_top(self)
            else:
                group.move_to_bottom(self)
            return
        if ctrl and shift and code in (ord("O"), ord("N"), ord("H")):
            from quill.ui.podcasts import queue_group_commands as group

            if code == ord("O"):
                group.sort_selected_by_date(self, newest_first=False)
            elif code == ord("N"):
                group.sort_selected_by_date(self, newest_first=True)
            else:
                group.shuffle_selected(self)
            return
        event.Skip()

    # -- lifecycle ------------------------------------------------------------

    def show(self) -> None:
        from quill.ui.dialog_contract import show_modal_dialog

        wx = self._wx
        self.dialog.CentreOnParent()
        apply_modal_ids(self.dialog, escape_id=wx.ID_CANCEL)
        self._list.SetFocus()
        # The queue changes behind a modal window too (FUX-06).
        watch = queue_catch_up.start_watch(self)
        try:
            show_modal_dialog(self.dialog, "Play Queue", announce=self._announce)
        finally:
            watch.Stop()
            self.dialog.Destroy()
