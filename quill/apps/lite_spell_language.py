"""QUILL Lite's spelling and document language, through QUILL's own code (#4467).

One setting, ``spellcheck_language``, under QUILL's name and default (en_US). It
does two jobs, as it does in QUILL: the spell checker validates against it, and
a new rich Word file declares it as its ``w:lang`` when the text came from
nowhere that declared one (:func:`quill.core.docx_open.rich_export_language`).
Before this QUILL Lite had no such setting, so every new Word file it wrote
told Word and screen readers it was US English, whatever it was written in.

Nothing here is a second implementation. The list of languages and how each
reads (:func:`quill.ui.spell_language.language_entries` and ``entry_label``),
the download and the apply after it (``_download_then_apply``) are the code
QUILL's Tools > Writing and Language > Spell Check Language runs; this module is the
Preferences control and the two calls that apply the setting -- at startup and
after Preferences -- plus a small adapter that lets the shared download flow
talk to a QUILL Lite window.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core import spellcheck
from quill.ui.dialog_contract import set_accessible_name, show_message_box

__all__ = [
    "LABEL",
    "SpellLanguagePrefs",
    "apply_spell_language",
    "offer_dictionary_download",
]

#: &L: the one letter the Preferences window had left once this control needed
#: one. Reload automatically (lite_preferences_files.py) gave it up, because it
#: is one Tab from Watch the open file, which keeps Alt+A (GATE-14).
LABEL = "Spelling and document &language:"

HELP = (
    "Choose the language for spelling and for new Word files. A file that "
    "already states its language keeps it. For a language marked download, "
    "press OK to be asked before fetching its dictionary. Without a dictionary, "
    "spelling can fall back to English. The Word language still applies."
)


def apply_spell_language(settings: Any) -> None:
    """Make the saved language the one the shared spell checker uses."""
    spellcheck.set_active_language(str(getattr(settings, "spellcheck_language", "") or ""))


class SpellLanguagePrefs:
    """The Choice, built into QUILL Lite's Preferences; :meth:`apply` on OK."""

    def __init__(self, dialog: Any, sizer: Any, settings: Any, *, pad: int = 8) -> None:
        from quill.ui.spell_language import entry_label, language_entries

        self._settings = settings
        current = str(getattr(settings, "spellcheck_language", "") or "").strip() or "en_US"
        self.entries = language_entries()
        missing = current not in {lang for lang, _download in self.entries}
        if missing:
            # A language the settings name but this machine cannot list (a
            # dictionary since deleted) stays choosable rather than vanishing.
            self.entries.insert(0, (current, False))
        self.label = wx.StaticText(dialog, label=LABEL)
        labels = [entry_label(lang, dl, current) for lang, dl in self.entries]
        if missing:
            labels[0] = f"{spellcheck.language_display_name(current)} - dictionary unavailable"
        self.choice = wx.Choice(dialog, choices=labels)
        set_accessible_name(self.choice, "Spelling and document language")
        self.choice.SetHelpText(HELP)
        self.choice.SetSelection([lang for lang, _dl in self.entries].index(current))
        sizer.Add(self.label, 0, wx.LEFT | wx.RIGHT | wx.TOP, pad)
        sizer.Add(self.choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, pad)

    def apply(self) -> bool:
        """Write the chosen language back; ``True`` when it changed."""
        before = str(getattr(self._settings, "spellcheck_language", "") or "en_US")
        index = self.choice.GetSelection()
        if not 0 <= index < len(self.entries):
            return False
        self._settings.spellcheck_language = self.entries[index][0]
        return before != self._settings.spellcheck_language


class _LiteSpellHost:
    """What the shared download flow asks of QUILL's MainFrame, from a Lite window."""

    def __init__(self, window: Any) -> None:
        self.frame = window
        self.settings = window.app.settings
        self._announce = window._announce
        self._set_status = getattr(window, "_set_status_message", lambda _text: None)

    def _show_message_box(self, message: str, caption: str, style: int) -> int:
        return show_message_box(message, caption, style, self.frame)


def offer_dictionary_download(window: Any, before: str) -> bool:
    """After Preferences: offer the dictionary for a newly chosen language.

    Only when the language changed and its dictionary is one QUILL can fetch
    and this machine does not have. The setting is already saved by then, so a
    new Word file is labelled correctly whether or not the download is taken;
    the download is for the spell checker. Returns whether it was offered.
    """
    from quill.ui.spell_language import _download_then_apply

    lang = str(getattr(window.app.settings, "spellcheck_language", "") or "")
    if not lang or lang == before or lang not in spellcheck.installable_languages():
        return False
    _download_then_apply(wx, _LiteSpellHost(window), lang, save=window.app.save_settings)
    return True
