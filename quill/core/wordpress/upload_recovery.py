"""Check a pending picture after an interrupted upload without guessing its identity."""

from __future__ import annotations

from typing import Any

from quill.core.wordpress import offline, site_media
from quill.core.wordpress.api import WordPressApi, WordPressApiError


class CheckUpload(WordPressApiError):
    def __init__(self, path: str, candidate: site_media.MediaItem | None) -> None:
        super().__init__(
            "This upload is unconfirmed, so check the Media Library before sending again."
        )
        self.path = path
        self.candidate = candidate


def upload_picture(
    api: WordPressApi, pending: dict[str, Any], filename: str, content: bytes, content_type: str
) -> site_media.MediaItem:
    if not pending.get("check_upload"):
        try:
            return site_media.upload_media(
                api,
                filename,
                content,
                content_type,
                alt_text=str(pending.get("alt", "")),
                caption=str(pending.get("caption", "")),
            )
        except WordPressApiError as exc:
            if not offline.is_unreachable(exc):
                raise
            pending["check_upload"] = True
    candidate = site_media.find_duplicate_media(api, filename, len(content))
    raise CheckUpload(str(pending["path"]), candidate)
