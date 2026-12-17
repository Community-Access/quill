"""Make a picture from a description, with the user's own AI provider (roadmap V1).

Two providers make pictures today and both are already QUILL providers, so the
key is the one the person stored in Set Up AI and nothing new is configured:

- **OpenAI** image models (``gpt-image-2.6-flare`` by default; OpenAI shuts
  ``gpt-image-2`` down on 2027-02-10 and retired ``gpt-image-1`` before it),
  ``POST /v1/images/generations``.
- **Google Gemini** image models (``gemini-3.1-flash-lite-image`` by default),
  ``POST /v1beta/models/<model>:generateContent`` asking for an IMAGE reply.
  Google retired the Imagen model QUILL used (``imagen-4.0-generate-001`` and
  its ``:predict`` endpoint answered 404, found 2026-12-08), and shuts down
  ``gemini-2.5-flash-image``, the default after it, on 2027-03-15
  (:data:`RETIRED`).

One request makes one picture; it is never sent without the caller's explicit
approval (the Studio window asks every time, naming the provider, model and
endpoint), never in Safe Mode, and never on a schedule. The description of the
result comes from a *separate* look by the vision model, so a blind user is not
relying on the generator's own claims about what it drew.

Revisions ("make the background darker") are new pictures from the whole
conversation so far: the generation endpoints that accept an image to edit
differ by provider and plan, and a full description is the one thing every
provider takes.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal
from urllib.error import HTTPError, URLError

from quill.core.error_codes import CodedError
from quill.core.safe_redirect import Request, urlopen

ImageProvider = Literal["openai", "gemini"]

#: Plain-word sizes -> (OpenAI size, Gemini aspect ratio).
IMAGE_SIZES: dict[str, tuple[str, str, str]] = {
    "landscape": ("Wide, for a YouTube video (16 by 9)", "1536x1024", "16:9"),
    "square": ("Square, for a cover or social post", "1024x1024", "1:1"),
    "portrait": ("Tall, for Shorts or a phone (9 by 16)", "1024x1536", "9:16"),
}
DEFAULT_MODELS: dict[str, str] = {
    # OpenAI's named replacement for gpt-image-2 is "gpt-image-2.6-sunburst or
    # gpt-image-2.6-flare" (developers.openai.com/api/docs/deprecations, read
    # 2026-12-15). Both are "Latest" on their model pages, on images/generations
    # and images/edits, at the same token prices; Flare is the one for "Fast
    # image generation", Sunburst for "Detailed image editing". All three
    # IMAGE_SIZES are its recommended sizes (the image generation guide).
    "openai": "gpt-image-2.6-flare",
    # Google's named replacement for gemini-2.5-flash-image, "Stable" on its
    # model page (aistudio.google.com/docs/models/gemini-3.1-flash-lite-image,
    # read 2026-12-15; no shutdown date), and it makes all three IMAGE_SIZES.
    "gemini": "gemini-3.1-flash-lite-image",
}
#: Image models a provider has shut down or announced a date for, and what is
#: asked for instead. Google's deprecations page
#: (aistudio.google.com/docs/deprecations, read 2026-12-15) shuts
#: gemini-2.5-flash-image down on 2027-03-15 and names gemini-3.1-flash-lite-image.
#: OpenAI's (developers.openai.com/api/docs/deprecations, the same day) shuts
#: gpt-image-2 down on 2027-02-10; the rest of its image models are already gone.
RETIRED: dict[str, str] = {
    "gemini-2.5-flash-image": "gemini-3.1-flash-lite-image",
    **dict.fromkeys(
        (
            "gpt-image-2",
            "gpt-image-2-2026-04-21",
            "gpt-image-1.5",
            "gpt-image-1.5-2025-12-16",
            "gpt-image-1-mini",
            "gpt-image-1",
            "chatgpt-image-latest",
            "dall-e-3",
            "dall-e-2",
        ),
        "gpt-image-2.6-flare",
    ),
}


def current_model(provider: ImageProvider, model: str) -> str:
    """*model*, or its successor when retired, or the provider's default when blank."""
    name = model.strip()
    return RETIRED.get(name, name) or DEFAULT_MODELS[provider]


DEFAULT_HOSTS: dict[str, str] = {
    "openai": "https://api.openai.com",
    "gemini": "https://generativelanguage.googleapis.com",
}
_TIMEOUT_S = 180.0


class ImageGenerationError(CodedError):
    """A picture could not be made by the AI provider."""

    code = "QUILL-AI-IMAGE-FAILED"


@dataclass(frozen=True)
class ImageRequest:
    provider: ImageProvider
    api_key: str
    prompt: str
    size: str = "landscape"
    model: str = ""
    host: str = ""
    #: "" (the provider decides) or "transparent", which only OpenAI can make;
    #: a solid colour is asked for in the words (:mod:`quill.core.ai.picture_maker`).
    background: str = ""

    @property
    def effective_model(self) -> str:
        return current_model(self.provider, self.model)

    @property
    def effective_host(self) -> str:
        return (self.host.strip() or DEFAULT_HOSTS[self.provider]).rstrip("/")


def image_provider_for(provider: str) -> ImageProvider | None:
    """The image provider behind a QUILL AI provider name, or None if it has none."""
    name = provider.strip().lower()
    if name == "openai":
        return "openai"
    if name in ("gemini", "google", "google gemini"):
        return "gemini"
    return None


def conversation_prompt(turns: Sequence[str]) -> str:
    """The first description and every change asked for since, as one request."""
    cleaned = [turn.strip() for turn in turns if turn.strip()]
    if not cleaned:
        raise ImageGenerationError("Describe the picture you want first.")
    if len(cleaned) == 1:
        return cleaned[0]
    changes = "\n".join(f"- {turn}" for turn in cleaned[1:])
    return f"{cleaned[0]}\n\nWith these changes, all of them applied:\n{changes}"


def build_request(request: ImageRequest) -> tuple[str, dict[str, str], bytes]:
    """``(endpoint, headers, body)`` for one picture."""
    if not request.api_key:
        raise ImageGenerationError(
            "No key is stored for this provider. Use AI, Set Up AI to add one."
        )
    if not request.effective_host.startswith("https://"):
        raise ImageGenerationError("Pictures are only requested over a secure (https) connection.")
    _label, openai_size, aspect = IMAGE_SIZES.get(request.size, IMAGE_SIZES["landscape"])
    if request.provider == "openai":
        endpoint = f"{request.effective_host}/v1/images/generations"
        headers = {
            "Authorization": f"Bearer {request.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": request.effective_model,
            "prompt": request.prompt,
            "size": openai_size,
            "n": 1,
        }
        if request.background == "transparent":
            body["background"] = "transparent"
            body["output_format"] = "png"
    else:
        endpoint = (
            f"{request.effective_host}/v1beta/models/{request.effective_model}:generateContent"
        )
        headers = {"x-goog-api-key": request.api_key, "Content-Type": "application/json"}
        body = {
            "contents": [{"parts": [{"text": request.prompt}]}],
            "generationConfig": {
                "responseModalities": ["IMAGE"],
                "imageConfig": {"aspectRatio": aspect},
            },
        }
    return endpoint, headers, json.dumps(body).encode("utf-8")


def parse_image(provider: ImageProvider, payload: Any) -> bytes:
    """The picture's bytes from a provider's JSON answer."""
    if provider == "gemini":
        return _parse_gemini_image(payload)
    try:
        encoded = payload["data"][0]["b64_json"]
        return base64.b64decode(encoded)
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise ImageGenerationError(
            "The provider answered, but without a picture. It may have refused the description."
        ) from error


def _parse_gemini_image(payload: Any) -> bytes:
    """The first inline image part of a ``generateContent`` answer.

    The REST reply spells it ``inlineData``; some proxies and SDK dumps use
    ``inline_data``, so both are read. With no picture, the model's own words
    (or why it stopped, or why the prompt was blocked) become the reason."""
    reasons: list[str] = []
    candidates = payload.get("candidates") if isinstance(payload, dict) else None
    for candidate in candidates if isinstance(candidates, list) else []:
        if not isinstance(candidate, dict):
            continue
        content = candidate.get("content")
        parts = content.get("parts") if isinstance(content, dict) else None
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            blob = part.get("inlineData") or part.get("inline_data")
            if isinstance(blob, dict) and blob.get("data"):
                try:
                    return base64.b64decode(blob["data"])
                except (TypeError, ValueError) as error:
                    raise ImageGenerationError(
                        "The provider answered with a picture that could not be read."
                    ) from error
            text = part.get("text")
            if isinstance(text, str) and text.strip():
                reasons.append(text.strip())
        finish = candidate.get("finishReason") or candidate.get("finish_reason")
        if isinstance(finish, str) and finish and finish != "STOP":
            reasons.append(f"it stopped with {finish}")
    feedback = payload.get("promptFeedback") if isinstance(payload, dict) else None
    if isinstance(feedback, dict) and feedback.get("blockReason"):
        reasons.append(f"the description was blocked ({feedback['blockReason']})")
    message = "The provider answered, but without a picture."
    if reasons:
        raise ImageGenerationError(f"{message} It said: {'; '.join(reasons)}")
    raise ImageGenerationError(f"{message} It may have refused the description.")


def generate_image(request: ImageRequest, *, opener: Callable[..., Any] | None = None) -> bytes:
    """Ask the provider for one picture; its PNG (or JPEG) bytes."""
    return _send_image(request.provider, build_request(request), opener)


EDIT_ENDPOINT = DEFAULT_HOSTS["openai"] + "/v1/images/edits"


def edit_image(
    provider: ImageProvider,
    key: str,
    pixels: bytes,
    prompt: str,
    *,
    model: str = "",
    opener: Callable[..., Any] | None = None,
) -> bytes:
    """One source-guided edit of the approved, metadata-free still.

    *model* is the connection's image model; blank means the provider's
    default (:data:`DEFAULT_MODELS`), the same one picture generation uses, so
    no edit-only model name is written into the code."""
    from quill.core.windows_dictation.cloud.wire import multipart

    if provider != "openai" or not key:
        raise ImageGenerationError("Source revision needs a supported image-edit API key.")
    if not pixels or not prompt.strip():
        raise ImageGenerationError("Select a picture and enter the edit instructions first.")
    body, mime = multipart(
        [("model", current_model(provider, model)), ("prompt", prompt)],
        [("image", "selected.png", "image/png", pixels)],
    )
    headers = {"Authorization": f"Bearer {key}", "Content-Type": mime}
    return _send_image(provider, (EDIT_ENDPOINT, headers, body), opener)


def _send_image(
    provider: ImageProvider,
    wire: tuple[str, dict[str, str], bytes],
    opener: Callable[..., Any] | None,
) -> bytes:
    from quill.core.net import context_for

    endpoint, headers, body = wire
    outgoing = Request(endpoint, data=body, headers=headers, method="POST")
    context = context_for(endpoint)
    try:
        if opener is None:
            reply = urlopen(outgoing, timeout=_TIMEOUT_S, context=context)
        else:  # tests pass a stand-in; nothing leaves the machine
            reply = opener(outgoing, timeout=_TIMEOUT_S, context=context)
        with reply as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
    except HTTPError as error:
        detail = ""
        try:
            detail = json.loads(error.read().decode("utf-8", errors="replace"))["error"]["message"]
        except Exception:  # noqa: BLE001 - the status alone is still an answer
            pass
        raise ImageGenerationError(
            f"The provider refused the request ({error.code})" + (f": {detail}" if detail else ".")
        ) from error
    except (URLError, TimeoutError, OSError) as error:
        raise ImageGenerationError(f"The provider could not be reached: {error}") from error
    except json.JSONDecodeError as error:
        raise ImageGenerationError("The provider's answer could not be read.") from error
    return parse_image(provider, payload)
