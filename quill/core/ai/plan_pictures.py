"""Consent-bound, single-image requests on a signed-in ChatGPT plan, for the family.

First written for QUILL Scan 1.2; moved here so every app whose reviewed-picture
approval (``quill.ui.reviewed_picture_alt.approve_picture_request``) can send a
picture -- Scan, QUILL Capture's Ask About a Moment, Quill Converter's safe-copy
alternative text -- uses one implementation (family rule: a shared capability
lives in the shared package). The exact reviewed PNG bytes go as one
``input_image`` with no tools; no API key is used.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from quill.core.ai.chatgpt_ai_help import IMAGE_INSTRUCTIONS, respond_on_plan
from quill.core.ai.chatgpt_client import RESPONSES_URL
from quill.core.ai.connection_caps import AUTO, CHATGPT, ConnectionRecord, require

if TYPE_CHECKING:
    from collections.abc import Callable

_MAX_BYTES = 12 * 1024 * 1024
_PNG = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True, slots=True)
class PlanPictureRoute:
    model: str
    account_label: str
    identity: tuple[str, str, str] = field(repr=False)
    account: Any = field(repr=False, compare=False)
    capability: ConnectionRecord = field(repr=False)
    endpoint: str = RESPONSES_URL

    def send(
        self, pixels: bytes, prompt: str, current: Callable[[], PlanPictureRoute | None]
    ) -> str:
        if current() != self:
            raise ValueError("The ChatGPT account or model changed. Review the image again.")
        if not pixels.startswith(_PNG) or len(pixels) > _MAX_BYTES:
            raise ValueError("This reviewed image is not a supported PNG. Nothing was sent.")
        require(self.capability, "pictures")
        image = "data:image/png;base64," + base64.b64encode(pixels).decode("ascii")
        answer = respond_on_plan(
            self.account,
            model=self.model,
            instructions=IMAGE_INSTRUCTIONS,
            items=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {"type": "input_image", "image_url": image, "detail": "auto"},
                    ],
                }
            ],
        )
        if not answer.text.strip():
            raise ValueError("ChatGPT did not return a complete answer.")
        return answer.text


def plan_picture_route(service: Any) -> PlanPictureRoute | None:
    """The signed-in ChatGPT plan route for one picture, or None.

    None unless the app's chosen connection (or Auto's pick for pictures) is the
    ChatGPT plan, the plan can see pictures, and the account is signed in with a
    model chosen. A service without the plan (an older host, a test double) has
    no route rather than an error.
    """
    if service is None or not hasattr(service, "connection_in_use"):
        return None
    connection = service.connection_in_use
    if connection == AUTO:
        connection = service.auto_connection(("pictures",))
    if connection != CHATGPT or not service.can_do("pictures", CHATGPT):
        return None
    account = service.chatgpt
    state = account.state
    model = service.connection_model(CHATGPT)
    if not account.signed_in or not model or not state.subject:
        return None
    return PlanPictureRoute(
        model,
        state.account_label,
        (state.client_id, state.subject, state.connected_at),
        account,
        service.capability_record(CHATGPT),
    )
