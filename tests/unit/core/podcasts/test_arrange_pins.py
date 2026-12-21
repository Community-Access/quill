"""Persistence, view limits and guarded undo for Cast's Arrange lists."""

from __future__ import annotations

import pytest

from quill.core.arrange import ListState, Row, arrange
from quill.core.podcasts import arrange_history as history
from quill.core.podcasts import arrangements, custom_names, library_view
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library


def test_groups_keep_hidden_slots_and_columns_they_do_not_own():
    plan = ListState.read({"pinned": ["x", "missing", "y", "y", 2], "order": ["c", "a"]})
    assert plan.project("abcxy") == ("x", "y", "c", "a", "b")
    assert plan.band(plan.project("abcxy"), "a") == ("c", "a", "b")
    moved = plan.save_band(arrange(("x", "y"), "y", 1))
    assert moved.pinned == ("y", "missing", "x")
    assert moved.order == plan.order
    assert moved.write({"view": {"count": False}})["view"] == {"count": False}
    assert moved.toggle_pin("x").project("axcyb") == ("y", "c", "a", "x", "b")
    with pytest.raises(ValueError, match="same group"):
        moved.save_band(arrange(("x", "a"), "x", 2))


def test_episode_outside_both_caps_stays_pinned_without_revealing_hidden_content(tmp_path):
    library = PodcastLibrary()
    show = PodcastShow(id="local", title="Book", is_local=True)
    for i in range(1200):
        show.episodes.append(PodcastEpisode(guid=str(i), title=f"Page {i}", audio_url=f"page-{i}"))
    library.add_show(show)
    scope = arrangements.show_scope(show.id)
    pins = ListState(pinned=tuple(arrangements.episode_key(show.id, g) for g in ("1199", "1198")))
    for group in (scope, "personal_audio", "continue_listening"):
        arrangements.save(library, group, pins)
    show.episodes[1199].hidden = True
    save_library(tmp_path, library)
    reopened = load_library(tmp_path)
    stored = reopened.find_show(show.id)
    rows, hidden = arrangements.tree_episodes(reopened, stored, 200)
    assert len(rows) == 200 and hidden == 999
    assert rows[0] == ("local\x001198", "Page 1198, pinned")
    assert all("1199" not in name for _, name in rows)
    for scope in ("personal_audio", "continue_listening"):
        pairs = arrangements.pairs_for_place(
            reopened, scope, ((stored, e) for e in stored.episodes if not e.hidden), limit=1000
        )
        assert len(pairs) == 1000
        assert pairs[0][1].guid == "1198"
        assert len({e.guid for _, e in pairs}) == 1000
    assert not arrangements.state(reopened, "downloads").pinned


def test_same_show_in_two_folders_only_pins_the_selected_copy(tmp_path):
    library = PodcastLibrary()
    first = library.add_folder("First")
    other = library.add_folder("Other")
    show = PodcastShow(id="s", title="Zed", folder_id=first.id, is_local=True)
    library.add_show(show)
    library.add_show(PodcastShow(id="a", title="A", folder_id=first.id, is_local=True))
    library.show_folder_copies[show.id] = [other.id]
    arrangements.save(library, "tree:folder:" + first.id, ListState(pinned=("show:s",)))
    save_library(tmp_path, library)
    library = load_library(tmp_path)
    parents = {
        node.id: node for node in library_view.library_nodes(library, list(reversed(library.shows)))
    }
    assert parents[first.id].children[0].id == show.id
    assert parents[first.id].children[0].label.count("pinned") == 1
    assert "pinned" not in parents[other.id].children[0].label
    assert library.settings.show_sort_mode == "title_az"


def test_undo_personal_name_preserves_the_latest_feed_title_and_playback():
    library = PodcastLibrary()
    show = PodcastShow(id="s", title="Original", is_local=True)
    ep = PodcastEpisode(guid="e", title="Story", audio_url="u")
    show.episodes.append(ep)
    library.add_show(show)
    row = Row("episodes:s", "episode:s\x00e", "Story")
    before = history.snapshot(library, row, "rename")
    custom_names.rename(ep, "My episode")
    change = history.Change(row, "rename", before, history.snapshot(library, row, "rename"))
    ep.feed_title = "Revised title"
    ep.position_ms = 9000
    change.undo(library)
    assert (ep.title, ep.feed_title, ep.position_ms) == ("Revised title", "", 9000)
    custom_names.rename(ep, "A newer name")
    with pytest.raises(ValueError, match="changed"):
        change.undo(library)
    assert ep.title == "A newer name"
