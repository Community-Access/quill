"""Classic transient menus and context-aware keyboard guide."""

from __future__ import annotations

from quill.core.media.player_classic_commands import ALL, DECK, EQ, LIBRARY, PLAYLIST, Command


class PlayerClassicMenuMixin:
    def _classic_menu_rows(self):
        """Read live command labels and enabled state from the detached menu bar."""
        bar = self._classic_menu
        if bar is None:
            return []

        def walk(menu, path):
            for item in menu.GetMenuItems():
                if item.IsSeparator():
                    continue
                label = item.GetItemLabel()
                if item.IsSubMenu():
                    yield from walk(item.GetSubMenu(), path + (label,))
                else:
                    yield path, item

        return [
            entry
            for i in range(bar.GetMenuCount())
            for entry in walk(bar.GetMenu(i), (bar.GetMenuLabel(i),))
        ]

    def _classic_menu_item(self, key, context):
        for path, item in self._classic_menu_rows():
            if not item.IsEnabled():
                continue
            _label, _, chord = item.GetItemLabel().partition("\t")
            chord = chord.replace("Ctrl+,", "Ctrl+Comma")
            if chord.casefold() == key.casefold() and self._classic_menu_allowed(
                path, item, context
            ):
                return item
        return None

    def _classic_menu_allowed(self, path, item, context):
        top = path[0].replace("&", "").casefold()
        label = item.GetItemLabelText().casefold()
        if top == "playlist" and context not in (PLAYLIST, ALL):
            return False
        # Normal-layout toggles belong only to restored view.
        return not any(word in label for word in ("compact mode", "magical mode", "mini player"))

    def _classic_dispatch_item(self, item, context):
        import wx

        label = item.GetItemLabelText().casefold()
        if "classic keyboard mode" in label:
            self._leave_classic()
            return
        if "winamp keys" in label:
            self._classic_help(context, all_contexts=True)
            return
        event = wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId())
        if item.IsCheckable():
            item.Check(not item.IsChecked())
            event.SetInt(int(item.IsChecked()))
        self.frame.GetEventHandler().ProcessEvent(event)

    def _classic_popup_menu(self, context, parent=None):
        import wx

        menu = wx.Menu()
        bar = self._classic_menu
        if bar is None:
            return

        def invoke(original):
            if parent is not None and isinstance(parent, wx.Dialog) and parent.IsModal():
                parent.EndModal(wx.ID_CANCEL)
                wx.CallAfter(self._classic_dispatch_item, original, context)
            else:
                self._classic_dispatch_item(original, context)

        def copy(source, path):
            target = wx.Menu()
            for item in source.GetMenuItems():
                if item.IsSeparator():
                    continue
                if item.IsSubMenu():
                    sub = copy(item.GetSubMenu(), path + (item.GetItemLabel(),))
                    if sub.GetMenuItemCount():
                        target.AppendSubMenu(sub, item.GetItemLabel())
                    else:
                        sub.Destroy()
                elif self._classic_menu_allowed(path, item, context):
                    row = target.Append(wx.ID_ANY, item.GetItemLabelText())
                    row.Enable(item.IsEnabled())
                    target.Bind(
                        wx.EVT_MENU,
                        lambda _e, original=item: invoke(original),
                        row,
                    )
            return target

        for index in range(bar.GetMenuCount()):
            label = bar.GetMenuLabel(index)
            sub = copy(bar.GetMenu(index), (label,))
            if sub.GetMenuItemCount():
                menu.AppendSubMenu(sub, label)
            else:
                sub.Destroy()
        parent = parent or self._classic_windows.get(context, (self.frame, None))[0]
        try:
            parent.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _classic_help(self, context, *, all_contexts=False, parent=None):
        self._remember_classic_focus()
        from quill.ui.media.player_classic_guide import ClassicGuideDialog
        from quill.ui.media.winamp_classic_table import CLASSIC_KEYS

        extra = []
        contexts = {"Main window": DECK, "Playlist editor": PLAYLIST, "Equalizer": EQ}
        for row in CLASSIC_KEYS:
            if row.verdict not in ("same", "alias"):
                continue
            scope = contexts.get(row.window, ALL if row.window == "Any window" else "")
            if scope:
                extra.append(Command(row.key, "", row.player, scope))
        for path, item in self._classic_menu_rows():
            label, _, chord = item.GetItemLabel().partition("\t")
            if not chord or not item.IsEnabled():
                continue
            scope = PLAYLIST if path[0].replace("&", "").casefold() == "playlist" else ALL
            if not self._classic_menu_allowed(path, item, scope):
                continue
            extra.append(
                Command(chord.replace("Ctrl+,", "Ctrl+Comma"), "", label.replace("&", ""), scope)
            )
        dialog = ClassicGuideDialog(
            parent or self._classic_windows.get(context, (self.frame, None))[0],
            context,
            tuple(extra),
            all_contexts=all_contexts,
        )
        try:
            self._show_modal_dialog(dialog, "Classic Keyboard Guide")
        finally:
            dialog.Destroy()

    def _classic_modal_hook(self, dialog, context):
        """Classic modal views retain ordinary Tab navigation and text input."""
        import wx

        from quill.apps.player_classic_mode import event_key
        from quill.core.media.player_classic_commands import RECOVERY

        def hook(event):
            key = event_key(event, wx)
            if key == RECOVERY:
                dialog.EndModal(wx.ID_CANCEL)
                wx.CallAfter(self._leave_classic)
            elif key in ("Alt+F", "F10"):
                self._classic_popup_menu(context, parent=dialog)
            elif key in ("F1", "Ctrl+F1"):
                self._classic_help(context, all_contexts=key == "Ctrl+F1", parent=dialog)
            elif key in ("Ctrl+P", "Ctrl+Comma"):
                self._classic_preferences()
                dialog.Raise()
            elif key == "Ctrl+F4" or (context == LIBRARY and key == "Alt+L"):
                dialog.EndModal(wx.ID_CANCEL)
            elif key in ("Alt+W", "Ctrl+Alt+P", "Ctrl+Tab", "Ctrl+Shift+Tab", "Alt+E", "Alt+G"):
                dialog.EndModal(wx.ID_CANCEL)
                action = {"Alt+E": "playlist", "Alt+G": "equalizer"}.get(key, "deck")
                wx.CallAfter(self._run_classic_mode, action, DECK)
            else:
                event.Skip()

        dialog.Bind(wx.EVT_CHAR_HOOK, hook)
        dialog._quill_classic_help = lambda: self._classic_help(context, parent=dialog)
