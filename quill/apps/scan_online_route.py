"""The shared reviewed-picture route behind Scan's Try online OCR (#4057).

Scan owns no transport and no key. This adapter answers the two questions the
command asks, both through :mod:`quill.core.ai.reviewed_page_inspection`: which
own-key picture connection is in use right now, and, after the reader approved
exact pixels for that connection, what the provider transcribed. The approval
is bound to the reviewed bytes; anything else fails closed before a request.
"""

import hashlib
import os
import sys
from io import BytesIO

from PIL import Image

from quill.core.ai.model_manager import load_ai_enabled
from quill.core.ai.own_key import provider_name
from quill.core.ai.reviewed_page_inspection import (
    InspectionApproval,
    check_redacted_side,
    eligible_picture_route,
    prepare_ocr_page,
    transcribe_page,
)
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui.hosted_ai_service_access import HostedAiServiceMixin

UNRECOGNIZED = "Online OCR could not recognize text on this page. Nothing was changed."
CHANGED = "Page or provider changed. Review again."


class SharedOcrRoute(HostedAiServiceMixin):
    """Scan's handler for the shared route: what is eligible, and one approved request."""

    def __init__(self, frame):
        self.frame = frame

    def _ai_host(self):
        from quill.ui.hosted_ai_app_adapter import AppAiHost

        host = getattr(self.frame, "_scan_ai_host", None)
        if host is None:
            host = AppAiHost(self.frame, app="scan", agent_name="QUILL Scan")
            self.frame._scan_ai_host = host
        return host

    def _announce(self, message):
        self.frame.say(message)

    def picture_route(self):
        """The own-key picture connection in use now, or None. Nothing is sent."""
        return eligible_picture_route(
            self._ai_service(),
            safe_mode=should_enable_safe_mode(sys.argv[1:], os.environ),
            ai_enabled=load_ai_enabled(),
        )

    @staticmethod
    def described(route):
        return (provider_name(route.provider), route.host, route.model)

    def eligible_route(self):
        """(service name, endpoint host, model) for the confirmation, or None."""
        route = self.picture_route()
        return None if route is None else self.described(route)

    def transcribe(self, pixels, described):
        """Send the reviewed PNG once to the approved connection and return its text."""
        route = self.picture_route()
        if route is None or self.described(route) != tuple(described):
            raise ValueError(CHANGED)
        with Image.open(BytesIO(pixels)) as visible:
            visible.load()
            # The request carries what the shared route encodes; it must be the
            # exact bytes the reader reviewed, or nothing is sent.
            if prepare_ocr_page(visible, non_sensitive=True).encoded != pixels:
                raise ValueError("The reviewed picture changed. Review it again.")
            approval = InspectionApproval(route, hashlib.sha256(pixels).hexdigest(), "page OCR")
            text = transcribe_page(lambda: (visible, True), approval, self.picture_route)
        if text.strip() == "[unrecognized]":
            raise ValueError(UNRECOGNIZED)
        return text

    def check_card(self, pixels, described):
        """Send one reviewed, redacted card side once; return a quality-only answer (#4044)."""
        route = self.picture_route()
        if route is None or self.described(route) != tuple(described):
            raise ValueError(CHANGED)
        approval = InspectionApproval(
            route, hashlib.sha256(pixels).hexdigest(), "redacted card quality"
        )
        return check_redacted_side(pixels, approval, self.picture_route)
