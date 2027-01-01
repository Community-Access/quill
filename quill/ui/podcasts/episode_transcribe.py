"""One Cast episode transcription action, bound to a specific episode."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.storage import StoreUnreadableError

LABEL = "Transcribe Episode..."
KEY = "Alt+Shift+T"


def owner(host: Any) -> Any:
    if callable(getattr(host, "cmd_transcribe_audio_file", None)):
        return host
    candidate = getattr(host, "_transport_host", None)
    return candidate if callable(getattr(candidate, "cmd_transcribe_audio_file", None)) else None


def _active(host: Any, show_id: str, guid: str) -> Any:
    from quill.core.windows_dictation.file_queue import ACTIVE
    from quill.ui.transcription_queue_repository import repository_for

    return next(
        (
            job
            for job in repository_for(host).jobs()
            if job.state in ACTIVE
            and job.destination == "episode"
            and (job.output.get("episode") or {}).get("show_id") == show_id
            and (job.output.get("episode") or {}).get("guid") == guid
        ),
        None,
    )


def run(host: Any, show: Any, episode: Any, *, source: Path | None = None) -> None:
    host = owner(host)
    if host is None or getattr(host, "_cast_closing", False):
        return
    try:
        active = _active(host, str(show.id), str(episode.guid))
    except (OSError, ValueError, StoreUnreadableError):
        host._announce("Could not check transcription jobs safely. Try again later.")
        return
    if active is not None:
        from quill.ui.work_progress_commands import open_progress_window

        host._announce(f"{episode.title}: {active.state_words}. Opening Progress.")
        open_progress_window(host, select=active.id)
        return
    if source is None:
        # Re-resolve the selected identity, never the current player's selection.
        library = host._podcast_library
        current = library.find_show(show.id)
        live = current.find_episode(episode.guid) if current is not None else None
        if live is None or live.audio_url != episode.audio_url:
            host._announce("This episode changed or was removed. Reopen its menu.")
            return
        show, episode = current, live
        path = getattr(episode, "downloaded_path", "")
        if not path or not Path(path).is_file():
            _download(host, show, episode)
            return
    elif not _guarded_audio_current(host, show, episode, source):
        host._announce("This verified local collection episode is no longer available.")
        return
    from quill.ui.podcasts.recording import make_transcript

    make_transcript(host, show, episode, source=source)


def _download(host: Any, show: Any, episode: Any) -> None:
    from quill.core import net_public
    from quill.core.public_collection import portable_address
    from quill.ui.podcasts.manager_lookups import download_id
    from quill.ui.podcasts.show_actions import enqueue_episode_download

    if getattr(host, "_safe_mode", False) or getattr(show, "is_local", False):
        host._announce("Download this episode before transcribing. No available local file.")
        return
    try:
        url = net_public.check_url(episode.audio_url)
        valid = (
            bool(portable_address(episode.audio_url))
            and url.scheme == "https"
            and url.port in (None, 443)
        )
    except (OSError, ValueError):
        valid = False
    if (
        not valid
        or getattr(show, "public_collection_only", False)
        or getattr(show, "feed_username", "")
    ):
        host._announce("This episode needs a verified local download before transcription.")
        return
    queue = host._podcast_download_queue
    item_id = download_id(show, episode)
    pending = getattr(host, "_episode_transcribe_pending", None)
    if pending is None:
        pending = host._episode_transcribe_pending = {}
    if item_id in pending:
        host._announce("Download for transcription is already waiting.")
        return
    existing = queue.get(item_id)
    if existing is not None and existing.status in ("queued", "downloading", "paused"):
        host._announce("This episode is already downloading. Transcribe it when it finishes.")
        return
    expected_address = episode.audio_url
    import wx

    dialog = wx.MessageDialog(
        host.frame,
        f"Download {episode.title} from its publisher, then open transcription options? "
        "No transcription begins until you review the options.",
        "Download and Transcribe",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
    )
    try:
        answer = host._show_modal_dialog(dialog, "Download and Transcribe")
    finally:
        dialog.Destroy()
    if answer != wx.ID_YES:
        return
    current = host._podcast_library.find_show(show.id)
    live = current.find_episode(episode.guid) if current is not None else None
    if (
        live is None
        or live.audio_url != expected_address
        or getattr(host, "_safe_mode", False)
        or getattr(host, "_cast_closing", False)
        or item_id in pending
    ):
        host._announce("The episode or download state changed. Nothing started.")
        return
    if (
        current is None
        or getattr(current, "feed_username", "")
        or getattr(current, "public_collection_only", False)
    ):
        host._announce("The feed is no longer eligible for public download.")
        return
    from quill.core.podcasts.feed_auth import auth_header_for_url

    if auth_header_for_url(current, expected_address):
        host._announce("This authenticated episode needs a manual download first.")
        return
    existing = queue.get(item_id)
    if existing is not None and existing.status in ("queued", "downloading", "paused"):
        host._announce("The episode is already downloading. Nothing else started.")
        return
    try:
        enqueue_episode_download(queue, host._podcast_download_root(), current, live)
    except (OSError, ValueError, RuntimeError):
        pending.pop(item_id, None)
        host._announce("Download could not start. No transcription started.")
        return
    transfer = queue.get(item_id)
    if transfer is None or transfer.status in ("failed", "cancelled"):
        host._announce("Download is unavailable. No transcription started.")
        return
    pending[item_id] = (show.id, episode.guid, expected_address, transfer)
    host._announce(f"Downloading {episode.title} for transcription.")


def download_status(host: Any, item: Any) -> None:
    if item.status in ("failed", "cancelled"):
        pending = getattr(host, "_episode_transcribe_pending", None)
        item_id = getattr(item, "item_id", None)
        if not isinstance(pending, dict) or not isinstance(item_id, str):
            return
        expected = pending.get(item_id)
        if expected is not None and expected[3] is item:
            pending.pop(item_id, None)
            host._announce(
                "Transcription not started because its download failed or was cancelled."
            )


def download_complete(host: Any, item: Any) -> None:
    # Ordinary transfers need no transcription continuation. A transfer that
    # cannot supply a valid identity must not consume any pending request.
    pending = getattr(host, "_episode_transcribe_pending", None)
    item_id = getattr(item, "item_id", None)
    if not isinstance(pending, dict) or not isinstance(item_id, str):
        return
    expected = pending.get(item_id)
    if expected is None or expected[3] is not item:
        return
    pending.pop(item_id, None)
    if expected[:3] != (item.show_id, item.episode_guid, item.url) or item.status != "completed":
        return
    if getattr(host, "_cast_closing", False) or getattr(host, "_safe_mode", False):
        return
    show = host._podcast_library.find_show(item.show_id)
    episode = show.find_episode(item.episode_guid) if show is not None else None
    if (
        episode is None
        or episode.audio_url != item.url
        or str(item.destination) != episode.downloaded_path
        or not Path(item.destination).is_file()
    ):
        host._announce(
            "The episode changed or its download is unavailable. No transcription started."
        )
        return
    run(host, show, episode)


def rows(host: Any, show: Any, episode: Any, *, include_read: bool = True) -> list[tuple[str, Any]]:
    from quill.ui.podcasts.context_rows import Row
    from quill.ui.podcasts.feature_rows import area_on

    if owner(host) is None or not area_on(host, "transcripts"):
        return []
    show_id, guid, address = show.id, episode.guid, getattr(episode, "audio_url", "")

    def exact(*, read: bool = False) -> None:
        chosen = owner(host)
        if chosen is None:
            return
        current = chosen._podcast_library.find_show(show_id)
        live = current.find_episode(guid) if current is not None else None
        if live is None or getattr(live, "audio_url", "") != address:
            chosen._announce("The episode changed. Reopen its menu.")
            return
        if read:
            from quill.ui.podcasts.transcript_actions import read_transcript

            read_transcript(chosen, current, live)
        else:
            run(chosen, current, live)

    result = [(f"{LABEL}\t{KEY}", Row(exact))]
    from quill.core.podcasts import transcripts
    from quill.core.transcription.recording_result import cast_recording

    vtt = transcripts.load_cached_transcript_vtt(show_id, guid)
    if vtt:
        try:
            document, _cues, _store = cast_recording(show_id, guid, vtt)
        except (OSError, ValueError):
            document = None
        if document is not None:
            result[0] = ("Transcribe Again...\t" + KEY, Row(exact))
    if include_read:
        from quill.ui.podcasts.transcript_actions import has_transcript

        if has_transcript(show, episode):
            result.append((
                "Read Transcript...\tAlt+Shift+R",
                Row(lambda: exact(read=True)),
            ))
    return result


def _guarded_allowed(host: Any) -> bool:
    from quill.ui import collection_surface as life
    from quill.ui.podcasts.collection_membership import enabled

    return enabled() and life.alive(host) and not getattr(host, "_safe_mode", False)


def _guarded_audio_current(host: Any, show: Any, episode: Any, source: Path) -> bool:
    """Verify current guarded membership and exact independent audio at dispatch."""
    from quill.core.paths import app_data_dir
    from quill.core.podcasts import public_collection_library as store
    from quill.core.podcasts.public_collection_feed import verified_audio

    if not _guarded_allowed(host):
        return False
    try:
        current = store.load(app_data_dir()).find_show(show.id)
        live = current.find_episode(episode.guid) if current is not None else None
        return bool(
            live is not None
            and current is not None
            and not current.pending
            and live.audio_url == episode.audio_url
            and store.download_path(app_data_dir(), current, live) == source
            and verified_audio(source)
        )
    except (OSError, ValueError, store.GuardedLibraryError):
        return False


def local_collection(host: Any, show_id: str, guid: str, address: str) -> None:
    if not _guarded_allowed(host):
        return
    from quill.core.paths import app_data_dir
    from quill.core.podcasts import public_collection_library as store
    from quill.core.podcasts.public_collection_feed import verified_audio

    try:
        show = store.load(app_data_dir()).find_show(show_id)
        episode = show.find_episode(guid) if show is not None else None
        if episode is None or show is None or show.pending or episode.audio_url != address:
            host._announce("The collection episode changed. Nothing transcribed.")
            return
        path = store.download_path(app_data_dir(), show, episode)
        if not verified_audio(path):
            host._announce(
                "Download this collection episode first, then choose Transcribe Episode."
            )
            return
    except (OSError, ValueError, store.GuardedLibraryError):
        host._announce("Could not verify the collection audio. Nothing transcribed.")
        return
    run(host, show, episode, source=path)


def browse(host: Any, feed: str, title: str, episode: Any) -> None:
    from quill.core.podcasts.browse_playback import remember_episode

    if getattr(host, "_safe_mode", False) or getattr(host, "_podcast_library_loading", False):
        host._announce("Cast cannot open this episode right now.")
        return
    pair = remember_episode(host._podcast_library, feed, title, episode)
    if pair is None or pair[1].audio_url != episode.audio_url:
        host._announce("Could not verify the exact publisher episode.")
        return
    host._save_podcast_library()
    run(host, *pair)
