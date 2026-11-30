"""Prompts whose Cancel, Escape and close box are never an answer.

Family #3851: a text prompt that returned ``""`` for Cancel could not be told
from an empty answer, so a caller wrote the edit anyway; a Yes/No question
read Escape as "No" and went ahead with the write; a form with typed input
closed on Escape and lost it. These helpers give the three cases one shape:

* :func:`ask_text` returns ``None`` on Cancel, Escape or the close box, and a
  string (possibly empty) only when the person pressed OK. Callers test
  ``is None``; they never test truthiness, because ``""`` is a real answer
  ("no description").
* :func:`ask_yes_no_cancel` returns ``True``, ``False`` or ``None``; ``None``
  means stop, do nothing.
* :func:`confirm_discard` asks "Discard what you typed?" with No as the
  default, and only when there is something to lose.

Every dialog goes through :func:`quill.ui.dialog_contract.show_modal_dialog`
(or ``show_message_box``) so the keyboard contract and the transition cues
are the ones every other window has. A caller that owns its own modal
runner passes it as *show_modal*.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.dialog_contract import show_message_box, show_modal_dialog

__all__ = ["ask_text", "ask_yes_no_cancel", "confirm_discard"]

ShowModal = Callable[[Any, str], int]


def ask_text(
    parent: Any,
    title: str,
    prompt: str,
    *,
    value: str = "",
    multiline: bool = False,
    show_modal: ShowModal | None = None,
    wx_module: Any = None,
) -> str | None:
    """Ask for a line (or paragraph) of text.

    Returns the trimmed text when the person pressed OK (``""`` is an honest
    "nothing"), and ``None`` when they pressed Cancel, Escape or the close box.
    """
    if wx_module is None:
        import wx as wx_module
    wx = wx_module
    runner = show_modal or (lambda dialog, label: show_modal_dialog(dialog, label))
    style = wx.OK | wx.CANCEL | (wx.TE_MULTILINE if multiline else 0)
    with wx.TextEntryDialog(parent, prompt, title, value, style=style) as dialog:
        dialog.SetName(prompt.rstrip(":"))
        if runner(dialog, title) != wx.ID_OK:
            return None
        return str(dialog.GetValue()).strip()


def ask_yes_no_cancel(
    parent: Any,
    title: str,
    question: str,
    *,
    show_modal: ShowModal | None = None,
    wx_module: Any = None,
) -> bool | None:
    """Yes is ``True``, No is ``False``, Cancel / Escape / the close box is ``None``.

    For a question where "No" still *does* something (open it as a draft or
    not): a plain Yes/No box cannot tell "No" from "never mind", so Escape
    would carry on with the write.
    """
    if wx_module is None:
        import wx as wx_module
    wx = wx_module
    runner = show_modal or (lambda dialog, label: show_modal_dialog(dialog, label))
    style = wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION
    with wx.MessageDialog(parent, question, title, style) as dialog:
        answer = runner(dialog, title)
    if answer == wx.ID_YES:
        return True
    if answer == wx.ID_NO:
        return False
    return None


def confirm_discard(
    parent: Any,
    what: str,
    *,
    has_input: bool = True,
    title: str = "Discard?",
    wx_module: Any = None,
) -> bool:
    """True when it is fine to throw *what* away.

    No question when there is nothing to lose (*has_input* False). Otherwise a
    Yes/No question whose default is No, so Escape and the close box keep the
    input rather than destroy it. *what* reads after "Discard": ``"this
    comment"``.
    """
    if not has_input:
        return True
    if wx_module is None:
        import wx as wx_module
    wx = wx_module
    answer = show_message_box(
        f"Discard {what}? What you typed will be lost.",
        title,
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        parent,
    )
    return bool(answer == wx.YES)
