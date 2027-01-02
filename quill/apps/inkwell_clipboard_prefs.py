"""Preferences > Clipboard, and the clipboard keys on Preferences > Keys.

**The Clipboard page** (:class:`ClipboardPage`): whether Inkwell keeps a
clipboard history at all (off until you turn it on, IW-CLIP-3), how many
entries and for how many days, the programs whose copies are never kept, the
optional patterns (card numbers, one-time codes, long keys), how append mode
and Combine join text, whether the clipboard is cleared after Inkwell pastes,
and where Clipman is if Inkwell cannot find it. A history file that could not
be read is said at the top of the page.

Nothing is saved until OK (:func:`apply_clipboard_page`). Turning the history
**on** while Clipman is running asks the Clipman question first, once, with
"Keep Using Clipman" the default; turning it **off** says it deletes
everything the history kept, with No the default, and then does.

**The Keys page** gains the clipboard keys (:func:`build_clipboard_keys`): a
list of every clipboard command with its key, or None, and why a key was not
set; Change and Clear act on the selected row through the same picker and
refusals as Inkwell's other system-wide keys.

The settings are the clipboard history's own
(:class:`~quill.core.clipboard_history.config.ClipboardHistoryConfig`, saved
by the service beside its history), so they are saved through the service.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = [
    "ClipboardPage",
    "apply_clipboard_page",
    "build_clipboard_keys",
    "build_clipboard_page",
    "key_rows",
]


def _separator_options(current: str) -> tuple[list[str], int]:
    from quill.core.clip_library import COMBINE_SEPARATORS

    labels = list(COMBINE_SEPARATORS)
    values = list(COMBINE_SEPARATORS.values())
    if current in values:
        return labels, values.index(current)
    return [*labels, "Your own separator"], len(labels)


class ClipboardPage:
    """The Clipboard page's controls; :meth:`changes` reads them back on OK."""

    def __init__(self, page: Any, sizer: Any, host: Any) -> None:
        import wx

        from quill.apps.inkwell_preference_pages import ExcludedEditor
        from quill.core.clipboard_history.config import MAX_ENTRIES_CEILING, MIN_ENTRIES
        from quill.core.clipboard_history.privacy import SENSITIVE_PATTERNS
        from quill.platform.windows.clipman_bridge import describe_status

        service = host._clip_service
        config = service.config
        self._config = config
        gap = 8
        problem = service.store.load_problem
        if problem:
            sizer.Add(wx.StaticText(page, label=problem), 0, wx.ALL, gap)
        self.enabled = wx.CheckBox(page, label="&Keep a history of what I copy")
        self.enabled.SetValue(bool(config.enabled))
        self.enabled.SetHelpText(
            "Keep a history of what you copy in any program, encrypted for your Windows "
            "account, so Alt+Shift+1 to Alt+Shift+8 paste the eight most recent and "
            "Clipboard History lists them all. Off until you turn it on; turning it off "
            "deletes everything it kept. Copies from password managers, sign-in windows "
            "and password fields are never kept."
        )
        sizer.Add(self.enabled, 0, wx.ALL, gap)

        sizer.Add(wx.StaticText(page, label="&Entries to keep:"), 0, wx.LEFT | wx.RIGHT, gap)
        self.size = wx.SpinCtrl(
            page, min=MIN_ENTRIES, max=MAX_ENTRIES_CEILING, initial=config.max_entries
        )
        self.size.SetName("Entries to keep")
        self.size.SetHelpText(
            "How many entries the history keeps. When it is full, the oldest entry that "
            "is not pinned makes room for the newest."
        )
        sizer.Add(self.size, 0, wx.ALL, gap)
        sizer.Add(
            wx.StaticText(
                page,
                label="Delete unpinned entries after this many &days (0 keeps them):",
            ),
            0,
            wx.LEFT | wx.RIGHT,
            gap,
        )
        self.days = wx.SpinCtrl(page, min=0, max=3650, initial=config.keep_days)
        self.days.SetName("Delete unpinned entries after this many days")
        self.days.SetHelpText(
            "Entries older than this many days are deleted, except pinned ones. 0 keeps "
            "every entry until the history is full."
        )
        sizer.Add(self.days, 0, wx.ALL, gap)

        self.excluded = ExcludedEditor(
            page,
            sizer,
            list(config.exclude_programs),
            host._announce,
            list_label="Never keep copies from these &programs:",
            entry_label="Add a progra&m:",
            add_label="&Add",
            remove_label="Remo&ve",
            what="The programs whose copies the clipboard history never keeps, by file "
            "name, on top of the password managers and sign-in windows it always refuses.",
        )

        self.patterns: dict[str, Any] = {}
        letters = {"card_number": "&card numbers", "one_time_code": "&one-time codes"}
        for pattern_id, (label, _test) in SENSITIVE_PATTERNS.items():
            text = letters.get(pattern_id, "long keys and &tokens")
            box = wx.CheckBox(page, label=f"Skip {text}")
            box.SetValue(pattern_id in config.sensitive_patterns)
            box.SetHelpText(
                f"Skip {label.lower()}: a copy that looks like one is not kept. Off by "
                "default, because the same digits can be an ordinary number."
            )
            sizer.Add(box, 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
            self.patterns[pattern_id] = box

        self.append_choice = self._separator(
            page,
            sizer,
            "Append mode &joins copies with:",
            config.append_separator,
            "What goes between two copies while append mode adds each copy to the "
            "clipboard instead of replacing it.",
        )
        self.combine_choice = self._separator(
            page,
            sizer,
            "Com&bine joins entries with:",
            config.combine_separator,
            "What Combine, in Clipboard History, puts between the marked entries. You "
            "can choose again each time you combine.",
        )
        self.clear_after = wx.CheckBox(page, label="C&lear the clipboard after Inkwell pastes")
        self.clear_after.SetValue(bool(config.clear_after_paste))
        self.clear_after.SetHelpText(
            "Clear the clipboard after Inkwell pastes an entry, and, in append mode, after "
            "each Ctrl+V, so what you pasted does not stay on the clipboard."
        )
        sizer.Add(self.clear_after, 0, wx.ALL, gap)

        sizer.Add(
            wx.StaticText(page, label="Clipman pro&gram, if Inkwell cannot find it:"),
            0,
            wx.LEFT | wx.RIGHT,
            gap,
        )
        self.clipman_path = wx.TextCtrl(page, value=config.clipman_path)
        self.clipman_path.SetName("Clipman program, if Inkwell cannot find it")
        self.clipman_path.SetHelpText(
            "The full path of clipman.exe, for a copy of Clipman Inkwell does not find on "
            "its own. Usually empty: Inkwell finds a running Clipman, or one that starts "
            "with Windows."
        )
        sizer.Add(self.clipman_path, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        status = wx.StaticText(page, label=describe_status(host._clipman_status()))
        sizer.Add(status, 0, wx.ALL, gap)
        # The dialog destroys its pages before OK is acted on, so the page keeps
        # what its controls say as they change, and OK reads that.
        self._snapshot: dict[str, object] = self._read()
        for control, event in (
            (self.enabled, wx.EVT_CHECKBOX),
            (self.size, wx.EVT_SPINCTRL),
            (self.size, wx.EVT_TEXT),
            (self.days, wx.EVT_SPINCTRL),
            (self.days, wx.EVT_TEXT),
            (self.append_choice, wx.EVT_CHOICE),
            (self.combine_choice, wx.EVT_CHOICE),
            (self.clear_after, wx.EVT_CHECKBOX),
            (self.clipman_path, wx.EVT_TEXT),
            *((box, wx.EVT_CHECKBOX) for box in self.patterns.values()),
        ):
            control.Bind(event, self._take)

    def _take(self, event: Any) -> None:
        self._snapshot = self._read()
        event.Skip()

    @property
    def wanted_on(self) -> bool:
        """Whether the on/off box was ticked when the page last changed."""
        return bool(self._snapshot["enabled"])

    @staticmethod
    def _separator(page: Any, sizer: Any, label: str, current: str, help_text: str) -> Any:
        import wx

        sizer.Add(wx.StaticText(page, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        options, index = _separator_options(current)
        choice = wx.Choice(page, choices=options)
        choice.SetHelpText(help_text)
        choice.SetSelection(index)
        choice.SetName(label.replace("&", "").rstrip(":"))
        sizer.Add(choice, 0, wx.LEFT | wx.RIGHT, 8)
        return choice

    def changes(self) -> dict[str, object]:
        """Every setting on the page except the on/off switch, as config fields."""
        changed = {k: v for k, v in self._snapshot.items() if k != "enabled"}
        changed["exclude_programs"] = tuple(self.excluded.names)
        return changed

    def _read(self) -> dict[str, object]:
        """What the controls say now (only while the page exists)."""
        from quill.core.clip_library import COMBINE_SEPARATORS
        from quill.ui.spin_value import spin_value

        values = list(COMBINE_SEPARATORS.values())

        def separator(choice: Any, current: str) -> str:
            index = choice.GetSelection()
            return values[index] if 0 <= index < len(values) else current

        return {
            "enabled": bool(self.enabled.GetValue()),
            "max_entries": int(spin_value(self.size)),
            "keep_days": int(spin_value(self.days)),
            "exclude_programs": tuple(self.excluded.names),
            "sensitive_patterns": tuple(p for p, box in self.patterns.items() if box.GetValue()),
            "append_separator": separator(self.append_choice, self._config.append_separator),
            "combine_separator": separator(self.combine_choice, self._config.combine_separator),
            "clear_after_paste": bool(self.clear_after.GetValue()),
            "clipman_path": str(self.clipman_path.GetValue()).strip(),
        }

    def controls(self) -> dict[str, Any]:
        """Find a setting's controls on this page, by settings-index key."""
        first_pattern = next(iter(self.patterns.values()), None)
        return {
            "inkwell.clipboard_history": self.enabled,
            "inkwell.clipboard_size": self.size,
            "inkwell.clipboard_keep_days": self.days,
            "inkwell.clipboard_excluded": self.excluded.list,
            "inkwell.clipboard_patterns": first_pattern,
            "inkwell.clipboard_separators": self.append_choice,
            "inkwell.clipboard_clear_after_paste": self.clear_after,
            "inkwell.clipman_path": self.clipman_path,
        }


def build_clipboard_page(
    host: Any, keep: Callable[[ClipboardPage], None]
) -> Callable[[Any, Any], None] | None:
    """The page's *build*, or None when the clipboard tools are off (Safe Mode)."""
    if getattr(host, "_clip_service", None) is None:
        return None

    def build(page: Any, sizer: Any) -> None:
        keep(ClipboardPage(page, sizer, host))

    return build


def apply_clipboard_page(host: Any, editor: ClipboardPage | None) -> int:
    """Save the page; the number of quiet changes for "Preferences saved."."""
    service = getattr(host, "_clip_service", None)
    if service is None or editor is None:
        return 0
    before = service.config
    after = before.with_changes(**editor.changes())
    quiet = 0
    if after != before:
        service.update_config(after)
        quiet = 1
    wanted = editor.wanted_on
    if wanted != bool(service.config.enabled):
        host.set_clipboard_history(wanted)
    elif quiet:
        host._sync_clipboard_history()
    return quiet


# -- the Keys page ----------------------------------------------------------- #


def key_rows(config: Any, clashes: list[Any]) -> list[tuple[str, str]]:
    """``(command, row text)`` for every clipboard command, in the label table's order."""
    from quill.core.clipboard_history import commands

    bound = commands.key_bindings(config, live_only=False)
    refused = {clash.command: clash for clash in clashes}
    rows = []
    for command, label in commands.COMMAND_LABELS.items():
        chord = bound.get(command, "")
        text = f"{label}: {chord or 'None'}"
        if command in refused:
            text += ", not set: " + refused[command].sentence.split(": ", 1)[-1].rstrip(".")
        rows.append((command, text))
    return rows


def build_clipboard_keys(
    host: Any, page: Any, sizer: Any, keep: Callable[[str, Any], None]
) -> None:
    """The clipboard keys' list, with Change and Clear for the selected one."""
    import wx

    service = getattr(host, "_clip_service", None)
    if service is None:
        return
    sizer.Add(wx.StaticText(page, label="&Clipboard keys:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
    listing = wx.ListBox(page)
    listing.SetName("Clipboard keys")
    listing.SetHelpText(
        "Every clipboard command that works from any program, with its key or None. "
        "They work while the clipboard history is on. Paste the 1st to 8th most "
        "recent entry start on Alt+Shift+1 to Alt+Shift+8; the 9th, the 10th and the "
        "clip slots have no keys until you choose them. A key QUILL or another program "
        "already uses is not set, and the row says so. Change and Clear act on the selected row."
    )
    sizer.Add(listing, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
    row = wx.BoxSizer(wx.HORIZONTAL)
    change = wx.Button(page, label="Change Clipboard Key...")
    change.SetHelpText(
        "Choose the selected command's key: type it, or press Record Key and press it. "
        "A key another program or app in the family uses is refused with whose it is."
    )
    clear = wx.Button(page, label="Clear Clipboard Key")
    clear.SetHelpText("Take the selected command's key away, so nothing is registered for it.")
    row.Add(change, 0, wx.RIGHT, 6)
    row.Add(clear, 0)
    sizer.Add(row, 0, wx.ALL, 8)
    commands_shown: list[str] = []

    def refresh() -> None:
        index = max(listing.GetSelection(), 0)
        rows = key_rows(service.config, host.clipboard_key_clashes())
        commands_shown[:] = [command for command, _text in rows]
        listing.Set([text for _command, text in rows])
        if rows:
            listing.SetSelection(min(index, len(rows) - 1))

    def chosen() -> str:
        index = listing.GetSelection()
        return commands_shown[index] if 0 <= index < len(commands_shown) else ""

    def act(change_key: bool) -> None:
        command = chosen()
        if not command:
            host._announce("No clipboard command selected.")
            return
        if change_key:
            host.choose_clipboard_key(command)
        else:
            host.clear_clipboard_key(command)
        refresh()
        listing.SetFocus()

    change.Bind(wx.EVT_BUTTON, lambda _e: act(True))
    clear.Bind(wx.EVT_BUTTON, lambda _e: act(False))
    refresh()
    keep("clipboard_keys", listing)
