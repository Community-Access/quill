"""An AI answer as it should be *heard*: the speech-safe funnel for AI output.

AI models answer in Markdown whether or not anybody asked them to. On screen
that is harmless; spoken, it is noise -- "star star Note star star", "hash hash
Summary", a link read out as its whole address. QUILL has had the cure since
5a.10 in :func:`quill.core.speech_text.prepare_for_speech`, and until
2026-10-16 only the Mastodon reader used it. This module is the one place every
*spoken* AI path goes through instead of each one deciding for itself:

* the free AI's answers when they are delivered to the cursor or the
  clipboard (``quill/ui/hosted_ai_answers.py``), where the answer is spoken
  because focus does not move;
* each reply in an AI conversation (``quill/ui/hosted_ai_chat.py``), in both
  editors;
* Ask Quill's replies -- announced, read aloud by the local voice, or spoken by
  an AI voice (:mod:`quill.core.ai.voice_reply`) -- and its streamed progress
  (``quill/ui/assistant_panel.py``).

**Only what is spoken changes.** The text inserted into a document, put on the
clipboard, shown in the AI Result window or written to a conversation's
transcript is the answer exactly as it arrived, Markdown and all: a person who
asked for a Markdown table gets a Markdown table. What the screen reader is
handed is the words: emphasis markers, heading hashes, list bullets and link
addresses removed, a link's label kept, an image read as "image, <its
description>", and a fenced code block said as "code block" (the code itself is
in the document or the window, where it can be read character by character).

**A code block says what it is** (#2530): "Code block, Python, 14 lines", so a
listener knows what was skipped and how much of it there is.

**A long reply is not read out when it arrives** (#2530).
:func:`spoken_delivery` is what the conversation windows say for a new reply:
all of a short one, and for one over :data:`LONG_REPLY_WORDS` words its first
sentence and how much more there is ("And 412 more words."). The whole reply is
in the transcript, Alt+1 reads it in full, and Read in QUILL opens it as a
document. There is no setting: reading 900 words aloud to find one sentence is
never what was wanted, and a key that reads it all is one press away.

wx-free and strict-typed.
"""

from __future__ import annotations

import re

from quill.core.speech_text import first_sentence, prepare_for_speech

__all__ = [
    "LONG_REPLY_WORDS",
    "describe_code_blocks",
    "first_sentence_and_length",
    "is_long_reply",
    "speakable_answer",
    "speakable_line",
    "spoken_delivery",
]

#: A reply of more words than this is announced by its first sentence and its
#: length. About twenty seconds of speech at an ordinary rate.
LONG_REPLY_WORDS = 60

_FENCE_LINE = re.compile(r"^\s*(```+|~~~+)\s*([A-Za-z0-9_+#.-]*)")

#: What a fence's language tag is called aloud. Anything else is said as written.
_LANGUAGE_NAMES: dict[str, str] = {
    "py": "Python",
    "python": "Python",
    "js": "JavaScript",
    "javascript": "JavaScript",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "cs": "C sharp",
    "csharp": "C sharp",
    "c#": "C sharp",
    "cpp": "C plus plus",
    "c++": "C plus plus",
    "sh": "shell",
    "bash": "shell",
    "shell": "shell",
    "ps1": "PowerShell",
    "powershell": "PowerShell",
    "md": "Markdown",
    "markdown": "Markdown",
    "html": "HTML",
    "css": "CSS",
    "json": "JSON",
    "yaml": "YAML",
    "yml": "YAML",
    "xml": "XML",
    "sql": "SQL",
    "txt": "text",
    "text": "text",
}


def _code_block_words(language: str, lines: int) -> str:
    """ "Code block, Python, 14 lines." -- what one fenced block is called."""
    parts = ["Code block"]
    tag = language.strip().lower()
    if tag:
        parts.append(_LANGUAGE_NAMES.get(tag, language.strip()))
    if lines == 0:
        parts.append("empty")
    else:
        parts.append(f"{lines} line{'' if lines == 1 else 's'}")
    return ", ".join(parts) + "."


def _counted(lines: list[str]) -> int:
    """How many lines a block holds, blank lines at its ends aside."""
    start, end = 0, len(lines)
    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1
    return end - start


def describe_code_blocks(text: str) -> str:
    """*text* with every fenced code block replaced by a sentence naming it.

    "Code block, Python, 14 lines." on a line of its own, so the sentence
    before it still ends where it ended. A fence that is never closed counts
    to the end of the text. Blank lines at either end of a block do not count.
    """
    out: list[str] = []
    language = ""
    marker = ""
    block: list[str] | None = None
    for line in (text or "").split("\n"):
        fence = _FENCE_LINE.match(line)
        if block is None:
            if fence:
                marker, language, block = fence.group(1)[0], fence.group(2), []
            else:
                out.append(line)
            continue
        if fence and fence.group(1)[0] == marker and not fence.group(2):
            out.append(_code_block_words(language, _counted(block)))
            block = None
            continue
        block.append(line)
    if block is not None:
        out.append(_code_block_words(language, _counted(block)))
    return "\n".join(out)


def speakable_answer(text: str) -> str:
    """*text* with its Markdown reduced to words and speech hazards scrubbed.

    Line breaks are kept, because a reader pauses at them and a local voice
    reading a long answer is easier to follow with its paragraphs intact.
    """
    return prepare_for_speech(describe_code_blocks(text or ""), markdown=True)


def is_long_reply(text: str) -> bool:
    """Whether *text*, as it would be spoken, is over :data:`LONG_REPLY_WORDS`."""
    return len(speakable_line(text).split()) > LONG_REPLY_WORDS


def spoken_delivery(text: str) -> str:
    """What is said when a reply arrives: a short one whole, a long one begun.

    A long reply is its first sentence and one clause with how much more there
    is: "The migration ran cleanly. And 412 more words."
    """
    whole = speakable_line(text)
    if len(whole.split()) <= LONG_REPLY_WORDS:
        return whole
    return first_sentence_and_length(text)


def first_sentence_and_length(text: str) -> str:
    """The first sentence of *text* as words, then how many more words follow.

    A heading or a label line ("Summary") says nothing on its own, so the
    sentence under it goes with it. A first "sentence" longer than
    :data:`LONG_REPLY_WORDS` (a reply written as one paragraph with no full
    stop) is cut at that many words. Text that is one sentence comes back as
    it is, with nothing about more words.
    """
    words = speakable_line(text).split()
    if not words:
        return ""
    spoken = speakable_answer(text).strip()
    first = first_sentence(spoken)
    if first and first[-1] not in ".!?":
        after = first_sentence(spoken[len(first) :])
        first = f"{first.rstrip(':')}. {after}" if after else first
    opening = first.split()
    if not opening or len(opening) > LONG_REPLY_WORDS:
        opening = words[:LONG_REPLY_WORDS]
    rest = len(words) - len(opening)
    first = " ".join(opening)
    if rest <= 0:
        return first
    if first[-1] not in ".!?":
        first += "."
    return f"{first} And {rest} more word{'' if rest == 1 else 's'}."


def speakable_line(text: str) -> str:
    """:func:`speakable_answer` collapsed onto one line, for an announcement.

    The Markdown is stripped *before* the whitespace is collapsed: a heading or
    a bullet is only recognisable at the start of a line, so collapsing first
    would leave every "#" and "-" behind to be spoken.
    """
    return " ".join(speakable_answer(text).split())
