"""Prompt Library mutation handlers kept out of the dialog layout."""

from __future__ import annotations

import wx

from quill.core.storage import StoreUnreadableError


def _prompt_save_error(host: object, exc: BaseException) -> None:
    from quill.ui.prompt_library_dialog import show_message_box

    show_message_box(
        f"Prompt was not saved: {exc}",
        "Prompt Store",
        wx.OK | wx.ICON_ERROR,
        host.dialog,
        announce=host._announce,
    )


class PromptLibraryMutationMixin:
    def _on_new(self, _event: object) -> None:
        from quill.ui.prompt_library_dialog import PromptEditDialog

        dlg = PromptEditDialog(self.dialog)
        if dlg.show() == wx.ID_OK:
            name, text, category = dlg.get_values()
            if name and text:
                try:
                    self._lib.add(name, text, category)
                except (OSError, StoreUnreadableError) as exc:
                    _prompt_save_error(self, exc)
                else:
                    self._rebuild_list()
                    self._listbox.SetName(f"Prompt list — {name} added")
        dlg.close()

    def _on_edit(self, _event: object) -> None:
        from quill.ui.prompt_library_dialog import PromptEditDialog

        prompt = self._current_prompt()
        if prompt is None:
            return
        dlg = PromptEditDialog(self.dialog, prompt)
        if dlg.show() == wx.ID_OK:
            name, text, category = dlg.get_values()
            if name and text:
                try:
                    self._lib.update(prompt.id, name=name, text=text, category=category)
                except (OSError, StoreUnreadableError) as exc:
                    _prompt_save_error(self, exc)
                else:
                    idx = self._listbox.GetSelection()
                    self._rebuild_list(keep_index=idx)
        dlg.close()

    def _on_toggle(self, _event: object) -> None:
        prompt = self._current_prompt()
        if prompt is None:
            return
        idx = self._listbox.GetSelection()
        try:
            if prompt.enabled:
                self._lib.disable(prompt.id)
            else:
                self._lib.enable(prompt.id)
        except (OSError, StoreUnreadableError) as exc:
            _prompt_save_error(self, exc)
        else:
            self._rebuild_list(keep_index=idx)
