"""The Clip Editor: tight trimming of a clip's two edges (Podcast PR 8).

Start and End are text fields you can type a time into (``18:30``, ``1:02:15``,
``+45s``). With focus in one, the arrows move *that* edge: Left and Right 0.1
second, Ctrl 1 second, Shift 5 seconds; Up and Down a word at a time when the
episode has a transcript. On clock times, ``S`` snaps to the nearest spoken-phrase
edge and ``W`` to the nearest word edge. While typing a signed relative time,
letters belong to the field so the units in ``+45s`` or ``+2 mins`` reach the parser.
Every move speaks the change and plays that edge. Ctrl+Z and Ctrl+Y undo and
redo, Enter saves, and Escape asks before throwing changes away.

Nothing is announced on focus (GATE-13): every announcement is a move's result.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.podcasts import clips as cl
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip, dip_size

__all__ = ["edit_clip"]

_FINE, _MEDIUM, _COARSE = 100, 1000, 5000


class ClipEditorDialog(wx.Dialog):
    def __init__(self, ctx: Any, clip: cl.Clip, cues: list[Any], edge: str) -> None:
        super().__init__(ctx.host.frame, title="Clip Editor")
        self._ctx, self._cues = ctx, cues
        self.clip = clip
        self._original = clip
        self._undo: list[cl.Clip] = []
        self._redo: list[cl.Clip] = []
        panel = wx.Panel(self)
        grid = wx.FlexGridSizer(0, 2, 6, 8)
        self.title_box = self._field(panel, grid, "&Title:", clip.title, "A name for this clip.")
        self.start_box = self._field(
            panel,
            grid,
            "&Start:",
            self._text(clip.start_ms),
            "Where the clip starts. Type a time, or press Left and Right to move it a tenth of a "
            "second; Ctrl moves a second and Shift five. Up and Down move a word.",
        )
        self.end_box = self._field(
            panel,
            grid,
            "&End:",
            self._text(clip.end_ms),
            "Where the clip ends. Same keys as the start. S snaps to a pause, W to a word.",
        )
        self.length = wx.StaticText(panel, label="")
        grid.Add(wx.StaticText(panel, label="Length:"))
        grid.Add(self.length)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(grid, 0, wx.ALL, 10)
        hint = wx.StaticText(
            panel,
            label="Type +45s for a relative time. S and W snap when the field shows a clock time.",
        )
        hint.Wrap(dip(panel, 360))
        root.Add(hint, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.preview_btn = wx.Button(panel, label="&Preview")
        self.preview_btn.SetHelpText("Plays exactly what saving this clip will write.")
        save = wx.Button(panel, wx.ID_OK, "Save")
        save.SetHelpText("Saves the clip. Enter does the same from either time field.")
        cancel = wx.Button(panel, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Closes without saving. It asks first if you changed something.")
        save.SetDefault()
        for button in (self.preview_btn, save, cancel):
            buttons.Add(button, 0, wx.RIGHT, 6)
        root.Add(buttons, 0, wx.ALL, 10)
        panel.SetSizer(root)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Save",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
            escape_id=wx.ID_CANCEL,
        )
        root.Fit(self)
        self.SetMinSize(dip_size(self, 380, 220))
        self.preview_btn.Bind(wx.EVT_BUTTON, lambda _e: self._preview())
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.Bind(wx.EVT_BUTTON, self._on_save, id=wx.ID_OK)
        self._refresh_length()
        (self.end_box if edge == "end" else self.start_box).SetFocus()

    # -- construction -----------------------------------------------------------

    def _field(self, panel: Any, grid: Any, label: str, value: str, help_text: str) -> Any:
        grid.Add(wx.StaticText(panel, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
        box = wx.TextCtrl(panel, value=value, size=dip_size(panel, 220, -1))
        box.SetHelpText(help_text)
        grid.Add(box, 1, wx.EXPAND)
        return box

    @staticmethod
    def _text(ms: int) -> str:
        return cl.precise(ms)

    # -- state ------------------------------------------------------------------

    def _read(self) -> cl.Clip | None:
        """The clip from the two fields, or None (and a sentence) if a time is not one."""
        start = cl.parse_time(self.start_box.GetValue())
        end = cl.parse_time(self.end_box.GetValue(), base_ms=start or 0)
        if start is None or end is None or end - start < cl.MIN_CLIP_MS:
            return None
        duration = self._ctx.duration()
        if duration > 0:
            end = min(end, duration)
        title = self.title_box.GetValue().strip() or self.clip.title
        return cl.Clip(
            self.clip.id, self.clip.show_id, self.clip.episode_guid, title, start, end,
            self.clip.created,
        )  # fmt: skip

    def _set(self, clip: cl.Clip, *, remember: bool = True) -> None:
        if remember:
            self._undo.append(self.clip)
            self._redo.clear()
        self.clip = clip
        self.start_box.ChangeValue(self._text(clip.start_ms))
        self.end_box.ChangeValue(self._text(clip.end_ms))
        self._refresh_length()

    def _refresh_length(self) -> None:
        self.length.SetLabel(cl.spoken_length(self.clip.end_ms - self.clip.start_ms))

    def _say(self, text: str) -> None:
        self._ctx.host._announce(text)

    @property
    def changed(self) -> bool:
        return self.clip != self._original

    # -- moving an edge -----------------------------------------------------------

    def _edge(self) -> str | None:
        focus = self.FindFocus()
        if focus is self.start_box:
            return "start"
        return "end" if focus is self.end_box else None

    def _commit_typing(self) -> None:
        typed = self._read()
        if typed is not None and (typed.start_ms, typed.end_ms) != (
            self.clip.start_ms,
            self.clip.end_ms,
        ):
            self._set(typed)

    def _move(self, edge: str, delta: int) -> None:
        self._commit_typing()
        moved, said = cl.nudge(self.clip, edge, delta, self._ctx.duration())
        if moved != self.clip:
            self._set(moved)
        self._say(said + self._cut_warning(moved, edge))
        self._play_edge(edge)

    def _cut_warning(self, clip: cl.Clip, edge: str) -> str:
        at = clip.start_ms if edge == "start" else clip.end_ms
        return ", this cuts into a word" if cl.cut_into_word(self._cues, at) else ""

    def _step_word(self, edge: str, direction: int) -> None:
        if not self._cues:
            self._say("Moving by a word needs a transcript, and this episode has none.")
            return
        self._commit_typing()
        at = self.clip.start_ms if edge == "start" else self.clip.end_ms
        edges = sorted({e for c in self._cues for e in (c.start_ms, c.end_ms)})
        later = [e for e in edges if e > at]
        earlier = [e for e in edges if e < at]
        target = (later[:1] or [at])[0] if direction > 0 else (earlier[-1:] or [at])[0]
        self._move(edge, target - at)

    def _snap(self, edge: str, *, word: bool) -> None:
        if not self._cues:
            self._say("Snapping needs a transcript, and this episode has none.")
            return
        self._commit_typing()
        at = self.clip.start_ms if edge == "start" else self.clip.end_ms
        starts_ends = [
            e for c in self._cues for e in ((c.start_ms, c.end_ms) if word else (c.end_ms,))
        ]
        target = min(starts_ends, key=lambda e: abs(e - at)) if starts_ends else at
        self._move(edge, target - at)

    def _play_edge(self, edge: str) -> None:
        from quill.ui.podcasts.clip_host import _EDGE_MS, _play_range

        at = self.clip.start_ms if edge == "start" else self.clip.end_ms
        first = at if edge == "start" else max(0, at - _EDGE_MS)
        _play_range(self._ctx, first, first + _EDGE_MS, loop=False, said="")

    def _preview(self) -> None:
        from quill.ui.podcasts.clip_host import preview

        self._commit_typing()
        preview(self._ctx.host, self.clip)

    # -- keys ---------------------------------------------------------------------

    def _on_key(self, event: Any) -> None:
        key = event.GetKeyCode()
        ctrl, shift = event.ControlDown(), event.ShiftDown()
        edge = self._edge()
        if key == wx.WXK_ESCAPE:
            if self.changed and not self._confirm_discard():
                return
            self.EndModal(wx.ID_CANCEL)
            return
        if ctrl and key in (ord("Z"), ord("Y")) and not event.AltDown():
            self._undo_redo(redo=key == ord("Y"))
            return
        if edge is None:
            event.Skip()
            return
        step = _COARSE if shift else _MEDIUM if ctrl else _FINE
        moves = {wx.WXK_LEFT: -step, wx.WXK_RIGHT: step}
        if key in moves and not event.AltDown():
            self._move(edge, moves[key])
        elif key in (wx.WXK_UP, wx.WXK_DOWN):
            self._step_word(edge, 1 if key == wx.WXK_DOWN else -1)
        elif key in (ord("S"), ord("W")) and not (ctrl or event.AltDown()):
            box = self.start_box if edge == "start" else self.end_box
            if box.GetValue().lstrip().startswith(("+", "-")):
                # Pass unit text such as +45s or +2 mins through to wx.TextCtrl.
                event.Skip()
            else:
                self._snap(edge, word=key == ord("W"))
        elif key == ord("\\") or event.GetUnicodeKey() == ord("\\"):
            self._preview()
        else:
            event.Skip()

    def _undo_redo(self, *, redo: bool) -> None:
        source, other = (self._redo, self._undo) if redo else (self._undo, self._redo)
        if not source:
            self._say("Nothing to redo" if redo else "Nothing to undo")
            return
        other.append(self.clip)
        self._set(source.pop(), remember=False)
        self._say(f"{'Redid' if redo else 'Undid'}: start {self._text(self.clip.start_ms)}, "
                  f"end {self._text(self.clip.end_ms)}")  # fmt: skip

    def _confirm_discard(self) -> bool:
        box = wx.MessageDialog(
            self,
            "Throw away the changes to this clip?",
            "Discard Changes?",
            wx.YES_NO | wx.NO_DEFAULT,
        )
        try:
            return box.ShowModal() == wx.ID_YES
        finally:
            box.Destroy()

    def _on_save(self, event: Any) -> None:
        clip = self._read()
        if clip is None:
            self._say("Those times do not make a clip. The end must be after the start.")
            return
        self.clip = clip
        event.Skip()


def edit_clip(ctx: Any, clip: cl.Clip, *, edge: str = "start") -> cl.Clip | None:
    """Open the editor on *clip*; the saved clip, or ``None`` if cancelled."""
    from quill.ui.dialog_contract import show_modal_dialog
    from quill.ui.podcasts.chapter_list_open import _episode_cues

    cues = _episode_cues(ctx.show.id, ctx.episode.guid)
    dialog = ClipEditorDialog(ctx, clip, cues, edge)
    try:
        if show_modal_dialog(dialog, "Clip Editor", announce=None) != wx.ID_OK:
            return None
        return dialog.clip
    finally:
        dialog.Destroy()
