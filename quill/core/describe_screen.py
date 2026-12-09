"""Describe what is on the screen: the words, for both editors (#2282).

One chord anywhere answers "what does this inaccessible window show?". Four
things can be described -- the whole screen, the active window, the focused
item, or the picture on the clipboard -- and every one goes the same way: the
pixels are captured on this computer, read for text on this computer first, and
only then sent to the person's own AI connection, with its consent and
capability gates, for a description.

This module is the part of that with no pixels and no windows in it: what each
kind is called, what the AI is asked, how a short spoken summary is cut from a
long answer, and how the full result is laid out to read. The capture itself is
:mod:`quill.platform.windows.describe_capture`; the commands are
:mod:`quill.ui.describe_screen_commands`, shared by QUILL and QUILL Lite.

**Text first.** A describer asked to describe a screen full of text invents
text: it paraphrases, it guesses at words too small to read, and the person
hears something confident and wrong. So the picture is read on this computer
first (Windows OCR, no network). When the capture is mostly text
(:func:`is_text_heavy`), the text read here is what the result window shows
first, and the AI is told that the text has been read already and is asked only
for what text alone cannot say -- what kind of screen it is, its layout, its
pictures. The AI never gets the chance to make text up.

**Labelled as AI.** Every result says which part was written by AI and that it
can be wrong; the text read on this computer is labelled as that.

The idea comes from Kelly Ford's QuickDescribe (TheIdeaPlace, MIT licence);
QUILL re-implements it and copies no code.

wx-free, strict-typed and network-free.
"""

from __future__ import annotations

import re
from typing import Literal

__all__ = [
    "MODES",
    "MODE_COMMANDS",
    "MODE_TITLES",
    "TEXT_HEAVY_WORDS",
    "DescribeMode",
    "default_bindings",
    "describe_prompt",
    "is_text_heavy",
    "result_text",
    "spoken_summary",
    "word_count",
]

DescribeMode = Literal["screen", "window", "focus", "clipboard"]

#: Every kind, in the order the menus list them.
MODES: tuple[DescribeMode, ...] = ("screen", "window", "focus", "clipboard")

#: The command title for each kind: the menu row, the window title and the
#: Global Hotkeys row all say this.
MODE_TITLES: dict[DescribeMode, str] = {
    "screen": "Describe the Screen",
    "window": "Describe the Active Window",
    "focus": "Describe the Focused Item",
    "clipboard": "Describe the Clipboard Picture",
}

#: ``(QUILL command id, QUILL Lite handler)`` for each kind. One table, so the
#: editors' ids, the Global Hotkeys allowlist and the parity table agree.
MODE_COMMANDS: dict[DescribeMode, tuple[str, str]] = {
    "screen": ("tools.describe_screen", "cmd_describe_screen"),
    "window": ("tools.describe_window", "cmd_describe_window"),
    "focus": ("tools.describe_focus", "cmd_describe_focus"),
    "clipboard": ("tools.describe_clipboard_picture", "cmd_describe_clipboard_picture"),
}


def default_bindings() -> dict[str, str]:
    """The four commands' in-app chords for ``DEFAULT_KEYMAP``: none, on purpose.

    Measured 2026-12-09: all twenty-six Ctrl+Alt+Shift letters and ten digits
    are already an editor or family key, and the few chords free in both
    editors are AltGr characters (a bare Ctrl+Alt with punctuation), Alt+F4
    neighbours (rule 4) or the show-and-hide suggestions. Their key is a
    **system-wide** one instead, in QUILL's Tools > Global Hotkeys: Describe the
    Active Window has Ctrl+Alt+Shift+F11 by default
    (``family_chords.DEFAULT_GLOBAL_HOTKEYS``), which works inside QUILL too
    because QUILL owns it; the other three are offered there, off until chosen.
    QUILL Lite has the same rows with the same (no) chords (rule 2); the rule 8
    reasons are in the family gate.
    """
    return {command_id: "" for command_id, _handler in MODE_COMMANDS.values()}


#: What each kind is, in a sentence's middle: "a picture of the active window".
_WHAT: dict[DescribeMode, str] = {
    "screen": "the whole screen",
    "window": "the active window",
    "focus": "the item that has focus",
    "clipboard": "the picture on the clipboard",
}

#: At or past this many words read on this computer, a capture is mostly text.
#: Forty is a dialog's worth: a message box with a paragraph in it is text-heavy,
#: a toolbar with a dozen button names is not.
TEXT_HEAVY_WORDS = 40

#: How many words the spoken summary may run to before it is cut.
_SUMMARY_WORDS = 30

_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def word_count(text: str) -> int:
    """How many words *text* holds; punctuation and stray symbols are not words."""
    return len(_WORD.findall(text or ""))


def is_text_heavy(screen_text: str) -> bool:
    """Whether the text read on this computer is most of what the picture shows."""
    return word_count(screen_text) >= TEXT_HEAVY_WORDS


def describe_prompt(
    mode: DescribeMode,
    *,
    screen_text: str = "",
    label: str = "",
    focus_role: str = "",
    focus_name: str = "",
) -> str:
    """The question sent with the picture.

    *label* names the window or picture ("Settings (File Explorer)"); *focus_role*
    and *focus_name* are what the accessibility tree says about a focused item,
    which helps the AI and costs nothing. *screen_text* is the text read on this
    computer; when it is most of the picture the AI is told not to repeat it.
    """
    what = _WHAT[mode]
    parts = [f"This is a picture of {what}, captured for a blind person who cannot see it."]
    if label:
        parts.append(f"It is labelled: {label}.")
    if mode == "focus" and (focus_role or focus_name):
        said = " ".join(bit for bit in (focus_role, f'"{focus_name}"' if focus_name else "") if bit)
        parts.append(f"The accessibility tree calls the focused item: {said}.")
    if is_text_heavy(screen_text):
        parts.append(
            "The text in it has already been read on the person's computer and they "
            "will read that text themselves, so do not transcribe, quote or guess at "
            "any words. Start with one short sentence saying what kind of screen this "
            "is. Then describe only what the text alone does not say: the layout, the "
            "controls and where they sit, pictures, icons, colours that carry meaning, "
            "and anything that looks selected, highlighted, disabled or in an error state."
        )
    else:
        parts.append(
            "Start with one short sentence that says what it is. Then describe it fully: "
            "what is shown, where things are, any text exactly as written, and anything "
            "that looks selected, highlighted, disabled or in an error state. If some "
            "text is too small or blurred to read, say so rather than guessing."
        )
    parts.append("Plain sentences only, no Markdown.")
    return " ".join(parts)


def spoken_summary(description: str, *, limit: int = _SUMMARY_WORDS) -> str:
    """The first sentence of *description*, cut at *limit* words: what is said aloud.

    The rest is in the result window, so the summary only has to tell somebody
    whether the window is worth reading. An answer that is one enormous
    sentence is cut at a word boundary and marked with an ellipsis rather than
    read to its end.
    """
    text = " ".join((description or "").split())
    if not text:
        return ""
    first = _SENTENCE_END.split(text, maxsplit=1)[0]
    words = first.split(" ")
    if len(words) <= limit:
        return first
    return " ".join(words[:limit]).rstrip(",;:") + "..."


def result_text(
    mode: DescribeMode,
    description: str,
    *,
    screen_text: str = "",
    label: str = "",
) -> str:
    """The whole result, as the window shows it and Copy copies it.

    Text-heavy captures put the text read on this computer first, then what the
    AI says about the rest; everything else puts the AI's description first and
    any text read here after it, so a few button names are there to check the
    description against. Both parts say who wrote them.
    """
    what = _WHAT[mode]
    about = f"{what}, {label}" if label else what
    ai_part = (
        f"Description of {about}, written by AI. It can be wrong.\n\n{description.strip()}"
        if description.strip()
        else "The AI sent back no description."
    )
    text = (screen_text or "").strip()
    if not text:
        return ai_part
    read_here = f"Text read on this computer from {about}:\n\n{text}"
    if is_text_heavy(text):
        return f"{read_here}\n\n{ai_part}"
    return f"{ai_part}\n\n{read_here}"
