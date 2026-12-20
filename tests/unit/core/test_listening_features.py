"""Core coverage for the remaining Radio 4.0 cross-app features."""

from datetime import UTC, datetime
from pathlib import Path

from quill.core.audio_device_policy import DeviceFallbackPolicy, device_transition
from quill.core.listening_notes import (
    ListeningNote,
    insert_export_deduplicated,
    render_html,
    render_markdown,
)
from quill.core.listening_queue_export import QueueItem, queue_playlist_text, review_queue
from quill.core.live_moment import (
    close_moment,
    create_moment,
    handoff_moment,
    load_live_moments,
    save_live_moment,
)
from quill.core.pinned_playback import (
    PinnedSlot,
    load_pinned_slots,
    resolve_pinned_slot,
    save_pinned_slots,
)
from quill.core.radio.audition import AuditionState


def test_audition_rejects_late_search_and_preserves_filters() -> None:
    state = AuditionState()
    old = state.begin_search("jazz", {"country": "US"}, "RadioBrowser")
    state.replace_results(old, ("jazz-1", "jazz-2"))
    newest = state.begin_search("classical", {"country": "IE"}, "RadioBrowser")
    assert not state.replace_results(old, ("old-1",))
    assert state.replace_results(newest, ("classic-1",))
    assert state.query == "classical"
    assert state.filters["country"] == "IE"
    assert state.visible_keys == ("classic-1",)


def test_listening_queue_review_distinguishes_copy_download_and_expired_links() -> None:
    local = QueueItem("Local", "local-1", local_path=__file__)
    missing = QueueItem("Missing", "missing", local_path="/missing/file.mp3")
    download = QueueItem("Episode", "episode-1", downloadable_url="https://example.org/a.mp3")
    expired = QueueItem(
        "Expired",
        "expired",
        downloadable_url="https://example.org/b.mp3",
        expires=True,
    )
    review = review_queue((local, missing, download, expired), allow_copy=True, allow_download=True)
    assert [item.title for item in review.included] == ["Local", "Episode"]
    assert [reason for _item, reason in review.excluded] == [
        "The local file is missing or unavailable.",
        "The download link expires and cannot be transferred safely.",
    ]


def test_live_moment_handoff_requires_end_and_current_recording() -> None:
    moment = create_moment("m-1", "Interview", 12000, "radio", "Test station")
    assert not handoff_moment(moment, studio_available=True, recording_path=None).can_edit
    finished = close_moment(moment, 190000)
    assert handoff_moment(finished, studio_available=True, recording_path=None).reason
    path = Path(__file__)
    handoff = handoff_moment(finished, studio_available=False, recording_path=path)
    assert not handoff.can_edit
    assert "local-file" in handoff.reason


def test_listening_notes_deduplicate_and_render_replay_links() -> None:
    at = datetime(2026, 12, 20, tzinfo=UTC)
    note = ListeningNote(
        "episode-1",
        "A Show",
        "podcast",
        125000,
        "Remember this answer",
        at,
        replay_url="https://example.org/episode",
    )
    assert insert_export_deduplicated((), (note, note))[0] == note
    markdown = render_markdown((note,))
    assert "# Listening Notes" in markdown
    assert "## A Show" in markdown
    assert "[2:05](https://example.org/episode)" in markdown


def test_pinned_slots_do_not_launch_empty_or_unavailable_targets() -> None:
    assert "empty" in resolve_pinned_slot(None, True).sentence
    slot = PinnedSlot("Morning station", "radio", "morning")
    assert resolve_pinned_slot(slot, False).sentence.endswith("right now.")
    assert resolve_pinned_slot(slot, True).available


def test_audio_device_policy_never_routes_private_monitor_to_speakers() -> None:
    policy = DeviceFallbackPolicy(missing_device="fallback", private_monitor_to_speakers=False)
    action, sentence = device_transition(
        policy,
        route_kind="monitor",
        original_available=False,
        fallback_available=True,
    )
    assert action == "pause"
    assert "private monitor" in sentence


def test_audition_go_to_playing_and_page_append() -> None:
    state = AuditionState()
    state.reset_results(("one", "two"))
    state.preview("two")
    state.mark_playing("one")
    assert state.go_to_playing() == "one"
    assert state.next_new_page(("one", "two"), ("two", "three")) == ("one", "two", "three")


def test_queue_playlist_is_ordered_and_preserves_identifier() -> None:
    text = queue_playlist_text((
        QueueItem("First", "one", downloadable_url="https://example.org/1.mp3"),
        QueueItem(
            "Second",
            "two",
            downloadable_url="https://example.org/2.mp3",
            public_identifier="cast:episode:two",
        ),
    ))
    assert text.index("First") < text.index("Second")
    assert "cast:episode:two" in text


def test_live_moment_persistence_round_trips(tmp_path: Path) -> None:
    moment = create_moment("m-1", "Interview", 12000, "radio", "Test station")
    moment = close_moment(moment, 190000)
    assert save_live_moment(tmp_path, moment)
    assert load_live_moments(tmp_path) == (moment,)


def test_listening_notes_html_is_accessible(tmp_path: Path) -> None:
    at = datetime(2026, 12, 20, tzinfo=UTC)
    note = ListeningNote(
        "episode-1",
        "A Show",
        "podcast",
        125000,
        "Remember & review",
        at,
        replay_url="https://example.org/episode?a=1&b=2",
    )
    html = render_html((note,))
    assert "<h1>Listening Notes</h1>" in html
    assert "<h2>A Show</h2>" in html
    assert "Remember &amp; review" in html


def test_pinned_slots_persist_by_name_and_target(tmp_path: Path) -> None:
    slot = PinnedSlot("Morning", "radio", "morning-station", "Ctrl+Alt+1")
    assert save_pinned_slots(tmp_path, (slot,))
    assert load_pinned_slots(tmp_path) == (slot,)
