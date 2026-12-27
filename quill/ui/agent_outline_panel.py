"""Native outline reader over shared conversation records."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.answer_list import chat_message_for
from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_model import ConversationModel, ModelEvent
from quill.core.ai.conversation_outline import OutlineProjection, initially_expanded_turn
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_views_host import ViewPosition
from quill.ui.ai_conversation_tools import read_message_as_text
from quill.ui.dpi import dip, dip_size


class AgentOutlinePanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        model: ConversationModel,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        announce: Callable[[str], None],
    ) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self._model = model
        self._composer = composer
        self._announce = announce
        self._projection = OutlineProjection(model)
        self._nodes: dict[str, wx.TreeItemId] = {}
        self._reviewing = False
        self._mounted = False
        label = wx.StaticText(self, label="Conversation outline")
        self.tree = wx.TreeCtrl(self, style=wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_SINGLE)
        self.reading_control = self.tree
        set_accessible_name(self.tree, "Conversation outline")
        self.tree.SetHelpText(
            "Turns, categories and records. Left and Right expand and collapse. "
            "Enter or Alt F2 reviews the selected record. Q jumps to the next waiting "
            "question. Tab moves to the instruction prompt."
        )
        self.tree.SetMinSize(dip_size(self.tree, 360, 260))
        self._root = self.tree.AddRoot("Conversation")
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(label, 0, wx.LEFT | wx.TOP, dip(self, 4))
        sizer.Add(self.tree, 1, wx.EXPAND)
        self.SetSizer(sizer)
        self.tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._activate)
        self.tree.Bind(wx.EVT_CHAR_HOOK, self._key)
        self.tree.Bind(wx.EVT_KILL_FOCUS, self._blur)

    def reset(self, model: ConversationModel) -> None:
        self._model = model
        self._projection = OutlineProjection(model)
        self._nodes.clear()
        self.tree.DeleteChildren(self._root)
        self._mounted = False

    def _selected(self) -> str:
        item = self.tree.GetSelection()
        data = self.tree.GetItemData(item) if item.IsOk() else None
        return data if isinstance(data, str) else ""

    def select_message(self, identity: str) -> bool:
        item = self._nodes.get(identity)
        if item is None:
            return False
        if self.tree.GetSelection() != item:
            self.tree.SelectItem(item)
        self.tree.EnsureVisible(item)
        return True

    def on_model_event(self, event: ModelEvent) -> None:
        self._refresh()

    def _refresh(self) -> None:
        selected = self._selected()
        delta = self._projection.refresh(
            focused_id=selected if self._reviewing or self.tree.HasFocus() else ""
        )
        for identity in reversed(delta.remove_ids):
            self.tree.Delete(self._nodes.pop(identity))
        for row in delta.append:
            parent = self._nodes[row.parent_id] if row.parent_id is not None else self._root
            self._nodes[row.id] = self.tree.AppendItem(parent, row.label, data=row.id)
        for row in delta.replace:
            self.tree.SetItemText(self._nodes[row.id], row.label)
        if selected and selected not in self._nodes:
            self.tree.Unselect()
        if not self._mounted and self._nodes:
            self._mounted = True
            newest = initially_expanded_turn(self._model)
            if newest is not None and newest in self._nodes:
                self.tree.Expand(self._nodes[newest])

    def _blur(self, event: Any) -> None:
        wx.CallAfter(self._after_blur)
        event.Skip()

    def _after_blur(self) -> None:
        if self and self.IsShownOnScreen() and not self._reviewing:
            self._refresh()

    def focus_messages(self) -> None:
        self.tree.SetFocus()
        newest = initially_expanded_turn(self._model)
        if not self._selected() and newest is not None:
            self.select_message(newest)

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
        return ViewPosition(self._selected(), "outline") if focus is self.tree else ViewPosition()

    def restore(self, position: ViewPosition) -> None:
        if position.pane:
            self.select_message(position.record_id)
            self.focus_messages()

    def waiting(self) -> None:
        identity = self._projection.waiting_record_id(self._selected())
        if identity is None:
            self._announce("Nothing is waiting for you in this conversation.")
        elif self.select_message(identity):
            self.tree.SetFocus()

    def _activate(self, event: Any) -> None:
        row = next((row for row in self._projection.rows if row.id == self._selected()), None)
        if row is not None and row.record_id is not None:
            self.accessible_view()
        else:
            event.Skip()

    def accessible_view(self) -> None:
        row = next((row for row in self._projection.rows if row.id == self._selected()), None)
        if row is None:
            self._announce("No outline item selected.")
            return
        model = self._model
        message = (
            chat_message_for(model, row.record_id)
            if row.record_id
            else ChatMessage(1, 1, "Outline", row.label)
        )
        self._reviewing = True
        try:
            completed = read_message_as_text(self, message)
        finally:
            self._reviewing = False
        if completed and self and model is self._model:
            self.select_message(row.id)
            self.tree.SetFocus()

    def _key(self, event: Any) -> None:
        if event.ControlDown() or event.AltDown() or event.ShiftDown():
            event.Skip()
        elif event.GetKeyCode() == ord("Q"):
            self.waiting()
        elif event.GetKeyCode() == wx.WXK_TAB and (composer := self._composer()) is not None:
            composer.SetFocus()
        else:
            event.Skip()
