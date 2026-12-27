"""The AI prompt box every AI window shares: what Enter does there (#2549).

One implementation for the AI Conversation window and Ask
(:mod:`quill.ui.hosted_ai_chat`), Ask Aside (:mod:`quill.ui.hosted_ai_aside`)
and every task window (:mod:`quill.ui.agent_window`, so Do a Document Task, Do
a Project Task and an app's own task), in QUILL and QUILL Lite alike. The rules
-- Enter sends by default, Shift+Enter is a new line, Control+Enter always
sends, an open code block keeps Enter as a new line, an empty box does nothing,
pasting never sends -- are decided in the wx-free
:func:`quill.core.ai.prompt_send.decide`; this module only reads the key and
does what it is told.

**The box is multi-line**, so a prompt can be written in paragraphs and a code
block typed as code. Tab still moves on (no ``TE_PROCESS_TAB``). Positions are
read through ``GetRange`` so a line break counts the way the text does.

**Where the mode is kept.** Both editors' settings carry the same field
(``ai_prompt_send_key``); :func:`remember_host` is told the editor's AI host
each time one of these windows opens, so a change made in a window is saved in
that editor's settings, and a change made in Settings or Preferences is what
the next key press reads. A window opened by an app with no such field (an
app's Ask) keeps the choice for the session only.

**The check box beside every box** (:func:`add_send_key_toggle`, no access key:
Tab reaches it from the box) switches the same setting. Its own checked state is
what the screen reader says, so switching it says nothing else (GATE-13).

**What is spoken.** Only :data:`~quill.core.ai.prompt_send.FENCE_FIRST_TIME`,
once per run of the app, the first time the code-block rule makes a new line
instead of sending: that a key did not send is something only the app knows.
It goes through the window's announcer, so it is brailled too (GATE-BRAILLE).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import wx

from quill.core.ai import prompt_send
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dpi import dip
from quill.ui.spoken_name import set_spoken_name

__all__ = [
    "add_send_key_toggle",
    "handle_prompt_key",
    "make_prompt_box",
    "remember_host",
    "send_key_name",
    "send_mode",
    "set_purpose",
    "set_send_mode",
]

_ENTER_KEYS = (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)


@dataclass
class _Store:
    """The mode, where it is kept, and the boxes and check boxes showing it."""

    settings: Any = None
    save: Callable[[], Any] | None = None
    memory: str = prompt_send.DEFAULT_MODE
    told_fence: bool = False
    toggles: list[Any] = field(default_factory=list)
    boxes: list[tuple[Any, str]] = field(default_factory=list)


_STORE = _Store()


def remember_host(host: Any) -> None:
    """Keep the mode in *host*'s settings from now on, where it has the field.

    *host* is an editor's HostedAiMixin (its ``_ai_host()`` is asked) or the AI
    host itself. A host without the field leaves the store as it was.
    """
    try:
        find = getattr(host, "_ai_host", None)
        ai_host = find() if callable(find) else host
        settings = getattr(ai_host, "settings", None)
    except Exception:  # noqa: BLE001 - no settings is the session's memory
        return
    if settings is None or not hasattr(settings, prompt_send.SETTING):
        return
    _STORE.settings = settings
    save = getattr(ai_host, "save_settings", None)
    _STORE.save = save if callable(save) else None


def send_key_name() -> str:
    """The key that sends a prompt now, for a sentence built at run time."""
    return prompt_send.send_key_name(send_mode())


def send_mode() -> str:
    """The mode in use now: the editor's setting, else this session's choice."""
    if _STORE.settings is not None:
        return prompt_send.normalize_mode(getattr(_STORE.settings, prompt_send.SETTING, ""))
    return _STORE.memory


def set_send_mode(mode: str) -> None:
    """Choose *mode*, save it, and bring every open box and check box up to date."""
    value = prompt_send.normalize_mode(mode)
    _STORE.memory = value
    if _STORE.settings is not None:
        setattr(_STORE.settings, prompt_send.SETTING, value)
        if _STORE.save is not None:
            try:
                _STORE.save()
            except Exception:  # noqa: BLE001 - kept for the session even unsaved
                pass
    _refresh()


def _refresh() -> None:
    mode = send_mode()
    _STORE.toggles = [toggle for toggle in _STORE.toggles if toggle]
    for toggle in _STORE.toggles:
        toggle.SetValue(mode == prompt_send.CTRL_ENTER)
    _STORE.boxes = [(box, what) for box, what in _STORE.boxes if box]
    for box, what in _STORE.boxes:
        box.SetHelpText(prompt_send.field_help(mode, what))


def make_prompt_box(
    parent: wx.Window,
    *,
    name: str,
    purpose: str,
    send: Callable[[], None],
    announce: Callable[[str], None],
    steer: Callable[[], None] | None = None,
    lines: int = 3,
    task_draft: bool = False,
) -> wx.TextCtrl:
    """A multi-line prompt box named *name*, whose send key follows the setting.

    *purpose* is the first sentence of its F1 help (what to type there); the
    keys are added to it, and change with the setting. *send* runs on a send
    key, *steer* on Control+Shift+Enter where the window can steer.
    """
    if task_draft:
        from quill.ui.agent_native_draft import TaskDraftControl

        box = TaskDraftControl(parent, style=wx.TE_MULTILINE)
    else:
        box = wx.TextCtrl(parent, style=wx.TE_MULTILINE)
    set_accessible_name(box, name)
    set_spoken_name(box, name)  # no label stands before it: the reader needs this
    box.SetHelpText(prompt_send.field_help(send_mode(), purpose))
    box.SetMinSize(wx.Size(-1, box.GetCharHeight() * max(1, lines) + dip(box, 10)))
    box.Bind(
        wx.EVT_CHAR_HOOK,
        lambda event: handle_prompt_key(box, event, send, announce, steer=steer),
    )
    _STORE.boxes.append((box, purpose))
    return box


def set_purpose(box: Any, purpose: str) -> None:
    """Give *box* a different first sentence of F1 help; the keys still follow it."""
    _STORE.boxes = [(b, what) for b, what in _STORE.boxes if b and b is not box]
    _STORE.boxes.append((box, purpose))
    box.SetHelpText(prompt_send.field_help(send_mode(), purpose))


def handle_prompt_key(
    box: Any,
    event: Any,
    send: Callable[[], None],
    announce: Callable[[str], None],
    *,
    steer: Callable[[], None] | None = None,
) -> None:
    """One key press in a prompt box: send, steer, a new line, nothing, or pass on."""
    if event.GetKeyCode() not in _ENTER_KEYS:
        event.Skip()
        return
    caret = box.GetInsertionPoint()
    before = box.GetRange(0, caret)
    whole = before + box.GetRange(caret, box.GetLastPosition())
    action = prompt_send.decide(
        send_mode(),
        whole,
        len(before),
        ctrl=event.ControlDown(),
        shift=event.ShiftDown(),
        alt=event.AltDown(),
        can_steer=steer is not None,
    )
    if action is None:
        event.Skip()
    elif action == prompt_send.SEND:
        send()
    elif action == prompt_send.STEER and steer is not None:
        steer()
    elif action in (prompt_send.NEW_LINE, prompt_send.FENCE_NEW_LINE):
        box.WriteText("\n")
        if action == prompt_send.FENCE_NEW_LINE and not _STORE.told_fence:
            _STORE.told_fence = True
            announce(prompt_send.FENCE_FIRST_TIME)
    # NOTHING: an empty box. Consumed, and silent: nothing new happened.


def add_send_key_toggle(parent: wx.Window, sizer: wx.Sizer, *, border: int = 8) -> wx.CheckBox:
    """The check box that switches the send key, built right after a prompt box.

    No access key: these windows are dense, and Tab from the box lands on it.
    """
    toggle = wx.CheckBox(parent, label=prompt_send.TOGGLE_LABEL)
    set_accessible_name(toggle, prompt_send.TOGGLE_LABEL)
    toggle.SetHelpText(
        "When checked, Enter makes a new line in the box above and Control Enter "
        "sends. When not checked, the default, Enter sends and Shift Enter makes a "
        "new line. The same choice as Key that sends an AI prompt in the settings, "
        "and it changes every AI window at once."
    )
    toggle.SetValue(send_mode() == prompt_send.CTRL_ENTER)
    toggle.Bind(
        wx.EVT_CHECKBOX,
        lambda _e: set_send_mode(
            prompt_send.CTRL_ENTER if toggle.GetValue() else prompt_send.ENTER
        ),
    )
    _STORE.toggles.append(toggle)
    sizer.Add(toggle, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, border)
    return toggle
