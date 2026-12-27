"""Family News: the messages QuillVille publishes, read from inside any family app.

``qv.md`` "Talking to the town", Jeff's answer to Q-N2 (2026-12-22): messages
appear in each app as well as in QuillVille. So every app's Help menu has
**Family News** (:data:`FAMILY_NEWS_LABEL`, the same key everywhere), and it
opens one small window over :mod:`quill.core.quillville.messages`:

* **Only what is for this app.** The list is the messages aimed at the app
  that is running -- its version, its channel, this copy's edition -- whose
  dates are current, newest first, with an urgent message or a notice leading
  with the word that says so. A message for Radio users never reaches Weather.
* **Signed or silent, and offline.** The messages come from the catalogue
  QuillVille last verified (or the built-in copy); opening this goes online for
  nothing. Open Details hands the message's https link to the browser, and only
  when somebody chooses it.
* **Read here is read everywhere.** Selecting a message marks it seen in the
  family's shared file, so QuillVille does not show a notice or an urgent
  message again when its window next opens, and its title and Notifications
  row stop counting it as new (:func:`quill.core.quillville.messages.unseen`).

The one-time notice dialog (:func:`show_message_dialog`) lives here too, because
it is the same message in a smaller window. It is QuillVille's: the spec keeps
notices out of other apps' way ("never while you're in another app").

GATE-13: nothing here announces what the reader already says. Arriving in the
window, the list and the focused text are the reader's; the only sentence of its
own is the outcome of Open Details when the browser cannot be reached.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from quill.ui.dpi import dip_size

__all__ = [
    "FAMILY_NEWS_KEY",
    "FAMILY_NEWS_LABEL",
    "TITLE",
    "append_family_news_item",
    "family_news_label",
    "free_access_label",
    "message_text",
    "open_family_news",
    "open_message_target",
    "row_label",
    "row_title",
    "show_message_dialog",
    "spoken_date",
]

TITLE = "Family News"
#: The family's key for Help > Family News, in every app. In 2026-12 it was the one
#: key free in every app, counting the system-wide defaults, that AltGr cannot
#: type and a slipped modifier cannot turn into a close (Ctrl+Alt+F4 and
#: Alt+Shift+F4 are one missed key from Alt+F4; Ctrl+Alt+Shift+F11 is Describe the
#: Active Window, F12 Cast's show and hide). The show-and-hide picker offered it
#: as a suggestion until then (``family_chords._SUGGESTIONS``).
FAMILY_NEWS_KEY = "Ctrl+Alt+PageDown"
#: The row as written, so the family key scan (``family_chords``) sees its key.
#: M, not N: Release Channel, appended after it in most Help menus, takes N
#: where it can, and the user guides teach "Alt+H, N" for it.
FAMILY_NEWS_LABEL = "Fa&mily News...\tCtrl+Alt+PageDown"

#: Kind words for the dialog's title: what the reader hears first.
_DIALOG_TITLES = {"notice": "QuillVille notice", "urgent": "QuillVille urgent message"}

_EMPTY = "There is no family news for this app right now."


def row_title(item: Any) -> str:
    """A message's name as a list reads it: its kind, then its title.

    The kind first, because it is the reason to care; news says no kind at
    all, because it is the ordinary case and a word on every row is noise.
    """
    from quill.core.quillville.messages import KIND_LABELS

    kind = KIND_LABELS.get(str(getattr(item, "kind", "news")), "")
    title = str(getattr(item, "title", "") or "").strip()
    return f"{kind}: {title}" if kind else title


def spoken_date(item: Any) -> str:
    """A message's date as it is said: ``26 December 2026``, never ``2026-12-26``."""
    from quill.core.quillville.news_pages import long_date

    return long_date(str(getattr(item, "date", "") or "").strip())


def row_label(item: Any) -> str:
    """One message as the single line the list reads: kind, title, then the date.

    The name comes first and the date after it (Jeff, 2026-12-26): a list of
    dates is heard as numbers before anyone knows what each row is. QuillVille's
    Notifications page has the same two parts as its Title and Date columns.
    """
    date = spoken_date(item)
    title = row_title(item)
    return f"{title}, {date}" if date and title else title or date


def message_text(item: Any) -> str:
    """The whole message, as the read-only box shows it: title, date, then the text.

    The text is the body when there is one -- every paragraph, a blank line
    between them, so the arrows walk the whole message -- and otherwise the
    summary. A notice or an urgent message says until when it applies.
    """
    from quill.core.quillville.news_schema import INTERRUPTING_KINDS, body_paragraphs

    title = str(getattr(item, "title", "") or "").strip()
    date = spoken_date(item)
    from quill.core.text_utils import plain_notes

    body = plain_notes(str(getattr(item, "body", "") or ""))
    summary = plain_notes(str(getattr(item, "summary", "") or ""))
    paragraphs = body_paragraphs(body) if body else ((summary,) if summary else ())
    lines = [title]
    if date:
        lines.append(f"Published {date}.")
    for paragraph in paragraphs:
        lines += ["", paragraph]
    ends = str(getattr(item, "ends", "") or "").strip()
    if ends and getattr(item, "kind", "news") in INTERRUPTING_KINDS:
        lines += ["", f"Applies until {ends}."]
    return "\n".join(lines).strip()


#: The second link's button, wherever a message has ``more_url``.
MORE_INFORMATION_LABEL = "More &Information"
_MORE_HELP = (
    "Opens the page this message points to for more, such as an app's page or "
    "a download, in your browser. Only a message with such a page has this button."
)


def _taken_letters(menu: Any) -> set[str]:
    taken: set[str] = set()
    try:
        for item in menu.GetMenuItems() if menu is not None else ():
            text = str(item.GetItemLabel())
            if "&" in text:
                taken.add(text.split("&", 1)[1][:1].lower())
    except Exception:  # noqa: BLE001 - a menu that cannot be read keeps the usual letter
        return set()
    return taken


#: Letters Help rows appended *after* Family News claim (&About, Get &FFmpeg).
_LATE_LETTERS = frozenset("af")


def free_access_label(menu: Any, label: str) -> str:
    """*label* (a menu label and its key), its access letter moved if *menu* already uses it.

    Two rows on one letter in one menu means the letter cycles between them
    instead of choosing either (GATE-14), and the Help menus of the family
    differ: Quill Radio's has What's &New, QuillVille's Release Channel. The
    first letter of the name that is free wins, A and F last (rows appended
    after it -- &About, Get &FFmpeg -- take those); with none free the row has
    no letter, which is merely silent, rather than a duplicate, which is wrong.
    """
    text, tab, key = label.partition("\t")
    if "&" not in text:
        return label
    taken = _taken_letters(menu)
    if text.split("&", 1)[1][:1].lower() not in taken:
        return label
    name = text.replace("&", "")
    late = {index for index, char in enumerate(name) if char.lower() in _LATE_LETTERS}
    order = [i for i in range(len(name)) if i not in late] + sorted(late)
    for index in order:
        char = name[index]
        if char.isalpha() and char.lower() not in taken:
            return f"{name[:index]}&{name[index:]}{tab}{key}"
    return f"{name}{tab}{key}"


#: Apps whose Help menu changes shape with a mode, so the free letter would too.
#: QUILL Cast's Advanced menus add Media Tools (&M); a row whose letter moved
#: with the mode would be a different row to learn, so Cast's is always F:
#: Qu&ick Key Card holds I, and F is the one letter of the name left free.
_LABEL_FOR_APP = {"cast": "&Family News...\t" + FAMILY_NEWS_KEY}


def family_news_label(menu: Any = None, *, app_key: str = "") -> str:
    """:data:`FAMILY_NEWS_LABEL`, with a letter *menu* does not already use."""
    return free_access_label(menu, _LABEL_FOR_APP.get(app_key, FAMILY_NEWS_LABEL))


def append_family_news_item(host: Any, help_menu: Any, wx: Any, *, app_key: str) -> Any:
    """Append Help > **Family News** for *app_key*, bound to *host*. Returns the id ref.

    *host* supplies ``frame`` (or is the frame) and ``_announce``; the id is
    pinned with ``_keep_menu_ids`` where the host has one, because a menu id
    ref that is collected can be reissued to another row.
    """
    item_id = wx.NewIdRef()
    help_menu.Append(item_id, family_news_label(help_menu, app_key=app_key))
    frame = getattr(host, "frame", host)
    # A host with a view of its own (QuillVille hears every installed app's
    # messages, not one app's) opens that; every other app opens its own.
    own = getattr(host, "open_family_news", None)
    if callable(own):
        frame.Bind(wx.EVT_MENU, lambda _e: own(), id=item_id)
    else:
        frame.Bind(wx.EVT_MENU, lambda _e: open_family_news(host, app_key=app_key), id=item_id)
    keep = getattr(host, "_keep_menu_ids", None)
    if callable(keep):
        keep(item_id)
    return item_id


def _say(host: Any) -> Callable[[str], None]:
    for name in ("_announce", "say"):  # QUILL Scan's voice is say()
        voice = getattr(host, name, None)
        if callable(voice):
            return voice  # type: ignore[no-any-return]
    return lambda _m: None


def _open_url(host: Any, url: str) -> bool:
    from quill.core.safe_url import open_external_url

    opener = getattr(getattr(host, "_services", None), "open_url", None)
    return open_external_url(url, opener=opener if callable(opener) else None)


def _parent(host: Any) -> Any:
    """The window to parent a dialog to: the host's frame, the host, or none."""
    import wx

    for candidate in (getattr(host, "frame", None), host):
        if isinstance(candidate, wx.Window):
            return candidate
    return None


def _show_modal_dialog(host: Any, dialog: Any, title: str) -> int:
    shower = getattr(host, "_show_modal_dialog", None)
    if callable(shower):
        result = shower(dialog, title)
        return int(result) if isinstance(result, int) else 0
    return int(dialog.ShowModal())


def _mark_seen(item: Any) -> None:
    """Every kind: a notice is then not shown again, and nothing read is counted new."""
    from quill.core.quillville.messages import mark

    mark(seen=[item.id])


def open_family_news(
    host: Any,
    *,
    app_key: str,
    select_id: str = "",
    items: Sequence[Any] | None = None,
) -> None:
    """Show the messages for *app_key*. *items* replaces the real ones (tests).

    *select_id* starts on that message, which is how a Notifications row or a
    toast for a message lands on the message itself.
    """
    import wx

    from quill.ui.dialog_contract import (
        apply_listbox_activation,
        apply_modal_ids,
        bind_close_button,
    )

    if items is None:
        from quill.core.quillville.messages import (
            audience_for_app,
            for_audience,
            load_messages,
            load_state,
        )

        # Only what is tagged for Family News (an untagged, older item is), and
        # not what the person cleared on QuillVille's Notifications page: one
        # person's news, cleared once for every app.
        cleared = set(load_state().cleared)
        items = [
            item
            for item in for_audience(
                load_messages(), audience_for_app(app_key), surface="family_news"
            )
            if item.id not in cleared
        ]
    news = sorted(items, key=lambda item: str(item.date), reverse=True)
    say = _say(host)

    parent = _parent(host)
    dialog = wx.Dialog(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    root = wx.BoxSizer(wx.VERTICAL)
    root.Add(wx.StaticText(dialog, label="&Messages"), 0, wx.LEFT | wx.TOP, 8)
    listbox = wx.ListBox(dialog, choices=[], style=wx.LB_SINGLE)
    listbox.SetHelpText(
        "The family's news for this app, newest first. A row beginning Urgent or "
        "Notice is something to act on. The selected message is in the box below; "
        "Enter opens its details in the browser."
    )
    root.Add(listbox, 1, wx.EXPAND | wx.ALL, 8)
    root.Add(wx.StaticText(dialog, label="Message &text"), 0, wx.LEFT, 8)
    text = wx.TextCtrl(dialog, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
    text.SetHelpText("The selected message in full, to read with the arrow keys.")
    root.Add(text, 1, wx.EXPAND | wx.ALL, 8)

    buttons = wx.BoxSizer(wx.HORIZONTAL)
    buttons.AddStretchSpacer(1)
    details = wx.Button(dialog, wx.ID_OK, label="Open &Details")
    details.SetHelpText(
        "Opens the selected message's own page on the QUILL website, with the "
        "same full text, in your browser."
    )
    more = wx.Button(dialog, label=MORE_INFORMATION_LABEL)
    more.SetHelpText(_MORE_HELP)
    close = wx.Button(dialog, wx.ID_CANCEL, label="Close")
    close.SetHelpText("Closes Family News.")
    for button in (details, more, close):
        buttons.Add(button, 0, wx.LEFT, 6)
    root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)

    def current() -> Any:
        index = listbox.GetSelection()
        return news[index] if news and 0 <= index < len(news) else None

    marked: set[str] = set()

    def show(_event: Any = None) -> None:
        item = current()
        body = message_text(item) if item is not None else _EMPTY
        if text.GetValue() != body:
            text.ChangeValue(body)
            text.SetInsertionPoint(0)
        details.Enable(item is not None)
        # No second link, no button: Tab never lands on one that does nothing.
        if more.Show(bool(item is not None and getattr(item, "more_url", ""))):
            dialog.Layout()
        if item is not None and item.id not in marked:
            marked.add(item.id)
            _mark_seen(item)

    def open_link(url: str) -> None:
        if not url:
            say(_EMPTY)
        elif not _open_url(host, url):
            say(f"Could not open the browser. The page is {url}")

    def open_details(_event: Any = None) -> None:
        item = current()
        open_link(str(item.url) if item is not None else "")

    def open_more(_event: Any = None) -> None:
        item = current()
        open_link(str(getattr(item, "more_url", "")) if item is not None else "")

    listbox.Set([row_label(item) for item in news] or [_EMPTY])
    start = next((i for i, item in enumerate(news) if item.id == select_id), 0)
    listbox.SetSelection(start)
    listbox.Bind(wx.EVT_LISTBOX, show)
    apply_listbox_activation(listbox, open_details)
    details.Bind(wx.EVT_BUTTON, open_details)
    more.Bind(wx.EVT_BUTTON, open_more)
    bind_close_button(dialog, close, modeless=False)
    show()

    apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
    dialog.SetSizerAndFit(root)
    dialog.SetSize(dip_size(dialog, 620, 460))
    listbox.SetFocus()
    try:
        _show_modal_dialog(host, dialog, TITLE)
    finally:
        dialog.Destroy()


def show_message_dialog(host: Any, item: Any, *, can_defer: bool = True) -> str:
    """The once-only dialog for a notice or an urgent message.

    Returns ``"details"`` (Read Online or More Information was chosen; the
    link was handed to the browser), ``"later"`` (Remind Me Later) or
    ``"close"``. The caller decides
    what each means for the shared seen list. *can_defer* is False on the
    message's second and last showing, which leaves Remind Me Later out rather
    than offering a promise that will not be kept.

    The whole message is in a read-only box -- title, date, every paragraph of
    its body -- and the focus starts there, so the reader says the dialog's
    title and then reads the message with the arrows: nothing needs announcing.
    Read Online opens the message's own page, which carries the same text.
    """
    import wx

    from quill.ui.dialog_contract import apply_modal_ids, bind_close_button

    kind = str(getattr(item, "kind", "notice"))
    title = _DIALOG_TITLES.get(kind, "QuillVille notice")
    parent = _parent(host)
    dialog = wx.Dialog(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    root = wx.BoxSizer(wx.VERTICAL)
    root.Add(wx.StaticText(dialog, label="&Message"), 0, wx.LEFT | wx.TOP, 8)
    text = wx.TextCtrl(dialog, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
    text.SetHelpText(
        "A message from the QUILL family about the apps on this computer, in full, "
        "to read with the arrow keys. It is shown once; Family News on every app's "
        "Help menu has it again."
    )
    root.Add(text, 1, wx.EXPAND | wx.ALL, 8)
    text.ChangeValue(message_text(item))
    text.SetInsertionPoint(0)

    buttons = wx.BoxSizer(wx.HORIZONTAL)
    buttons.AddStretchSpacer(1)
    details = wx.Button(dialog, wx.ID_OK, label="Read &Online")
    details.SetHelpText(
        "Opens this message's own page on the QUILL website, with the same full "
        "text, in your browser, and closes the message."
    )
    more_url = str(getattr(item, "more_url", "") or "")
    more = None
    if more_url:  # no second link, no button
        more = wx.Button(dialog, label=MORE_INFORMATION_LABEL)
        more.SetHelpText(_MORE_HELP + " It closes the message.")
    later = None
    if can_defer:
        later = wx.Button(dialog, label="Remind Me &Later")
        later.SetHelpText("Shows this message once more, the next time QuillVille's window opens.")
    close = wx.Button(dialog, wx.ID_CANCEL, label="Close")
    close.SetHelpText("Closes the message. It is not shown again.")
    for button in (details, more, later, close):
        if button is not None:
            buttons.Add(button, 0, wx.LEFT, 6)
    root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)

    choice = {"value": "close"}
    say = _say(host)

    def open_and_close(url: str) -> None:
        choice["value"] = "details"
        dialog.EndModal(wx.ID_OK)
        if url and not _open_url(host, url):
            wx.CallAfter(say, f"Could not open the browser. The page is {url}")

    def on_details(_event: Any) -> None:
        open_and_close(str(getattr(item, "url", "") or ""))

    def on_later(_event: Any) -> None:
        choice["value"] = "later"
        dialog.EndModal(wx.ID_CANCEL)

    details.Bind(wx.EVT_BUTTON, on_details)
    if more is not None:
        more.Bind(wx.EVT_BUTTON, lambda _e: open_and_close(more_url))
    if later is not None:
        later.Bind(wx.EVT_BUTTON, on_later)
    bind_close_button(dialog, close, modeless=False)

    apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
    dialog.SetSizerAndFit(root)
    dialog.SetSize(dip_size(dialog, 560, 420))
    text.SetFocus()
    try:
        _show_modal_dialog(host, dialog, title)
    finally:
        dialog.Destroy()
    return choice["value"]


def open_message_target(host: Any, target: str) -> bool:
    """Open a Notifications row's message target in Family News. False if it is not one.

    The Notifications window calls this before handing a target to the app,
    so a family message recorded by QuillVille opens from any app's list.
    """
    from quill.core.quillville.messages import is_message_target, message_id_from_target

    if not is_message_target(target):
        return False
    own = getattr(host, "open_family_news", None)
    if callable(own):
        own(select_id=message_id_from_target(target))
        return True
    app_key = str(getattr(host, "_app_keymap_id", "") or getattr(host, "_app_id", "") or "quill")
    open_family_news(host, app_key=app_key, select_id=message_id_from_target(target))
    return True
