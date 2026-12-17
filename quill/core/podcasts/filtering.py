"""Filtering for podcast episode and show lists, and a cross-library
"Search Everywhere" -- pure functions, wx-free.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.core.podcasts.transcript_index import TranscriptMatch

EPISODE_FILTER_MODES = (
    "all",
    "unplayed",
    "in_progress",
    "played",
    "downloaded",
    "not_downloaded",
    # "Filtered out" is the one mode this module cannot answer: it asks what a
    # *podcast's own Episode Filter* is holding back, which needs the library
    # and not just a list of episodes. It is listed here because it is a real
    # mode of the same dropdown, and answered by the Podcast Manager (see
    # ui/podcasts/episode_search.py); :func:`filter_episodes` treats it as
    # "all", which is the safe direction -- more episodes, never fewer.
    #
    # It exists so that no hiding scope can make an episode unreachable. A
    # filter that removes episodes from a list is only defensible while there
    # is a list that shows them.
    "filtered_out",
)
SHOW_FILTER_MODES = ("all", "favorites_only", "has_unplayed")


def filter_episodes(
    episodes: list[PodcastEpisode], mode: str, *, window_seconds: int = 0
) -> list[PodcastEpisode]:
    """Return only the episodes matching *mode* (unrecognized modes behave
    like ``"all"``). *window_seconds* is the podcast's finish window, which
    decides whether a place in the closing credits is still "in progress"
    (:func:`finish_window.is_in_progress`)."""
    if mode == "unplayed":
        return [e for e in episodes if e.unheard]
    if mode == "in_progress":
        # Started but not finished: there is a saved resume position and the
        # episode has not been marked played. This is the list most people
        # actually want -- "what am I in the middle of?"
        from quill.core.podcasts.finish_window import is_in_progress

        return [e for e in episodes if is_in_progress(e, window_seconds)]
    if mode == "played":
        return [e for e in episodes if e.played]
    if mode == "downloaded":
        return [e for e in episodes if e.downloaded_path]
    if mode == "not_downloaded":
        return [e for e in episodes if not e.downloaded_path]
    return list(episodes)


def filter_shows(shows: list[PodcastShow], mode: str) -> list[PodcastShow]:
    """Return only the shows matching *mode* (unrecognized modes behave like
    ``"all"``)."""
    if mode == "favorites_only":
        return [s for s in shows if s.is_favorite]
    if mode == "has_unplayed":
        return [s for s in shows if any(e.unheard for e in s.episodes)]
    return list(shows)


def filter_episodes_by_text(episodes: list[PodcastEpisode], query: str) -> list[PodcastEpisode]:
    """Episodes whose title OR description contains *query*.

    Case-insensitive substring; an empty query matches everything. This is the
    episode list's own **inside one show** search (list.md section 5),
    deliberately distinct from the cross-library Search Everywhere: the answer
    to "which episode of *this* show was the one about the harbour" should not
    arrive mixed with forty other shows.

    Titles *and* descriptions, because a show that numbers its episodes and
    describes them in the notes -- which is most interview podcasts -- is
    exactly the case where a title-only search finds nothing at all.
    """
    needle = query.strip().casefold()
    if not needle:
        return list(episodes)
    return [
        e for e in episodes if needle in e.title.casefold() or needle in e.description.casefold()
    ]


def search_summary(matched: int, total: int, query: str, *, noun: str = "episode") -> str:
    """What an in-show search says on submit (section 5.3).

    Counted, like every other list verb in this family (11.4): a search that
    says only "found" leaves a listener who cannot see the list unable to tell
    one match from forty. A search with no matches says what was searched
    rather than announcing a zero, and says that the filter above it may be
    the reason.
    """
    text = query.strip()
    if not text:
        return f"Search cleared. Showing all {total} {noun}{'' if total == 1 else 's'}."
    if not matched:
        return (
            f"No {noun} matches {text!r}. {total} {noun}"
            f"{'' if total == 1 else 's'} were searched, titles and descriptions; "
            "a filter above may be narrowing the list."
        )
    return (
        f"{matched} of {total} {noun}{'' if total == 1 else 's'} match {text!r}, "
        "by title or description."
    )


def filter_shows_by_text(shows: list[PodcastShow], query: str) -> list[PodcastShow]:
    """Shows whose title contains *query* (case-insensitive substring; an
    empty query matches everything) -- the subscription tree's inline search
    box, sized for libraries in the hundreds or thousands of shows."""
    needle = query.strip().casefold()
    if not needle:
        return list(shows)
    return [s for s in shows if needle in s.title.casefold()]


@dataclass(frozen=True, slots=True)
class SearchResult:
    """One match from :func:`search_everywhere`."""

    kind: str  # "show" | "episode" | "note" | "transcript"
    show: PodcastShow
    episode: PodcastEpisode | None = None
    note_preview: str = ""

    @property
    def label(self) -> str:
        if self.kind == "show":
            return f"Show: {self.show.title}"
        if self.kind == "episode" and self.episode is not None:
            return f"Episode: {self.episode.title} ({self.show.title})"
        if self.kind == "note" and self.episode is not None:
            return f'Note on "{self.episode.title}": {self.note_preview}'
        if self.kind == "transcript" and self.episode is not None:
            return f'Transcript of "{self.episode.title}": {self.note_preview}'
        return self.show.title


def transcript_matches(
    query: str, transcripts: Iterable[tuple[str, str, str]]
) -> list[TranscriptMatch]:
    """Match one file at a time. Keep only the IDs and short previews for the UI."""
    needle = query.strip().casefold()
    if not needle:
        return []
    matches = []
    for show_id, guid, text in transcripts:
        folded = text.casefold()
        position = folded.find(needle)
        if position >= 0:
            shown = text if len(folded) == len(text) else folded
            snippet = " ".join(shown[max(0, position - 30) : position + 50].split())
            matches.append(TranscriptMatch(show_id, guid, snippet))
    return matches


def search_everywhere(
    library: PodcastLibrary,
    query: str,
    *,
    episode_notes: list | None = None,
    transcripts: list[tuple[str, str, str]] | None = None,
    transcript_hits: list[TranscriptMatch] | None = None,
) -> list[SearchResult]:
    """Search every subscription, episode, (optionally) episode note, and
    (optionally) cached transcript for *query* (case-insensitive substring
    match). Shows first, then episodes, then notes, then transcripts -- each
    group in library order. ``transcripts`` is
    ``(show_id, episode_guid, text)`` tuples (see
    ``transcripts.iter_cached_transcripts``): only transcripts already
    fetched or transcribed are searchable, never a network fetch."""
    needle = query.strip().casefold()
    if not needle:
        return []
    # Episode Filters, when the podcast's rules were given the "search" scope.
    # Off by default and deliberately so: search is how somebody looks for a
    # thing they know exists, and a search that silently declines to find it is
    # a worse failure than a list that declines to show it. Somebody who checks
    # it has said they never want to see the segment again, including here.
    from quill.core.podcasts.episode_filter_maintenance import hide_predicate
    from quill.core.podcasts.models_filters import SCOPE_SEARCH

    hidden_for: dict[str, object] = {
        show.id: hide_predicate(library, show, SCOPE_SEARCH) for show in library.shows
    }

    def _hidden(show: PodcastShow, episode: PodcastEpisode) -> bool:
        predicate = hidden_for.get(show.id)
        return predicate is not None and bool(predicate(episode))  # type: ignore[operator]

    if transcripts:
        transcript_hits = transcript_matches(query, transcripts)
    # Resolve matches during the existing episode pass. A common word can
    # occur in every transcript, so a fresh linear lookup per hit is costly.
    wanted = {(hit.show_id, hit.episode_guid) for hit in transcript_hits or ()}
    matched: dict[tuple[str, str], PodcastEpisode] = {}
    results: list[SearchResult] = []
    for show in library.shows:
        if needle in show.title.casefold():
            results.append(SearchResult("show", show))
    for show in library.shows:
        for episode in show.episodes:
            if wanted and (show.id, episode.guid) in wanted:
                matched.setdefault((show.id, episode.guid), episode)
            if needle in episode.title.casefold() and not _hidden(show, episode):
                results.append(SearchResult("episode", show, episode))
    if episode_notes:
        shows_by_id = {show.id: show for show in library.shows}
        for note in episode_notes:
            if needle not in note.text.casefold():
                continue
            note_show = shows_by_id.get(note.show_id)
            if note_show is None:
                continue
            note_episode = note_show.find_episode(note.episode_guid)
            if note_episode is None or _hidden(note_show, note_episode):
                continue
            preview = note.text.splitlines()[0]
            results.append(SearchResult("note", note_show, note_episode, preview))
    if transcript_hits:
        shows_by_id = {show.id: show for show in library.shows}
        for hit in transcript_hits:
            t_show = shows_by_id.get(hit.show_id)
            if t_show is None:
                continue
            t_episode = matched.get((hit.show_id, hit.episode_guid))
            if t_episode is None or _hidden(t_show, t_episode):
                continue
            results.append(SearchResult("transcript", t_show, t_episode, hit.snippet))
    return results
