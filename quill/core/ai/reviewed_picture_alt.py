"""A single approved vision request for four editable picture descriptions."""

from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import field as dataclass_field

from quill.core.ai.text_only import with_family_instruction
from quill.core.ai.vision import build_image_description_body
from quill.core.assistant_ai import (
    _post_chat,
    _validate_endpoint_security,
    build_chat_headers,
    chat_endpoint,
    load_provider_api_key,
)

LENGTHS = {
    "Concise": "a compact phrase",
    "Short": "one purpose-aware sentence",
    "Medium": "two or three sentences with relevant context",
    "Long / extended description": (
        "a fuller description for a complex picture, in plain sentences; "
        "separate parts with line breaks, never nested JSON"
    ),
}


#: Why the picture is there, in the W3C images tutorial's order, and what each
#: purpose asks of the drafts. The purpose decides what good alternative text
#: is far more than the length does: a logo that is a link is described by
#: where it goes, a scanned sign by its words, a chart by its point.
PURPOSES = {
    "Informative": (
        "The picture gives information: say what it shows that matters where it is "
        "used. Never begin with 'image of' or 'picture of'."
    ),
    "Decorative": "",  # never sent: its alternative text is empty, on purpose
    "Functional": (
        "The picture is a link or a button: say what it does or where it goes, not "
        "what it looks like."
    ),
    "Image of text": (
        "The picture is mostly words: give the words exactly as written, in reading "
        "order, and only the words you can read. Never fill in a word you cannot read."
    ),
    "Complex": (
        "The picture is a chart, diagram, map or form: the shorter drafts name it and "
        "give its main point; the long draft gives the data or detail in plain sentences."
    ),
}
DECORATIVE = "Decorative"
#: The key a drafts dictionary keeps its purpose under, beside the four lengths,
#: so every host (a Scan page, a shared frame) carries it without a new argument.
PURPOSE_KEY = "Purpose"
#: What a person hears and reads about a decorative picture, everywhere.
DECORATIVE_NOTE = (
    "Decorative: the alternative text is empty on purpose, so screen readers skip "
    "the picture. Your words are kept, read only, until you choose another purpose."
)
#: Said in a safe-copy review, where a decorative picture's boxes stand empty.
DECORATIVE_COPY_NOTE = (
    "This picture is marked Decorative, so its alternative text is empty and "
    "nothing is embedded in the copy. Your words stay with it; choose another "
    "purpose in the alternative text review to use them."
)
#: How long the purpose must rest before its consequences run. A closed
#: wx.Choice fires on every arrow press, so arrowing from Informative to
#: Functional passes Decorative and Complex on the way (review, 2026-12-09).
PURPOSE_SETTLE_MS = 500


def is_decorative(purpose: object) -> bool:
    return str(purpose or "").strip().casefold() == DECORATIVE.casefold()


def known_purpose(purpose: object) -> str:
    """*purpose* as one of PURPOSES (any case), or Informative for anything else."""
    wanted = str(purpose or "").strip().casefold()
    return next((name for name in PURPOSES if name.casefold() == wanted), "Informative")


@dataclass(frozen=True)
class AltRequest:
    provider: str
    host: str
    model: str
    version: str
    prompt: str
    plan_send: Callable[[bytes], str] | None = dataclass_field(
        default=None, repr=False, compare=False
    )


def alt_prompt(purpose: str, context: str) -> str:
    """The one question for four drafts, steered by why the picture is there.

    A decorative picture is never asked about: ValueError, so no caller can
    send one by mistake.
    """
    if is_decorative(purpose):
        raise ValueError("A decorative picture is never sent; its alternative text is empty.")
    purpose = known_purpose(purpose)
    formats = "\n".join(f"{label}: {instruction}" for label, instruction in LENGTHS.items())
    # The context is a sentence of its own, not a fifth "Label: text" line: laid
    # out like the keys, a model echoed it back as one, and wrote the Long draft
    # as an object when asked for something "structured" (live run, 2026-12-08).
    return with_family_instruction(
        f"Draft four alternatives for {purpose} use. Return only a JSON object with "
        "exactly these four keys and no others; every value is plain text, never an "
        f"object or a list:\n{formats}\n"
        f"{PURPOSES[purpose]}\n"
        f"What the person says about where the picture is used: {context or 'nothing'}. "
        "Do not guess identities, illegible text or quantities."
    )


def incomplete_response(payload: object) -> str | None:
    if not isinstance(payload, dict):
        return "Invalid picture response."
    reasons = [payload.get("stop_reason"), payload.get("status")]
    for field, key in (("choices", "finish_reason"), ("candidates", "finishReason")):
        rows = payload.get(field)
        if isinstance(rows, list) and rows and isinstance(rows[0], dict):
            reasons.append(rows[0].get(key))
    if any(
        str(reason).lower()
        in {"length", "max_tokens", "incomplete", "model_context_window_exceeded"}
        for reason in reasons
    ):
        return "The provider marked its answer incomplete. Reviewed text is retained."
    return None


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate draft field.")
    return fields


def parse_drafts(answer: str) -> dict[str, str]:
    try:
        value = json.loads(
            answer.strip().removeprefix("```json").removesuffix("```").strip(),
            object_pairs_hook=_unique_fields,
        )
        if isinstance(value, dict):
            # A stray extra key is harmless; only the four lengths are read.
            value = {key: value[key] for key in LENGTHS if key in value}
        if (
            not isinstance(value, dict)
            or set(value) != set(LENGTHS)
            or any(not isinstance(value[key], str) or not value[key].strip() for key in LENGTHS)
            or len({value[key].strip() for key in LENGTHS}) == 1
        ):
            raise ValueError
    except ValueError as error:
        raise ValueError("Incomplete picture drafts. Reviewed text is retained.") from error
    from quill.core.ai.description_text import clean_description

    cleaned = {key: clean_description(value[key]) for key in LENGTHS}  # #2276
    if any(not words for words in cleaned.values()):
        raise ValueError("Incomplete picture drafts. Reviewed text is retained.")
    return cleaned


def _request_reviewed_text(pixels: bytes, approval: AltRequest, failure_message: str) -> str:
    """Send the pinned provider one request. Return its complete text response."""
    from quill.core.ai.own_key import OWN_KEY_PROVIDERS
    from quill.core.ai.own_key_providers import needs_key

    if hashlib.sha256(pixels).hexdigest() != approval.version:
        raise ValueError("The reviewed picture changed. Review it again.")
    if approval.plan_send is not None:
        return approval.plan_send(pixels)
    provider = approval.provider
    if provider not in OWN_KEY_PROVIDERS or not needs_key(provider):
        raise ValueError("Choose a billing-enabled picture provider in My own key.")
    error = _validate_endpoint_security(provider, approval.host)
    if error:
        raise ValueError(error)
    key = load_provider_api_key(provider)
    if not key:
        raise ValueError("No billing-enabled key is available. Nothing was sent.")
    body = build_image_description_body(
        provider,
        approval.model,
        approval.prompt,
        base64.b64encode(pixels).decode("ascii"),
        "image/png",
        max_tokens=2000,
    )
    text, failure = _post_chat(
        chat_endpoint(provider, approval.host, approval.model),
        build_chat_headers(provider, approval.host, key),
        json.dumps(body).encode(),
        provider,
        timeout_seconds=90,
        check_payload=incomplete_response,
    )
    if failure or not text:
        raise ValueError(failure_message + _provider_reason(provider, failure, key))
    return text


def _provider_reason(provider: str, failure: object, key: str) -> str:
    """The provider's own reason, as ' Anthropic Claude said: ...', or "".

    The reason is what a person can act on: "Your credit balance is too low",
    "Rate limited", a refused model. Every picture request (Try online OCR,
    Suggest alt text, Ask About This Page, the card check) once said only "did
    not return a complete result", so an account out of credit looked like a
    broken feature (found by the live run, 2026-12-08). The key is scrubbed
    from it whatever the provider echoed.
    """
    from quill.core.ai.own_key import provider_name, scrub

    # _post_chat reports a _FetchError; its message is the sentence to say.
    text = getattr(failure, "message", failure)
    reason = scrub(str(text or "").strip(), key)
    if not reason:
        return ""
    if len(reason) > 300:
        reason = reason[:299].rstrip() + "…"
    return f" {provider_name(provider)} said: {reason}"


def answer_question(pixels: bytes, approval: AltRequest) -> str:
    """One approved picture request answered in plain text, for a typed question."""
    return _request_reviewed_text(
        pixels,
        approval,
        "The provider did not return a complete answer. Nothing was changed.",
    ).strip()


def suggest_drafts(pixels: bytes, approval: AltRequest) -> dict[str, str]:
    return parse_drafts(
        _request_reviewed_text(
            pixels,
            approval,
            "The provider did not return complete drafts. Reviewed text is retained.",
        )
    )


#: Said once when a suggestion lands in the box (one box, 2026-12-09).
SUGGESTION_IN_BOX = (
    "The suggested alternative text is in the box. Read it and change anything that is wrong."
)
#: Said once when the person kept their own words for the length shown.
SUGGESTION_KEPT_YOURS = (
    "Your words are kept. Suggestions went into the lengths that had none; "
    "change Description length to read them."
)
#: Said once when the person kept their own words and every length already had some.
SUGGESTION_ALL_KEPT = "Your words are kept. Every length already had words, so none were changed."
#: The question asked before a suggestion replaces the person's own words.
REPLACE_QUESTION = (
    "Replace the words in the box with the suggestion? Your words for the other "
    "lengths are kept either way."
)


def needs_replace_question(current: str, suggestion: str) -> bool:
    """Whether to ask before *suggestion* takes the box: only over the person's own words."""
    return bool(current.strip()) and current.strip() != suggestion.strip()


def merge_suggestions(
    drafts: dict[str, str], suggestions: dict[str, str], shown: str, *, replace_shown: bool
) -> str:
    """Put *suggestions* into *drafts*, never over a person's words unasked.

    There used to be two boxes, a read-only "AI draft for review" and the
    person's "Reviewed text", and the draft had to be copied from one to the
    other by hand -- and without an AI key the first was always empty (QUILL
    Scan final testing, 2026-12-09). Now there is one box. A suggestion fills
    every length that has no words yet; the length *shown* takes it too when
    *replace_shown* (asked first, when it held words of the person's own).
    Returns the sentence to say once.
    """
    filled = 0
    for length, words in suggestions.items():
        if not drafts.get(length, "").strip():
            drafts[length] = words
            filled += 1
    if replace_shown and shown in suggestions:
        drafts[shown] = suggestions[shown]
    if drafts.get(shown) == suggestions.get(shown):
        return SUGGESTION_IN_BOX
    return SUGGESTION_KEPT_YOURS if filled else SUGGESTION_ALL_KEPT
