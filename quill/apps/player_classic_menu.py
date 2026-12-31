"""Classic transient menus and context-aware keyboard guide."""

from __future__ import annotations

from functools import wraps

from quill.core.media.player_classic_commands import ALL, DECK, EQ, LIBRARY, PLAYLIST, Command
from quill.ui.menu_lifetime import menu_generation


def _classic_menu_generation(build):
    """Reuse the shared generation owner even when Player's bar is detached."""
    generated = menu_generation(build)

    @wraps(generated)
    def refresh(host):
        detached = getattr(host, "_classic_menu", None) is not None
        if detached:
            host._attach_classic_menu()
        try:
            generated(host)
        finally:
            if detached:
                host._detach_classic_menu()

    return refresh


class PlayerClassicMenuMixin:
    _classic_menu = None

    @_classic_menu_generation
    def _build_menu_bar(self):
        super()._build_menu_bar()

    def _detach_classic_menu(self):
        """Temporarily own the current generation; its IDs and bindings stay live."""
        if self._classic_menu is not None:
            raise RuntimeError("Classic already owns a detached menu")
        bar = self.frame.GetMenuBar()
        if bar is None:
            return
        self.frame.SetMenuBar(None)
        self._classic_menu = bar

    def _attach_classic_menu(self):
        """Return that exact live generation to the frame before rebuild or restore."""
        bar = self._classic_menu
        if bar is None:
            return
        if self.frame.GetMenuBar() is not None:
            raise RuntimeError("A different Player menu is already attached")
        self.frame.SetMenuBar(bar)
        self._classic_menu = None

    def _release_detached_classic_menu(self, event):
        """Handle direct frame destruction as well as the normal close path."""
        event.Skip()
        if event.GetEventObject() is self.frame:
            bar, self._classic_menu = self._classic_menu, None
            self._classic_active = False
            if bar is not None:
                bar.Destroy()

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

    def _classic_dispatch_item(self, item, context, *, generation=None):
        import wx

        if not self._classic_active or (
            generation is not None and generation is not self._classic_menu
        ):
            return  # A delayed popup must not dispatch a retired generation.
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
                wx.CallAfter(self._classic_dispatch_item, original, context, generation=bar)
            else:
                self._classic_dispatch_item(original, context, generation=bar)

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
