"""Quill Inkwell's Preferences pages: the two that are more than check boxes.

Owner, 2026-12-28: "any hotkey things on the File menu should be in
Preferences and multiple categories for settings", and "excluded apps should be
in prefs". Preferences (Ctrl+,) is now the family's category window -- the
shape of QUILL Player's (:mod:`quill.apps.player_preference_pages`), drawn by
:class:`quill.ui.app_preferences_dialog.PreferenceCategory`:

* **General** -- starting with Windows, starting in the tray, what the Close
  button does, AI task notifications.
* **Expansion** -- whether Inkwell expands in other programs, and whether it
  offers a copy instead of typing.
* **Excluded Applications** -- the programs Inkwell never types into, edited
  in place (:func:`build_excluded`): a list, a box to type or pick a running
  program, Add and Remove. No second window, and no check boxes in a list
  (the family list pattern).
* **Sound and Speech** -- the spoken confirmation, the expansion sound and
  where the app's sounds play.
* **Suggestions** -- suggestions from your typing, off until you turn them on,
  and where they learn (:mod:`quill.apps.inkwell_suggestion_prefs`).
* **Keys** -- Inkwell's three system-wide keys (:func:`build_keys`), each with
  the key it has now, a Change button (the shared picker, with the family's
  conflict checks) and a Clear button. A key changes the moment it is chosen,
  because it is registered with Windows then; OK and Cancel are about the rest.

Which row goes on which page is decided by its settings-index key
(:data:`PAGE_OF`). The window opens on the page last open
(``InkwellSettings.preferences_category``) or on the one a caller names.

wx is imported inside the builders, so this module loads anywhere.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = [
    "CLIPBOARD",
    "EXCLUDED",
    "EXPANSION",
    "GENERAL",
    "KEYS",
    "PAGE_OF",
    "SOUND",
    "SUGGESTIONS",
    "build_excluded",
    "build_keys",
    "categories",
    "place",
    "running_programs",
]

GENERAL = "General"
EXPANSION = "Expansion"
EXCLUDED = "Excluded Applications"
SOUND = "Sound and Speech"
KEYS = "Keys"
CLIPBOARD = "Clipboard"
SUGGESTIONS = "Suggestions"

#: Each spec row's page, by its settings-index key. A key listed nowhere goes
#: on General, so a new row is never lost.
PAGE_OF: dict[str, str] = {
    "inkwell.start_with_windows": GENERAL,
    "inkwell.start_minimized_at_startup": GENERAL,
    "inkwell.start_in_tray": GENERAL,
    "inkwell.close_to_tray": GENERAL,
    "ai.task_notify": GENERAL,
    "inkwell.expansion_enabled": EXPANSION,
    "inkwell.paste": EXPANSION,
    "inkwell.plain_time_style": EXPANSION,
    "inkwell.learn_mode": EXPANSION,
    "inkwell.autocorrect_everywhere": EXPANSION,
    "inkwell.announce_expansions": SOUND,
    "inkwell.play_expansion_sound": SOUND,
    "inkwell.action_feedback": SOUND,
    "inkwell.near_miss_alert": SOUND,
    "inkwell.near_miss_speak": SOUND,
    "inkwell.spelling_alert": SOUND,
    "app.sounds": SOUND,
}

#: What F1 says about each page, in the list's order.
_PAGES: tuple[tuple[str, str], ...] = (
    (
        GENERAL,
        "General: whether Quill Inkwell starts with Windows, whether it starts in "
        "the tray, what the Close button does, and AI task notifications.",
    ),
    (
        EXPANSION,
        "Expansion: whether Quill Inkwell expands abbreviations in other programs, "
        "whether it offers a copy to paste instead of typing, what a plain time "
        "code types, learn mode, and correcting common typos in every program.",
    ),
    (
        EXCLUDED,
        "Excluded Applications: the programs Quill Inkwell never types into. "
        "Password managers and the Windows sign-in prompts are always left alone.",
    ),
    (
        SOUND,
        "Sound and Speech: whether each expansion is spoken, whether it plays a "
        "sound, how other outcomes are reported, the near miss and spelling tones, "
        "and where Quill Inkwell's sounds play.",
    ),
    (
        CLIPBOARD,
        "Clipboard: whether Quill Inkwell keeps a history of what you copy, how much "
        "and for how long, the programs it never keeps copies from, how append mode "
        "and Combine join text, and where Clipman is.",
    ),
    (
        SUGGESTIONS,
        "Suggestions: whether Quill Inkwell suggests abbreviations from phrases you type "
        "often, off until you turn it on, and the programs it learns in or leaves alone.",
    ),
    (
        KEYS,
        "Keys: the keys that work from any program -- show and hide Quill Inkwell, "
        "Quick Insert, Expand Word, and the clipboard keys. Only the clipboard's "
        "paste recent keys start set, and only while the history is on.",
    ),
)


def place(specs: list[Any]) -> list[Any]:
    """Give each spec its page; the order is untouched."""
    for spec in specs:
        spec.category = PAGE_OF.get(str(getattr(spec, "key", "") or ""), GENERAL)
    return specs


def categories(builders: dict[str, Callable[[Any, Any], None]]) -> list[Any]:
    """The dialog's pages, with *builders* (page name -> build) attached."""
    from quill.ui.app_preferences_dialog import PreferenceCategory

    return [PreferenceCategory(name, text, builders.get(name)) for name, text in _PAGES]


# -- Excluded Applications ---------------------------------------------------- #


def running_programs(exclude: set[str] | None = None) -> list[str]:
    """Program file names running now, lower case, sorted, for the Add box.

    A convenience: when the list cannot be read the box is simply empty and a
    name can still be typed.
    """
    skip = {name.lower() for name in (exclude or set())}
    names: set[str] = set()
    try:
        import psutil

        for process in psutil.process_iter(["name"]):
            name = str(process.info.get("name") or "").strip().lower()
            if name.endswith(".exe") and name not in skip:
                names.add(name)
    except Exception:  # noqa: BLE001 - no psutil, or a process that vanished
        return []
    return sorted(names)


def normalised_program(text: str) -> str:
    """What the Add box's text is kept as: a lower-case file name, ``.exe`` added."""
    name = text.strip().strip('"').replace("/", "\\").rsplit("\\", 1)[-1].strip().lower()
    if name and "." not in name:
        name += ".exe"
    return name


class ExcludedEditor:
    """The Excluded Applications page's list, Add box and buttons.

    The list is kept here and handed back on OK; nothing is saved until then.
    """

    def __init__(
        self,
        page: Any,
        sizer: Any,
        names: list[str],
        announce: Any,
        *,
        list_label: str = "&Never expand in these programs:",
        entry_label: str = "Add a &program:",
        add_label: str = "&Add",
        remove_label: str = "&Remove",
        what: str = "The programs Quill Inkwell never types into, by file name, on top of "
        "the password managers and Windows sign-in prompts that are always left alone.",
    ) -> None:
        import wx

        from quill.ui.list_context_menu import ContextRow, bind_list_context_menu

        self._wx = wx
        self._announce = announce
        self.names: list[str] = sorted({n for n in names if n})
        sizer.Add(wx.StaticText(page, label=list_label), 0, wx.ALL, 8)
        self.list = wx.ListBox(page, choices=self.names)
        self.list.SetName(list_label.replace("&", "").rstrip(":"))
        self.list.SetHelpText(
            f"{what} Delete removes the selected program; the Applications key or "
            "Shift+F10 opens a menu with Remove. Saved when you press OK."
        )
        sizer.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        sizer.Add(wx.StaticText(page, label=entry_label), 0, wx.ALL, 8)
        self.entry = wx.ComboBox(page, choices=running_programs(set(self.names)))
        self.entry.SetName(entry_label.replace("&", "").rstrip(":"))
        self.entry.SetHelpText(
            "Type a program's file name, such as notepad.exe, or pick one that is "
            "running now from the list, then press Add."
        )
        sizer.Add(self.entry, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.add = wx.Button(page, label=add_label)
        self.add.SetHelpText("Add the program in the box to the list.")
        self.remove = wx.Button(page, label=remove_label)
        self.remove.SetHelpText("Remove the selected program from the list.")
        row.Add(self.add, 0, wx.RIGHT, 6)
        row.Add(self.remove, 0)
        sizer.Add(row, 0, wx.ALL, 8)
        self.add.Bind(wx.EVT_BUTTON, lambda _e: self.add_typed())
        self.remove.Bind(wx.EVT_BUTTON, lambda _e: self.remove_selected())
        self.entry.Bind(wx.EVT_TEXT_ENTER, lambda _e: self.add_typed())
        self.list.Bind(wx.EVT_LISTBOX, lambda _e: self.sync())
        self.list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        bind_list_context_menu(
            self.list,
            lambda: [
                ContextRow("&Remove", "Delete", self.remove_selected, self.selected() != ""),
            ],
        )
        self.sync()

    def selected(self) -> str:
        index = self.list.GetSelection()
        return self.names[index] if 0 <= index < len(self.names) else ""

    def sync(self) -> None:
        """Remove is available only with a program selected."""
        self.remove.Enable(bool(self.selected()))

    def add_typed(self) -> None:
        name = normalised_program(str(self.entry.GetValue()))
        if not name:
            self._announce("Type a program's file name first, such as notepad.exe.")
            return
        if name in self.names:
            self._announce(f"{name} is already in the list.")
        else:
            self.names = sorted({*self.names, name})
            self.list.Set(self.names)
            self._announce(f"Added {name}.")
        self.list.SetSelection(self.names.index(name))
        self.entry.SetValue("")
        self.sync()

    def remove_selected(self) -> None:
        name = self.selected()
        if not name:
            self._announce("No program selected.")
            return
        index = self.names.index(name)
        self.names = [n for n in self.names if n != name]
        self.list.Set(self.names)
        if self.names:
            self.list.SetSelection(min(index, len(self.names) - 1))
            self.list.SetFocus()
        else:
            self.entry.SetFocus()
        self._announce(f"Removed {name}.")
        self.sync()

    def _on_list_key(self, event: Any) -> None:
        if event.GetKeyCode() == self._wx.WXK_DELETE and not event.HasAnyModifiers():
            self.remove_selected()
            return
        event.Skip()


def build_excluded(
    names: list[str], announce: Any, keep: Callable[[ExcludedEditor], None]
) -> Callable[[Any, Any], None]:
    """The page's *build*: draw the editor and hand it to *keep*."""

    def build(page: Any, sizer: Any) -> None:
        keep(ExcludedEditor(page, sizer, names, announce))

    return build


# -- Keys ------------------------------------------------------------------- #


def build_keys(host: Any, keep: Callable[[str, Any], None]) -> Callable[[Any, Any], None]:
    """The Keys page's *build*: for each key, what it is now, Change and Clear.

    *keep(field, box)* is told each key's read-only box, for Find a setting.
    """
    from quill.apps.inkwell_keys import KEY_ROWS

    def build(page: Any, sizer: Any) -> None:
        import wx

        for field, label, words, does in KEY_ROWS:
            name = label.replace("&", "").rstrip(":")
            sizer.Add(wx.StaticText(page, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
            box = wx.TextCtrl(page, value=_shown(host.inkwell_key(field)), style=wx.TE_READONLY)
            box.SetName(name)
            box.SetHelpText(
                f"{does} Shows the key chosen now, or None. Change and Clear are next; "
                "a key changes the moment you choose it."
            )
            sizer.Add(box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
            row = wx.BoxSizer(wx.HORIZONTAL)
            change = wx.Button(page, label=f"Change {words}...")
            change.SetHelpText(
                f"Choose the {name}: type it, or press Record Key and press it. A key "
                "another program or app in the family uses is refused with whose it is."
            )
            clear = wx.Button(page, label=f"Clear {words}")
            clear.SetHelpText(f"Take the {name} away, so nothing is registered for it.")
            row.Add(change, 0, wx.RIGHT, 6)
            row.Add(clear, 0)
            sizer.Add(row, 0, wx.ALL, 8)

            def refresh(_f: str = field, _box: Any = box, _clear: Any = clear) -> None:
                _box.SetValue(_shown(host.inkwell_key(_f)))
                _clear.Enable(bool(host.inkwell_key(_f)))

            change.Bind(
                wx.EVT_BUTTON,
                lambda _e, f=field, r=refresh: (host.choose_inkwell_key(f), r()),
            )
            clear.Bind(
                wx.EVT_BUTTON,
                lambda _e, f=field, r=refresh, c=change: (
                    host.clear_inkwell_key(f),
                    r(),
                    c.SetFocus(),
                ),
            )
            refresh()
            keep(field, box)
        letters = getattr(host, "change_prefix_letters", None)
        if callable(letters):  # IW-CMD-1: the letters after the Inkwell key
            change = wx.Button(page, label="Change the &Letters After the Inkwell Key...")
            change.SetHelpText(
                "Lists every command after the Inkwell key with its letter now, to give "
                "any of them another letter, a digit, F2 to F12 or Delete."
            )
            change.Bind(wx.EVT_BUTTON, lambda _e: letters())
            sizer.Add(change, 0, wx.ALL, 8)
        from quill.apps.inkwell_clipboard_prefs import build_clipboard_keys

        build_clipboard_keys(host, page, sizer, keep)

    return build


def _shown(chord: str) -> str:
    return chord or "None"
