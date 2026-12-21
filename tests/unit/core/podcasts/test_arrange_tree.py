"""Projected Cast sibling order, copy identity and actual library persistence."""

from __future__ import annotations

import pytest

from quill.core.arrange import arrange, drop
from quill.core.podcasts import arrange_tree as tree
from quill.core.podcasts import folder_membership, library_view
from quill.core.podcasts.models import PodcastFolder, PodcastShow
from quill.core.podcasts.sorting import sort_shows
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library


def _library():
    library = PodcastLibrary()
    library.folders = [PodcastFolder(id=key, name=key.title()) for key in ("west", "east")]
    for title, parent in [
        ("zulu", "west"),
        ("alpha", "west"),
        ("mike", "west"),
        ("echo", "east"),
        ("beta", "east"),
    ]:
        library.add_show(
            PodcastShow(id=title, title=title.title(), is_local=True, folder_id=parent)
        )
    return library


def _groups(library):
    def shape(nodes):
        return tuple(
            (
                (n.kind if n.id != library_view.NO_FOLDER else "group", n.id),
                n.open,
                shape(n.children),
            )
            for n in nodes
        )

    nodes = library_view.library_nodes(
        library, sort_shows(library.shows, library.settings.show_sort_mode)
    )
    return tree.tree_groups(shape(nodes), library_view.setting(library, "library_layout"))


WEST = tree.BRANCH + "west"
EAST = tree.BRANCH + "east"


@pytest.mark.parametrize("sort", ["title_az", "title_za"])
def test_sorted_siblings_start_from_what_was_visible_and_survive_restart(tmp_path, sort):
    library = _library()
    library.settings.show_sort_mode = sort
    library_view.set_setting(library, "folder_sort_mode", "name_az")
    groups = _groups(library)
    row = tree.identify(library, WEST, groups[WEST][-1])
    plan = arrange(groups[WEST], row.key, 1)
    tree.save_move(library, groups, row, WEST, plan)
    save_library(tmp_path, library)
    loaded = load_library(tmp_path, strict=True)
    assert loaded.settings.show_sort_mode == "custom"
    assert _groups(loaded) == {**groups, WEST: plan.order}
    assert loaded.find_show(row.key[5:]).folder_id == "west"


def test_a_copy_has_its_own_order_and_drop_moves_only_that_placement(tmp_path):
    library = _library()
    show = library.find_show("mike")
    library.folders.append(PodcastFolder(id="third", name="Third"))
    library.add_show(PodcastShow(id="third", title="Test", is_local=True, folder_id="third"))
    folder_membership.copy_to(library, show, "east")
    groups = _groups(library)
    row = tree.identify(library, EAST, "show:mike")
    tree.save_move(library, groups, row, EAST, arrange(groups[EAST], row.key, 1))
    assert _groups(library)[WEST] == groups[WEST]
    groups = _groups(library)
    target = tree.BRANCH + "third"
    move = drop(groups[target], row.key, "show:third", before=False, insert=True)
    assert tree.save_move(library, groups, row, target, move) == ("show", "mike", "third")
    save_library(tmp_path, library)
    loaded = load_library(tmp_path)
    assert folder_membership.placements(loaded, loaded.find_show("mike")) == ("west", "third")
    assert _groups(loaded)[target] == ("show:third", "show:mike")
    assert _groups(loaded)[WEST] == groups[WEST]
    assert "show:mike" not in _groups(loaded)[EAST]


def test_unsafe_or_stale_drops_never_change_sort_or_parent():
    library = _library()
    groups = _groups(library)
    row = tree.identify(library, tree.ROOT, "folder:west")
    into_self = drop(groups[WEST], row.key, "show:zulu", before=True, insert=True)
    with pytest.raises(ValueError):
        tree.save_move(library, groups, row, WEST, into_self)
    assert library.settings.show_sort_mode == "title_az"
    assert _groups(library) == groups
    stale = tree.identify(library, WEST, "show:mike")
    library.find_show("mike").folder_id = "east"
    with pytest.raises(ValueError):
        tree.save_move(library, groups, stale, WEST, arrange(groups[WEST], stale.key, 1))
    assert library.find_show("mike").folder_id == "east"
    assert tree.ORDERS not in library.extra_settings


@pytest.mark.parametrize("layout", ["mixed", "folders_first", "folders_only", "podcasts_only"])
def test_every_layout_honors_the_selected_sibling_scope(layout):
    library = _library()
    library_view.set_setting(library, "library_layout", layout)
    library.add_show(PodcastShow(id="free", title="Free", is_local=True))
    groups = _groups(library)
    scope = tree.FLAT if layout == "podcasts_only" else tree.ROOT
    row = tree.identify(library, scope, groups[scope][-1])
    move = arrange(groups[scope], row.key, 1)
    tree.save_move(library, groups, row, scope, move)
    assert _groups(library) == {**groups, scope: move.order}
