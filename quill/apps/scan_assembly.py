"""Move existing page records without replacing their images or text."""

import wx

from quill.ui.dialog_contract import show_modal_dialog


class AssemblyCommands:
    move_history = ()

    def assembly_commands(self):
        return [
            ("move_page", "Move current page to position...", self.move_page),
            ("undo_move", "Undo page move", self.undo_page_move),
        ]

    def assembly_states(self):
        return {
            "move_page": not self.busy and len(self.pages) > 1,
            "undo_move": not self.busy and bool(self.move_history),
        }

    def move_page(self):
        if self.busy or self.current is None or len(self.pages) < 2:
            return
        page = self.current
        original = next(i for i, p in enumerate(self.pages) if p is page)
        labels = [f"Position {i + 1} of {len(self.pages)}" for i in range(len(self.pages))]
        with wx.SingleChoiceDialog(
            self, "Choose the final position of the current page.", "Move page", labels
        ) as dialog:
            dialog.SetSelection(original)
            if show_modal_dialog(dialog, "Move page") != wx.ID_OK:
                return
            target = dialog.GetSelection()
        if original == target:
            return
        self.move_history = (*self.move_history[-63:], (page, original))
        self.relocate(original, target)

    def undo_page_move(self):
        if not self.move_history or self.busy:
            return
        page, target = self.move_history[-1]
        self.move_history = self.move_history[:-1]
        original = next((i for i, p in enumerate(self.pages) if p is page), None)
        if original is not None:
            self.relocate(original, target)

    def relocate(self, source, target):
        moved = self.pages.pop(source)
        self.pages.insert(target, moved)
        self.page_list.SetItems([f"Page {i + 1}" for i in range(len(self.pages))])
        self.select_page(next(i for i, p in enumerate(self.pages) if p is self.current))
        self.unsaved = True
        self.say(f"Moved page {source + 1} to position {target + 1}.")
