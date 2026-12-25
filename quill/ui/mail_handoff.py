"""The family's one mail handoff: clipboard first, then the mail program, then one sentence.

Every "write to us by email" door uses this (Get Help from Support in every
app, through :mod:`quill.ui.support_dialog`; the crash report, through
:mod:`quill.ui.crash_report_mail`). The wording and the order live in
:mod:`quill.core.mail_handoff`; this is the wx side.

Two calls, and a caller needs nothing more:

* :func:`send_mail` -- puts To, Subject and the whole message on the
  clipboard, asks Windows to open the ``mailto:`` address, and says one
  sentence covering both through the host's announcement path (so it is
  brailled too, GATE-BRAILLE). When Windows says nothing answered, it says so
  in a message box as well. Returns True when Windows said a program answered.
* :func:`copy_mail` -- the **Copy message and address** choice: copies, opens
  nothing, says so.

*host* is any app's window or shell: it may offer ``_announce`` (or an
``announcer.say``), ``_show_message_box``, ``_copy_to_clipboard`` and a
``frame``; whatever it lacks falls back to the shared contract. *launch*
replaces the call that opens the address and *show_box* the message box
(tests open and show nothing).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.mail_handoff import (
    DEFAULT_OPENED,
    MailDraft,
    clipboard_text,
    copied_sentence,
    not_copied_sentence,
    opened_sentence,
)

__all__ = ["MailDraft", "copy_mail", "launch_address", "send_mail"]


def send_mail(
    host: Any,
    draft: MailDraft,
    *,
    opened: str = DEFAULT_OPENED,
    title: str = "Email",
    launch: Callable[[str], bool] | None = None,
    show_box: Callable[[Any, str, str], None] | None = None,
) -> bool:
    """Copy *draft*, open its address, and say both in one sentence. True when one answered.

    The copy comes first and always: Windows can report that a mail program
    answered when none did (a handler left pointing at an app that is gone).
    False leaves the caller's window open, so what was typed is still there.
    """
    copied = copy_to_clipboard(host, clipboard_text(draft))
    if (launch or launch_address)(draft.url):
        sentence = opened_sentence(draft, opened)
        if not copied:
            sentence = f"{opened.rstrip()} {not_copied_sentence(draft)}"
        announce(host, sentence)
        return True
    where = (
        "The whole message and the address are on your clipboard."
        if copied
        else "Copy what you typed before closing this."
    )
    (show_box or _box)(
        host,
        "This computer has no mail program set up to answer, so nothing was "
        f"opened.\n\nWrite to {draft.to} however you normally send "
        f"email -- webmail is fine. {where}",
        title,
    )
    announce(host, f"No mail program answered. Write to {draft.to}. {where}")
    return False


def copy_mail(host: Any, draft: MailDraft) -> bool:
    """Copy message and address: the clipboard only, nothing opened. True when copied."""
    copied = copy_to_clipboard(host, clipboard_text(draft))
    announce(host, copied_sentence(draft) if copied else not_copied_sentence(draft))
    return copied


# -- host plumbing --------------------------------------------------------------
#
# Every app reaches this, and they do not all have the same shell: QUILL and
# the AppShellFrame apps carry _show_modal_dialog/_announce, while QuillBeacon
# and QUILL Lite are plain frames. So each helper asks the host for the method
# and falls back to the shared contract rather than requiring one shape.


def parent_of(host: Any) -> Any:
    """The window to parent a message box on."""
    return getattr(host, "frame", host)


def announce(host: Any, text: str) -> None:
    """Say *text* through the host's announcement path. Never raises."""
    speak = getattr(host, "_announce", None)
    if not callable(speak):
        # QuillBeacon speaks through an Announcer rather than the shell's
        # method name; without this its messages would be shown and never said.
        announcer = getattr(host, "announcer", None)
        say = getattr(announcer, "say", None)
        speak = (lambda message: say(message, "normal")) if callable(say) else None
    if callable(speak):
        try:
            speak(text)
        except Exception:  # noqa: BLE001 - speech must never break the flow
            pass


def _box(host: Any, text: str, title: str) -> None:
    message_box(host, text, title=title)


def message_box(host: Any, text: str, *, title: str) -> None:
    """An OK message box through the host's path, or the shared contract."""
    import wx

    box = getattr(host, "_show_message_box", None)
    if callable(box):
        box(text, title, wx.OK | wx.ICON_INFORMATION)
        return
    from quill.ui.dialog_contract import show_message_box

    show_message_box(
        text,
        title,
        wx.OK | wx.ICON_INFORMATION,
        parent_of(host),
        announce=getattr(host, "_announce", None),
    )


def copy_to_clipboard(host: Any, text: str) -> bool:
    """Put *text* on the clipboard (the host's way first). True when it is there."""
    copy = getattr(host, "_copy_to_clipboard", None)
    if callable(copy):
        try:
            return bool(copy(text))
        except Exception:  # noqa: BLE001 - a clipboard failure is never fatal
            return False
    import wx

    try:
        if wx.TheClipboard.Open():
            try:
                wx.TheClipboard.SetData(wx.TextDataObject(text))
            finally:
                wx.TheClipboard.Close()
            return True
    except Exception:  # noqa: BLE001 - a clipboard failure is never fatal
        pass
    return False


def launch_address(url: str) -> bool:
    """Hand a ``mailto:`` *url* to Windows. False when nothing answered.

    The stdlib goes first on purpose. ``webbrowser.open`` reaches
    ``os.startfile`` on Windows, which is ShellExecute -- the call that knows
    what a ``mailto:`` is. ``wx.LaunchDefaultBrowser`` is documented for web
    addresses, and a wx build that quietly hands a mailto to a browser would
    look like it worked while the message went nowhere.
    """
    try:
        import webbrowser

        if bool(webbrowser.open(url)):
            return True
    except Exception:  # noqa: BLE001 - fall through to wx
        pass
    try:
        import wx

        return bool(wx.LaunchDefaultBrowser(url))
    except Exception:  # noqa: BLE001 - no handler is a normal outcome here
        return False
