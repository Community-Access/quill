"""The Picture Maker, without a window: one implementation for every app (wordpress.md 6.9).

QUILL Studio had this inside its own mixin. It moved here so QUILL, QUILL Lite
(File > WordPress > Media and Files > Picture Maker) and Studio all make a
picture the same way: the same provider choice, the same approval sentence,
the same file names, the same description file beside each picture. The
window is :class:`quill.ui.studio_picture_maker.PictureMakerDialog`, also
shared; each app only says where requests are approved and run.

Nothing here sends anything by itself. :func:`make_picture` is called on a
worker after the person approved :func:`consent_message`, and it saves the
picture on this computer only -- it never uploads and never changes a page.
"""

from __future__ import annotations

import io
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from quill.core.ai.image_generation import (
    DEFAULT_HOSTS,
    DEFAULT_MODELS,
    ImageGenerationError,
    ImageProvider,
    ImageRequest,
    conversation_prompt,
    generate_image,
    image_provider_for,
)

__all__ = [
    "BACKGROUNDS",
    "SCREENSHOT_NOTE",
    "MadePicture",
    "PictureConnection",
    "PictureSuggestion",
    "asks_for_screenshot",
    "background_sentence",
    "consent_message",
    "make_picture",
    "parse_suggestion",
    "picture_connection",
    "save_png",
    "suggestion_prompt",
]

#: Background choices, in the order a person meets them: (key, label).
BACKGROUNDS: tuple[tuple[str, str], ...] = (
    ("normal", "Normal"),
    ("solid", "Solid colour"),
    ("transparent", "Transparent"),
)

SCREENSHOT_NOTE = (
    "A made picture is an illustration, never a screenshot. If a reader needs to see real "
    "controls, a real screenshot is the right thing. Press Make the Picture again to go ahead "
    "anyway."
)

_SCREENSHOT_WORDS = re.compile(
    r"\b(screen ?shots?|screen captures?|dialog(?:ue)? box(?:es)?|dialogs?|toolbars?|"
    r"menu bar|user interface|settings (?:page|screen|window)|app(?:lication)?'?s? "
    r"(?:screen|window|menu))\b",
    re.IGNORECASE,
)

#: How much of the page goes into Suggest from Page Content.
SUGGEST_LIMIT = 12_000


@dataclass(frozen=True)
class PictureConnection:
    """Who makes the picture: the provider, its key, and its default model."""

    provider_label: str
    image_provider: ImageProvider
    api_key: str = field(repr=False)
    #: The assistant settings behind the key, for Studio's vision description.
    settings: Any = None

    @property
    def model(self) -> str:
        return DEFAULT_MODELS[self.image_provider]

    @property
    def host(self) -> str:
        return DEFAULT_HOSTS[self.image_provider].removeprefix("https://")

    @property
    def can_make_transparent(self) -> bool:
        """Whether the default model this connection names can make one.

        OpenAI's gpt-image-1 could; it was retired, and gpt-image-2 after it
        refused ("Transparent background is not supported for this model",
        live run 2026-12-08). Its replacement, gpt-image-2.6-flare, has not
        been tried live, and OpenAI's guide does not say per model whether
        it can, so it is not assumed (2026-12-15). Gemini never could:
        not Imagen (wordpress.md 6.9), and not the Gemini image models that
        replaced it, whose request has no background setting. Until a model
        that can is chosen -- and named in the consent question, which names
        :attr:`model` -- a transparent request asks for a plain background in
        words instead, as it does for Gemini.
        """
        return False


@dataclass(frozen=True)
class MadePicture:
    path: Path
    prompt: str
    description: str = ""


@dataclass(frozen=True)
class PictureSuggestion:
    description: str
    shape: str = "landscape"
    background: str = "normal"
    colour: str = ""
    why: str = ""


#: Said when the AI chosen in Choose Your AI cannot make pictures.
NEEDS_OWN_PICTURE_KEY = (
    "Nothing was sent. The AI you chose can't make pictures. Picture Maker needs your "
    "own OpenAI or Google Gemini key. Set one up under My own key in Choose Your AI "
    "(Ctrl+4), then try again."
)


def picture_connection(
    *, own_key_provider: str = "", follows_choice: bool = False
) -> PictureConnection | str:
    """The provider that will make the picture, or the sentence saying why none can.

    The own key chosen in Choose Your AI, when its company makes pictures and
    its key is saved. An app that has Choose Your AI (*follows_choice*) uses
    nothing else: the older assistant provider is another company the person
    did not choose there (2026-11 audit, gap 9). Without it, that provider.
    """
    from quill.core import assistant_ai

    own = image_provider_for(own_key_provider) if own_key_provider else None
    if own is not None:
        key = _key_for(own_key_provider)
        if key:
            label = "OpenAI" if own == "openai" else "Google Gemini"
            return PictureConnection(label, own, key)
    if follows_choice:
        return NEEDS_OWN_PICTURE_KEY
    settings = assistant_ai.load_assistant_connection_settings()
    provider = str(getattr(settings, "provider", "") or "").strip()
    image_provider = image_provider_for(provider)
    if image_provider is None:
        return (
            f"Your AI provider ({provider or 'none'}) does not make pictures. Choose OpenAI "
            "or Google Gemini in AI, Set Up AI, or use your own OpenAI or Gemini key in "
            "Choose Your AI."
        )
    key = _key_for(provider)
    if not key:
        return f"No key is saved for {provider}. Add one in Choose Your AI, then try again."
    label = "OpenAI" if image_provider == "openai" else "Google Gemini"
    return PictureConnection(label, image_provider, key, settings)


def _key_for(provider: str) -> str:
    from quill.core import assistant_ai

    try:
        return str(assistant_ai.load_provider_api_key(provider) or "")
    except Exception:  # noqa: BLE001 - an unreadable store is "no key"
        return ""


def consent_message(connection: PictureConnection, *, described_by: str = "") -> str:
    """What is said before anything is sent: the provider, model, endpoint and cost."""
    after = (
        f"The picture is then sent to {described_by} to be described for you."
        if described_by
        else "The picture is then sent to your AI vision model to be described for you."
    )
    return (
        f"Send this description to {connection.provider_label} to make a picture?\n"
        f"Model: {connection.model}\nEndpoint: {connection.host}\n\n"
        f"{after}\n"
        "Service charges may apply; QUILL cannot estimate this request's price."
    )


def asks_for_screenshot(words: str) -> bool:
    """Whether the description asks for an application's screen, menu or dialog."""
    return bool(_SCREENSHOT_WORDS.search(words or ""))


def background_sentence(background: str, colour: str = "") -> str:
    if background == "solid":
        return f"Use a plain, solid {colour.strip() or 'white'} background."
    if background == "transparent":
        return "Use a transparent background, with nothing behind the subject."
    return ""


def make_picture(
    connection: PictureConnection,
    turns: Sequence[str],
    size: str,
    folder: Path,
    *,
    background: str = "normal",
    colour: str = "",
    describe: Callable[[Path, str], tuple[str | None, str | None]] | None = None,
    generate: Callable[[ImageRequest], bytes] = generate_image,
    now: Callable[[], datetime] = datetime.now,
) -> MadePicture:
    """Make one picture and save it as PNG in *folder*; on a worker, after approval.

    *describe* (``(path, prompt) -> (text, error)``) is the separate look by a
    vision model; without one the caller describes it afterwards. Either way a
    ``.description.txt`` beside the picture keeps what was asked for.
    """
    from quill.core.demo_recording import unique_path

    prompt = conversation_prompt(turns)
    extra = background_sentence(background, colour)
    if extra:
        prompt = f"{prompt}\n\n{extra}"
    request = ImageRequest(
        connection.image_provider,
        connection.api_key,
        prompt,
        size=size,
        background="transparent"
        if background == "transparent" and connection.can_make_transparent
        else "",
    )
    data = generate(request)
    folder.mkdir(parents=True, exist_ok=True)
    words = re.sub(r"[^\w ]+", "", turns[0])[:40].strip() or "Picture"
    path = unique_path(folder / f"Picture - {words} - {now():%Y-%m-%d %H%M%S}.png")
    save_png(data, path)
    text = ""
    if describe is not None:
        description, error = describe(path, DESCRIBE_MADE_PICTURE)
        text = description or f"The picture was saved, but it could not be described: {error}"
    path.with_suffix(".description.txt").write_text(
        f"Asked for:\n{prompt}\n\nDescription:\n{text}\n", encoding="utf-8"
    )
    return MadePicture(path, prompt, text)


DESCRIBE_MADE_PICTURE = (
    "Describe this picture for a blind person who asked for it, so they can judge whether it "
    "matches what they wanted: subject, layout, colours, any text exactly as written, and "
    "anything odd or missing, such as distorted hands or faces or garbled lettering."
)


def save_png(data: bytes, path: Path) -> None:
    """Save the provider's image as PNG whatever format it arrived in."""
    from PIL import Image

    with Image.open(io.BytesIO(data)) as image:
        image.save(path, format="PNG")


# --------------------------------------------------------------------------- #
# Suggest from Page Content


def suggestion_prompt(page_text: str, *, palette: Sequence[str] = ()) -> str:
    """The instruction for Suggest from Page Content; *page_text* is the page or selection."""
    text = page_text.strip()
    if len(text) > SUGGEST_LIMIT:
        text = text[:SUGGEST_LIMIT] + "\n[The rest of the page was left out.]"
    colours = f" Prefer one of the site's colours: {', '.join(palette)}." if palette else ""
    return (
        "Propose one illustration for this web page. It must be an illustration, never a "
        "fake screenshot of an application. Answer in exactly four lines and nothing else:\n"
        "Description: what to draw: the subject, the style, the colours, the arrangement, and "
        "anything to avoid, in one or two sentences.\n"
        "Shape: landscape, square or portrait.\n"
        f"Background: normal, transparent, or solid followed by a colour name.{colours}\n"
        "Why: one sentence on why this picture suits the page.\n\n"
        f"The page:\n{text}"
    )


def parse_suggestion(answer: str) -> PictureSuggestion | None:
    """The four lines of :func:`suggestion_prompt`'s answer; None when there is no description."""
    fields: dict[str, str] = {}
    for line in (answer or "").splitlines():
        name, sep, value = line.partition(":")
        key = name.strip().strip("*-# ").lower()
        if sep and key in {"description", "shape", "background", "why"} and key not in fields:
            fields[key] = value.strip().strip("*").strip()
    description = fields.get("description", "")
    if not description:
        return None
    shape_word = fields.get("shape", "").lower()
    shape = next((s for s in ("landscape", "square", "portrait") if s in shape_word), "landscape")
    background_words = fields.get("background", "").lower()
    background, colour = "normal", ""
    if "transparent" in background_words:
        background = "transparent"
    elif "solid" in background_words:
        background = "solid"
        colour = background_words.split("solid", 1)[1].strip(" ,.:-") or "white"
    return PictureSuggestion(description, shape, background, colour, fields.get("why", ""))


def check_question(asked: str) -> str:
    """The question Check with AI asks about one version of a picture.

    Describe first, verdict last: asked "did the mustache go?" before looking,
    all three companies' default models found a mustache that was not there
    (live run, 2026-12-08); describing first fixed Gemini's answer.
    """
    asked = " ".join(asked.split())
    if not asked:
        return (
            "What is in this picture? In two or three plain sentences, say what it shows: "
            "the subject, the setting, the colours, and any words in it."
        )
    return (
        f'Someone asked for this picture: "{asked}". Look closely at the picture as it is '
        "now, and do not assume the request was or was not carried out. First, in two or "
        "three plain sentences, describe what the picture shows, including each person's "
        "face and everything the request mentions. Then, on a last line of its own, write "
        "Verdict: Yes, Verdict: Partly or Verdict: No, for whether the picture now does "
        "what was asked."
    )


def check_verdict(answer: str) -> tuple[str, str]:
    """``(verdict, description)`` from a check's answer; verdict is "" when none was given."""
    lines = [line.strip() for line in answer.strip().splitlines()]
    for index in range(len(lines) - 1, -1, -1):
        found = re.match(r"\W*verdict\W*:?\W*(yes|partly|no)\b", lines[index], re.IGNORECASE)
        if found:
            rest = " ".join(" ".join(lines[:index] + lines[index + 1 :]).split())
            return found.group(1).capitalize(), rest
    return "", " ".join(answer.split())


def revise_consent_message(connection: PictureConnection, name: str, change: str) -> str:
    """The approval question before one change to the picture *name* is sent."""
    from quill.core.ai.image_generation import EDIT_ENDPOINT

    return (
        f"Send the picture {name} and this change to {connection.provider_label}?\n"
        f"Model: {connection.model}\nEndpoint: {EDIT_ENDPOINT}\n\nChange: {change}\n\n"
        "A billing-enabled API key is required; charges are separate from a chat "
        "subscription. The new version may change more than you asked, so it is checked "
        "and kept beside the others."
    )


def clean_png(path: Path) -> bytes:
    """The picture at *path* as a plain PNG: turned upright, no hidden details kept."""
    from PIL import Image, ImageOps

    with Image.open(path) as source:
        if source.width * source.height > 40_000_000:
            raise ValueError("Choose a picture of up to 40 million pixels.")
        visible = ImageOps.exif_transpose(source).convert("RGBA")
    flat = Image.new("RGB", visible.size, "white")
    flat.paste(visible, mask=visible.getchannel("A"))
    out = io.BytesIO()
    flat.save(out, "PNG")
    return out.getvalue()


def revise_picture_file(
    connection: PictureConnection,
    path: Path,
    change: str,
    folder: Path,
    *,
    edit: Callable[..., bytes] | None = None,
) -> Path:
    """One change to the picture at *path*, saved beside the others; on a worker.

    Only OpenAI has a picture editor. The original file is never touched; the
    new version is ``<name> - changed.png`` (numbered when that exists).
    """
    from quill.core.ai.image_generation import edit_image
    from quill.core.demo_recording import unique_path

    if connection.image_provider != "openai":
        raise ImageGenerationError(
            "Changing a picture needs your own OpenAI key: OpenAI is the one company with "
            "a picture editor. Nothing was sent."
        )
    send = edit or edit_image
    data = send("openai", connection.api_key, clean_png(path), change, model=connection.model)
    folder.mkdir(parents=True, exist_ok=True)
    target = unique_path(folder / f"{path.stem} - changed.png")
    save_png(data, target)
    return target


#: Words that end in a full stop without ending the sentence.
_ABBREVIATIONS = frozenset("mr mrs ms dr st jr sr prof mt no vs etc e.g i.e approx fig".split())


def first_sentence(text: str) -> str:
    """The first sentence of *text*, not cut short by "Mrs." or "Dr."."""
    words = " ".join(text.split())
    for found in re.finditer(r"[.!?](?=\s+[A-Z0-9\"'(])", words):
        before = words[: found.start()].rsplit(" ", 1)[-1].lower().strip("\"'(")
        if found.group() == "." and before in _ABBREVIATIONS:
            continue
        return words[: found.end()]
    return words
