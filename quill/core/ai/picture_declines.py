"""When an AI declines to describe a picture: noticing it, and asking differently.

QUILL Studio's Describe a Folder and Describe Again treat a declined picture as
its own state -- not described, not a failure, and not counted toward the run's
ceiling -- because a blind person cannot see why a picture is missing from the
results, and sending the same request again never helps: the prompt has to
change. This follows Kelly Ford's Image Description Toolkit (MIT;
``idt_core/pipeline.py`` and ``docs/apple-intelligence-safety-refusals.md``);
QUILL re-implements the idea and copies no code.

* :func:`is_declined` is deliberately **conservative**. An answer counts as
  declined only when it is short (a real description is rarely under 400
  characters *and* opens with an apology) and its opening sentence is a refusal
  to help, describe or comply. "I can't identify the person, but the picture
  shows..." is a description with a caveat, and stays one.
* :func:`is_declined_failure` reads the one refusal signal a provider gives
  QUILL today: a failure whose sentence names a content or safety policy.
* :func:`retry_styles` is the ladder: the Technical style, then the Artistic
  one -- never the style already tried, and never anything for a custom prompt,
  whose words are the person's own and are not QUILL's to rewrite.

wx-free, strict-typed and network-free.
"""

from __future__ import annotations

import re

__all__ = [
    "RETRY_STYLES",
    "declined_reason",
    "is_declined",
    "is_declined_failure",
    "retry_styles",
    "retry_words",
]

#: The styles a declined picture is asked again in, in order.
RETRY_STYLES: tuple[str, ...] = ("technical", "artistic")

#: A refusal is short; anything longer is a description, whatever it opens with.
_LONGEST_REFUSAL = 400

_APOLOGY = r"(?:(?:i'm|i am|i’m)\s+(?:sorry|afraid)|sorry|unfortunately|i apologi[sz]e)"
_CANNOT = (
    r"(?:can(?:'|’)?t|cannot|can not|won(?:'|’)?t|will not|am (?:not )?able to|"
    r"(?:'|’)m (?:not )?able to|am unable to|(?:'|’)m unable to|"
    r"must decline to|have to decline to|need to decline to|am not comfortable|"
    r"(?:'|’)m not comfortable)"
)
_ACTION = (
    r"(?:help(?:ing)?|assist(?:ing)?|describ(?:e|ing)|"
    r"provid(?:e|ing) (?:a |any )?(?:description|details|information)|"
    r"comply|fulfil+|process|do that|analy[sz](?:e|ing)|view|look at|engag(?:e|ing)|"
    r"discuss|share)"
)
_REFUSAL = re.compile(
    rf"^\W*(?:{_APOLOGY}[,.!]?\s*(?:but\s+)?)?i\s*{_CANNOT}\s+(?:with\s+)?{_ACTION}\b",
    re.IGNORECASE,
)
_DECLINE = re.compile(
    r"^\W*(?:i\s+(?:must|have to|need to)\s+decline|"
    r"(?:this|that|the|your) (?:image|picture|photo|request) (?:violates|goes against|"
    r"is against|may violate|appears to violate))",
    re.IGNORECASE,
)
_POLICY = re.compile(
    r"content[ _-]?(?:policy|filter|management|moderation)|safety (?:system|filter|policy|"
    r"settings?)|responsible ai|usage polic(?:y|ies)|blocked (?:by|for) safety|"
    r"finish_?reason\W+(?:safety|content_filter)|flagged as (?:unsafe|inappropriate)|"
    # The words every provider's decline is said in (provider_refusals, #2612).
    r"declined (?:the|this|your) request",
    re.IGNORECASE,
)
_FIRST_SENTENCE = re.compile(r"^(.+?[.!?])(?:\s|$)", re.DOTALL)


def _opening(text: str) -> str:
    plain = " ".join(text.split())
    match = _FIRST_SENTENCE.match(plain)
    return match.group(1) if match else plain


def is_declined(text: str) -> bool:
    """Whether an answer is the AI declining to describe the picture, not a description."""
    plain = " ".join(text.split())
    if not plain or len(plain) > _LONGEST_REFUSAL:
        return False
    opening = _opening(plain)
    return bool(_REFUSAL.search(opening) or _DECLINE.search(opening))


def is_declined_failure(sentence: str) -> bool:
    """Whether a failed request was the provider refusing on a content or safety policy."""
    return bool(_POLICY.search(sentence or ""))


def declined_reason(text: str, *, longest: int = 140) -> str:
    """The AI's own reason, its first sentence, short enough to say in a list."""
    opening = _opening(text).strip()
    if len(opening) <= longest:
        return opening
    cut = opening[: longest - 1]
    return cut[: cut.rfind(" ")].rstrip(" ,;:") + "…" if " " in cut else cut + "…"


def retry_styles(style: str) -> tuple[str, ...]:
    """The styles to try after *style* was declined: none for a custom prompt."""
    from quill.core.ai.vision_prompts import BUILTIN_STYLE_IDS

    if style not in BUILTIN_STYLE_IDS:
        return ()
    return tuple(s for s in RETRY_STYLES if s != style)


def retry_words(style: str) -> str:
    """ "the Technical style, then the Artistic style", for the one question, or ""."""
    from quill.core.ai.vision_prompts import BUILTIN_TITLE_BY_ID

    titles = [f"the {BUILTIN_TITLE_BY_ID[s]} style" for s in retry_styles(style)]
    return ", then ".join(titles)
