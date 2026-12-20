"""Where a GitHub download may send the account, and how big it may be (#4695 C202-C214).

:meth:`~quill.core.github.items_provider.GitHubItemsProvider.download_artifact_to_file`
streams artifacts, run logs and source archives with the signed-in token. The
token goes only to the REST root of the server it belongs to
(:func:`quill.core.github.hosts.host_for_token`): never a GitHub.com token to an
Enterprise host, never an Enterprise token to GitHub.com, never anywhere else.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from quill.core.github.hosts import host_for_token, rest_root
from quill.core.github.items_errors import GitHubItemsError

__all__ = [
    "MAX_ARTIFACT_BYTES",
    "content_length",
    "on_tokens_host",
    "open_redirect_target",
    "save_response",
    "too_big",
]

#: The most one download may write: GitHub's own ceiling for an artifact is
#: far below this, so only a broken or hostile server reaches it.
MAX_ARTIFACT_BYTES = 10 * 1024 * 1024 * 1024


def on_tokens_host(url: str, token: str | None) -> bool:
    """True when *url* is under the REST root of *token*'s own server."""
    root = urlsplit(rest_root(host_for_token(token)))
    try:
        target = urlsplit(url)
        port = target.port
    except ValueError:
        return False
    if (
        target.scheme.lower() != "https"
        or (target.hostname or "") != root.hostname
        or port not in (None, 443)
        or target.username is not None
        or target.password is not None
    ):
        return False
    prefix = root.path  # "" on GitHub.com, "/api/v3" on an Enterprise Server
    return not prefix or target.path.startswith(prefix + "/")


def content_length(value: object) -> int | None:
    """The declared size, or None when the server gave none (or nonsense)."""
    try:
        size = int(str(value)) if value not in (None, "") else None
    except ValueError:
        return None
    return size if size is not None and size >= 0 else None


def too_big(name: str) -> str:
    gib = MAX_ARTIFACT_BYTES // (1024 * 1024 * 1024)
    return f"{name!r} is larger than {gib} GB, so QUILL did not save it."


def save_response(
    response: Any,
    dest_path: Path,
    *,
    name: str,
    size_hint: int = 0,
    progress: Callable[[int, int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> None:
    """Stream *response* to *dest_path*, bounded, and publish it only when complete.

    The body is written beside the destination as ``<name>.part`` and moved
    into place with :func:`os.replace` only when every declared byte arrived,
    so a cancelled, failed, short or oversized download never leaves a
    truncated file under the chosen name, and an earlier file there survives.
    Raises :class:`GitHubItemsError`.
    """
    declared = content_length(response.headers.get("Content-Length"))
    if declared is not None and declared > MAX_ARTIFACT_BYTES:
        raise GitHubItemsError(too_big(name))
    limit = MAX_ARTIFACT_BYTES if declared is None else declared
    total = declared if declared is not None else size_hint
    downloaded = 0
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    partial = dest_path.with_name(dest_path.name + ".part")
    try:
        with partial.open("wb") as out:
            while True:
                if should_cancel is not None and should_cancel():
                    raise GitHubItemsError("Download cancelled.")
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                downloaded += len(chunk)
                if downloaded > limit:
                    raise GitHubItemsError(too_big(name))
                out.write(chunk)
                if progress is not None:
                    progress(downloaded, total)
        if declared is not None and downloaded != declared:
            raise GitHubItemsError(f"The download of {name!r} ended early, so nothing was saved.")
        os.replace(partial, dest_path)
    finally:
        partial.unlink(missing_ok=True)


def open_redirect_target(opener: Any, location: str, refusal: Callable[[Exception], str]) -> Any:
    """Open the one redirect GitHub's download sends, with no account and no further hop.

    *location* is already known to be HTTPS. A second redirect is refused
    rather than followed, so a download never wanders further than GitHub's
    own signed storage address.
    """
    try:
        return opener.open(urllib.request.Request(location), timeout=60)  # noqa: S310 - HTTPS
    except urllib.error.HTTPError as again:
        if again.code in (301, 302, 303, 307, 308):
            raise GitHubItemsError(
                "The download was redirected more than once, so QUILL stopped."
            ) from again
        raise GitHubItemsError(refusal(again)) from again
