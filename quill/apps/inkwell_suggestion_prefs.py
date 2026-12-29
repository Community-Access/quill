"""Preferences > Suggestions: suggestions from your typing (IW-SUG-1, IW-SUG-4).

Three things, nothing saved until OK (:func:`apply_suggestions_page`):

* **The switch.** Off until you turn it on. Checking it and pressing OK asks
  the plain question first, whose default is No; unchecking it deletes
  everything learned (``set_typing_suggestions`` in :mod:`quill.apps.inkwell_suggestions`).
* **Where it learns.** Every program except those listed, or only the
  programs listed -- "learn only in Outlook and Word".
* **The list** itself, edited in place with the family list pattern
  (:class:`quill.apps.inkwell_preference_pages.ExcludedEditor`).

wx is imported inside the builders, so this module loads anywhere.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["MODE_LABELS", "SuggestionsPage", "apply_suggestions_page", "build_suggestions_page"]

#: The where-it-learns choice, in order: (setting value, label).
MODE_LABELS: tuple[tuple[str, str], ...] = (
    ("except", "Every program except those listed"),
    ("only", "Only the programs listed"),
)


class SuggestionsPage:
    """The page's controls; what they said is kept as they change."""

    def __init__(self, page: Any, sizer: Any, host: Any) -> None:
        import wx

        from quill.apps.inkwell_preference_pages import ExcludedEditor

        settings = host._settings
        gap = 8
        self.enabled = wx.CheckBox(page, label="&Suggest abbreviations from my typing")
        self.enabled.SetValue(bool(settings.typing_suggestions))
        self.enabled.SetHelpText(
            "Suggest abbreviations from my typing: Quill Inkwell notices phrases of 3 to "
            "12 words you type often and offers to make each one an abbreviation. Off "
            "until you turn it on, and you are asked first. Until a phrase is typed 5 "
            "times in 14 days it is kept only as a scrambled number; everything is "
            "encrypted for your Windows account, never sent anywhere and never in a "
            "family backup. Turning it off deletes everything it learned."
        )
        sizer.Add(self.enabled, 0, wx.ALL, gap)
        sizer.Add(wx.StaticText(page, label="Learn &in:"), 0, wx.LEFT | wx.RIGHT, gap)
        self.mode = wx.Choice(page, choices=[label for _value, label in MODE_LABELS])
        self.mode.SetName("Learn in")
        values = [value for value, _label in MODE_LABELS]
        mode = str(settings.suggestion_programs_mode)
        self.mode.SetSelection(values.index(mode) if mode in values else 0)
        self.mode.SetHelpText(
            "Where Inkwell learns from your typing: in every program except those in the "
            "list below, or only in the programs in the list, such as only Outlook and "
            "Word. Password managers, sign-in windows, excluded programs and QUILL's own "
            "editor are never learned from either way."
        )
        sizer.Add(self.mode, 0, wx.LEFT | wx.RIGHT, gap)
        self.programs = ExcludedEditor(
            page,
            sizer,
            list(settings.suggestion_programs),
            host._announce,
            list_label="&Programs for that choice:",
            entry_label="Add a progra&m:",
            add_label="&Add",
            remove_label="Remo&ve",
            what="The programs the Learn in choice names, by file name, such as "
            "outlook.exe: the ones Inkwell does not learn in, or the only ones it does.",
        )
        self._snapshot = self._read()
        self.enabled.Bind(wx.EVT_CHECKBOX, self._take)
        self.mode.Bind(wx.EVT_CHOICE, self._take)

    def _take(self, event: Any) -> None:
        self._snapshot = self._read()
        event.Skip()

    def _read(self) -> dict[str, object]:
        index = self.mode.GetSelection()
        return {
            "enabled": bool(self.enabled.GetValue()),
            "mode": MODE_LABELS[index][0] if 0 <= index < len(MODE_LABELS) else "except",
        }

    @property
    def wanted_on(self) -> bool:
        return bool(self._snapshot["enabled"])

    @property
    def mode_value(self) -> str:
        return str(self._snapshot["mode"])

    def controls(self) -> dict[str, Any]:
        """Find a setting's controls on this page, by settings-index key."""
        return {
            "inkwell.typing_suggestions": self.enabled,
            "inkwell.suggestion_programs_mode": self.mode,
            "inkwell.suggestion_programs": self.programs.list,
        }


def build_suggestions_page(
    host: Any, keep: Callable[[SuggestionsPage], None]
) -> Callable[[Any, Any], None]:
    """The page's *build*."""

    def build(page: Any, sizer: Any) -> None:
        keep(SuggestionsPage(page, sizer, host))

    return build


def apply_suggestions_page(host: Any, editor: SuggestionsPage | None) -> int:
    """Save the page; the number of quiet changes for "Preferences saved."."""
    if editor is None:
        return 0
    settings = host._settings
    quiet = 0
    names = sorted(editor.programs.names)
    if editor.mode_value != settings.suggestion_programs_mode or names != sorted(
        settings.suggestion_programs
    ):
        settings.suggestion_programs_mode = editor.mode_value
        settings.suggestion_programs = names
        host._preference_saver.queue(settings)
        quiet = 1
    if editor.wanted_on != bool(settings.typing_suggestions):
        host.set_typing_suggestions(editor.wanted_on)  # asks, or deletes; and says so
    return quiet
