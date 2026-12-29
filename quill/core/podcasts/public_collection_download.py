"""Bounded, explicitly requested MP3 downloads from public collection podcasts.

The ordinary queue still owns its item lifecycle. This restricted transfer is
not a general streaming engine; pauses restart, and a partial file never
becomes a playable local recording unless the MPEG audio checks succeeded.
"""

from __future__ import annotations

import tempfile
import threading
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

from quill.core import http_client, net_public
from quill.core.podcasts import public_collection_feed as public
from quill.core.podcasts.download_support import DownloadItem, DownloadStatus


def fetch_for_item(
    item: DownloadItem, ordinary: Callable[..., DownloadStatus]
) -> Callable[..., DownloadStatus]:
    if getattr(item, "public_collection_only", False):
        return download_public_mp3
    return ordinary


def download_public_mp3(
    url: str,
    destination: Path,
    *,
    auth_header: str = "",
    pause_event: threading.Event,
    cancel_event: threading.Event,
    on_progress: Callable[[int, int], None],
) -> DownloadStatus:
    from quill.core.podcasts.download_queue import (
        DownloadDiskError,
        DownloadError,
        DownloadRefusedError,
    )

    # Never forward auth even if an old caller mistakenly passed it.
    if cancel_event.is_set():
        return "cancelled"
    if pause_event.is_set():
        return "paused"
    part: Path | None = None
    total = written = 0
    deadline = time.monotonic() + 1800
    try:
        public.require_public_url(url)
        if (
            destination.suffix.lower() != ".mp3"
            or not destination.is_absolute()
            or str(destination).startswith(("//", "\\\\"))
        ):
            raise DownloadRefusedError("The public collection download needs a local MP3 path.")
        request = urllib.request.Request(
            url, headers={"User-Agent": http_client.podcast_user_agent()}
        )
        with public.open_public_audio(request, timeout=15) as response:
            if int(getattr(response, "status", 0)) != 200:
                raise DownloadRefusedError("The publisher did not return a complete audio file.")
            if (
                response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                != "audio/mpeg"
            ):
                raise DownloadRefusedError(
                    "Only public MP3 downloads are supported for this collection."
                )
            total = int(response.headers.get("Content-Length") or 0)
            if not 0 <= total <= public.MAX_PUBLIC_AUDIO:
                raise DownloadRefusedError("The public MP3 exceeds the download limit.")
            try:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(
                    mode="wb",
                    prefix=".public-audio-",
                    suffix=".part",
                    dir=destination.parent,
                    delete=False,
                ) as handle:
                    part = Path(handle.name)
                    while True:
                        if cancel_event.is_set():
                            return "cancelled"
                        if pause_event.is_set():
                            return "paused"
                        if time.monotonic() > deadline:
                            raise DownloadError("The public MP3 took too long to arrive.")
                        chunk = response.read(65536)
                        if not chunk:
                            break
                        written += len(chunk)
                        if written > public.MAX_PUBLIC_AUDIO:
                            raise DownloadRefusedError("The public MP3 exceeds the download limit.")
                        handle.write(chunk)
                        on_progress(written, total)
            except OSError as error:
                raise DownloadDiskError("Could not write the public MP3 download.") from error
        if total and written != total:
            raise DownloadError("The public MP3 ended before its declared length.")
        if part is None or not public.verified_audio(part, partial=True):
            raise DownloadRefusedError("The public download is not a recognizable MP3.")
        if cancel_event.is_set():
            return "cancelled"
        try:
            part.replace(destination)
        except OSError as error:
            raise DownloadDiskError("Could not finish the public MP3 download.") from error
        return "completed"
    except net_public.RefusedAddress as error:
        raise DownloadRefusedError(
            "The public episode address could not be fetched safely."
        ) from error
    except (OSError, ValueError) as error:
        raise DownloadError("Could not download the public MP3 episode.") from error
    finally:
        try:
            if part is not None:
                part.unlink(missing_ok=True)
        except OSError:
            pass
