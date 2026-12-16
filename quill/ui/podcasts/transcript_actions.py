"""Everything the Podcast Manager does with a transcript.

Moved out of ``manager_phase4`` when **Read Transcript...** arrived: that module
was exactly at its GATE-11 ceiling, and the four transcript commands were already
a self-contained group with one shared fetch. Plain functions taking the manager
as ``host``, like the other extracted UI helpers.

The three commands, and why there are three rather than one:

* **Read Transcript...** opens the shared reader
  (:mod:`quill.ui.transcript_reader`) with **timed cues**, so it can follow the
  audio, take you to the moment a line was spoken, and say where a search hit
  falls. This is the one that was missing.
* **Open Transcript in Editor** uses the same speaker edits and display options.
* **Save Transcript As** chooses one of the reader's formats.
* **Rename Speakers** opens that episode's reader and its speaker picker.

One fetch path serves all four (:func:`read_transcript`), on the task manager and
never on the UI thread, with the feed's own authentication where the feed needs
it and a Safe Mode refusal. A fetched transcript is cached on the way past, so
Search Everywhere finds it later with no second request.
"""

from __future__ import annotations

from typing import Any


def _transcript_detail(host: Any) -> str:
    """How much scaffolding an exported transcript keeps, per this install.

    From QUILL Cast's own history, which carries the same field under the same
    name as Quill Radio's -- so a transcript saved from either app comes out
    the same shape. "" reads as the shipped default.
    """
    for owner in (host, getattr(host, "_host", None)):
        detail = getattr(getattr(owner, "_podcast_history", None), "transcript_detail", "")
        if detail:
            return str(detail)
    return ""


def read_transcript(host: Any, show: Any, episode: Any, *, action: str = "read") -> None:
    """Open the episode's transcript in the shared reader.

    Cues rather than text, because the whole point of the reader is the timings.
    The player is handed over as two callables, so the reader never learns what a
    podcast controller is.
    """
    from quill.core.podcasts import feed_auth
    from quill.core.podcasts import transcripts as transcripts_module

    if not getattr(episode, "transcript_url", ""):
        # Said plainly rather than offered and then refused. Publishing a
        # transcript is optional, and an episode without one is ordinary.
        host._announce(
            f"{episode.title} has no published transcript. "
            "You can transcribe the downloaded audio in QUILL instead."
        )
        return
    if host._task_manager is None:
        host._announce("Transcript fetching is unavailable right now.")
        return

    host._announce("Fetching transcript...")
    auth_header = feed_auth.auth_header_for_url(show, episode.transcript_url)

    def _work(**_kwargs: object) -> list:
        cues = transcripts_module.fetch_transcript_cues(
            episode.transcript_url,
            episode.transcript_type,
            safe_mode=host._safe_mode,
            auth_header=auth_header,
            include_untimed=True,
        )
        if cues:
            # Cache the text form on the way past, so Search Everywhere finds
            # this episode later without a second request.
            transcripts_module.save_cached_transcript(
                show.id, episode.guid, transcripts_module.cues_to_text(cues)
            )
        return cues

    def _ok(_op: str, cues: object) -> None:
        host._wx.CallAfter(_open_reader, host, show, episode, cues, action)

    def _failed(_op: str, error: object) -> None:
        from quill.ui.podcasts.failure_report import report_failure

        report_failure(host, f"Transcript failed: {error}")

    host._task_manager.submit("podcast-transcript-cues", _work, on_success=_ok, on_failure=_failed)


def _open_reader(host: Any, show: Any, episode: Any, cues: object, action: str = "read") -> None:
    from quill.core.podcasts.chapter_sources import parse_show_notes_chapters, psc_chapters
    from quill.core.transcription.document import Section, TranscriptFormatError
    from quill.core.transcription.reader_source import from_recording
    from quill.ui.podcasts.transcript_window import open_transcript_window

    rows = list(cues) if isinstance(cues, list) else []
    if not rows:
        host._announce(
            f"{episode.title}'s transcript could not be read. "
            "It may be in a form Quill does not understand yet."
        )
        return
    controller = getattr(host, "_controller", None)
    chapters = psc_chapters(episode) or parse_show_notes_chapters(
        getattr(episode, "description", "") or ""
    )
    sections = tuple(Section(chapter.title, chapter.start_ms) for chapter in chapters)
    series = str(getattr(show, "title", "") or "")
    try:
        session = from_recording(
            rows,
            title=episode.title,
            show=series,
            key=f"cast:{show.id}:{episode.guid}",
            sections=sections,
            legacy=_transcript_detail(host),
        )
    except TranscriptFormatError as error:
        host._announce(str(error))
        return
    if action == "save":
        from quill.ui.dialog_contract import show_modal_dialog
        from quill.ui.transcript_reader_save import save_as

        save_as(
            host.dialog,
            session,
            host._announce,
            modal=getattr(host, "_show_modal_dialog", None) or show_modal_dialog,
        )
        return
    if action == "editor":
        from quill.core.editor_handoff import reader_document

        document, line = reader_document(
            session,
            0,
            source_app=getattr(host, "_handoff_source_app", "") or "QUILL",
            bookmarks=_episode_bookmarks(show, episode),
        )
        host._on_send_show_notes(
            document, kind="transcript", title=episode.title, show=series, line=line, wrapped=True
        )
        return
    playing = session.timed and _is_playing(controller, episode)
    # A peer (qc.md Phase 4): one Transcript window, raised with this episode.
    window = open_transcript_window(
        host,
        host.dialog,
        title=episode.title,
        cues=rows,
        session=session,
        # Jumping is offered only while *this* episode is the one playing.
        # Seeking a different episode to a line in this transcript would be
        # worse than not offering it -- and it is why Find says "Enter plays
        # from here" only when there is something to play.
        position_ms=(lambda: controller.position_ms() if _is_playing(controller, episode) else -1)
        if playing
        else None,
        seek_to_ms=(lambda ms: _is_playing(controller, episode) and bool(controller.seek_to(ms)))
        if playing
        else None,
        announce=host._announce,
        show_modal_dialog=getattr(host, "_show_modal_dialog", None),
        on_send_to_quill=getattr(host, "_on_send_show_notes", None),
        show_title=str(getattr(show, "title", "") or ""),
        source_url=str(getattr(episode, "audio_url", "") or ""),
        transcript_detail=_transcript_detail(host),
        source_app=str(getattr(host, "_handoff_source_app", "") or ""),
        bookmarks=_episode_bookmarks(show, episode),
    )
    if action == "rename" and window.reader:
        window.reader.rename_speaker(pick=True)


def show_title_of(library: Any, episode: Any) -> str:
    """The title of the show *episode* belongs to, or ``""``."""
    guid = getattr(episode, "guid", None)
    for show in getattr(library, "shows", None) or ():
        if any(item.guid == guid for item in getattr(show, "episodes", ())):
            return str(getattr(show, "title", "") or "")
    return ""


def _episode_bookmarks(show: Any, episode: Any) -> list[tuple[int, str]]:
    """This episode's bookmarks as (position, note), for the QUILL document."""
    from quill.core import bookmark_anchors
    from quill.core.media.bookmarks import BookmarkStore

    anchor = bookmark_anchors.for_episode(getattr(show, "id", ""), getattr(episode, "guid", ""))
    if not anchor:
        return []
    try:
        marks = BookmarkStore().list(anchor)
    except Exception:  # noqa: BLE001 - a transcript opens without its bookmarks
        return []
    return [(mark.position_ms, mark.note or mark.label) for mark in marks]


def _is_playing(controller: Any, episode: Any) -> bool:
    """Whether *episode* is the one currently playing."""
    if controller is None:
        return False
    state = getattr(controller, "state", None)
    return bool(state is not None and getattr(state, "episode_guid", "") == episode.guid)


def save_transcript(host: Any, show: Any, episode: Any) -> None:
    """Use the same saved names, settings and captions as the episode reader."""
    read_transcript(host, show, episode, action="save")


def open_in_editor(host: Any, show: Any, episode: Any) -> None:
    if host._on_send_show_notes is None:
        host._announce("Opening in the editor is not available here.")
        return
    read_transcript(host, show, episode, action="editor")


def fetch_then(host: Any, show: Any, episode: Any, consume: object) -> None:
    """Fetch the transcript as text, off the UI thread, then hand it to *consume*."""
    from quill.core.podcasts import feed_auth
    from quill.core.podcasts import transcripts as transcripts_module

    if host._task_manager is None:
        host._announce("Transcript fetching is unavailable right now.")
        return
    host._announce("Fetching transcript...")
    auth_header = feed_auth.auth_header_for_url(show, episode.transcript_url)

    def _do_fetch(**_kwargs: object) -> str:
        text = transcripts_module.fetch_and_parse_transcript(
            episode.transcript_url,
            episode.transcript_type,
            safe_mode=host._safe_mode,
            auth_header=auth_header,
        )
        if text:
            # Cache so Search Everywhere can search it with no re-fetch.
            transcripts_module.save_cached_transcript(show.id, episode.guid, text)
        return text

    def _on_success(_op: str, text: str) -> None:
        if not str(text or "").strip():
            host._wx.CallAfter(host._announce, "That transcript has no text to use.")
            return
        host._wx.CallAfter(consume, text)

    def _on_failure(_op: str, error: object) -> None:
        from quill.ui.podcasts.failure_report import report_failure

        report_failure(host, f"Transcript failed: {error}")

    host._task_manager.submit(
        "podcast-transcript", _do_fetch, on_success=_on_success, on_failure=_on_failure
    )


def view_show_notes(host: Any, episode: Any) -> None:
    """Open one episode's show notes.

    Here rather than in the manager dialog (GATE-11, and it belongs): this
    module already owns "open a reading surface for this episode", and the show
    notes viewer is the other half of the transcript reader -- same episode,
    same two verbs on it (save it, list its links).
    """
    from quill.ui.podcasts.peer_window import open_peer
    from quill.ui.podcasts.show_notes_dialog import ShowNotesWindow

    controller = getattr(host, "_controller", None)

    def seek(ms: int) -> None:
        # A timestamp seeks the episode only while it is the one playing; the
        # Manager's list may be about any episode, and starting one from a
        # window about reading would be a surprise.
        state = getattr(controller, "state", None)
        if state is not None and state.episode_guid == episode.guid:
            controller.seek(int(ms))
            from quill.core.media.timecode import format_spoken

            host._announce(f"At {format_spoken(int(ms))}.")
            return
        host._announce("Play this episode first; its timestamps seek while it is playing.")

    # A peer (qc.md Phase 4): one Show Notes window, raised with whichever
    # episode was asked about.
    send = getattr(host, "_on_send_show_notes", None)
    show_title = show_title_of(getattr(host, "_library", None), episode)
    content: dict[str, Any] = {
        "episode_title": episode.title,
        "description_html": episode.description,
        # FUX-02: the show travels with the notes, so the document names it.
        "on_send_to_editor": (
            (lambda text, **about: send(text, show=show_title, **about)) if send else None
        ),
        "on_seek": seek if controller is not None else None,
    }
    existing = getattr(host, "_show_notes_window", None)
    if existing is not None and existing.frame:
        existing.load(**content)
    open_peer(
        host,
        "_show_notes_window",
        lambda owner: ShowNotesWindow(owner.dialog, announce_cb=owner._announce, **content),
    )


def open_chapters(host: Any, show: Any, episode: Any) -> None:
    """Fetch this episode's chapters off-thread, then show the list.

    Here for the same reason as :func:`view_show_notes` (GATE-11, and it
    belongs): chapters, transcript and show notes are the three reading
    surfaces an episode has, and the fetch-then-open shape is identical for
    all three.
    """
    from quill.core.podcasts.chapter_sources import build_episode_chapters

    if show is None or episode is None or host._task_manager is None:
        return

    def _do_fetch(**_kwargs: object):
        return build_episode_chapters(episode, show, safe_mode=host._safe_mode)

    def _on_success(_op: str, result: object) -> None:
        host._open_chapters_dialog(show, episode, result)

    def _on_failure(_op: str, error: Exception) -> None:
        from quill.ui.podcasts.failure_report import report_failure

        report_failure(host, f"Could not load chapters: {error}")

    host._announce("Loading chapters...")
    host._task_manager.submit(
        "podcast-chapters-dialog", _do_fetch, on_success=_on_success, on_failure=_on_failure
    )
