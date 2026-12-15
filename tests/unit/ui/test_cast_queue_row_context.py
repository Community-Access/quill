from __future__ import annotations

from types import SimpleNamespace

from quill.core.podcasts.models import QueueItem
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import queue_row_context as menu


def item(show, guid):
    return QueueItem(show, guid, added_at="2026-01-01T00:00:00")


def test_episode_removal_rechecks_exact_membership_and_leaves_download_alone():
    other, wanted = item("other", "same-guid"), item("show", "same-guid")
    library = PodcastLibrary(queue=[other])
    edits, speech = [], []
    host = SimpleNamespace(
        _library=library,
        _on_library_changed=lambda: edits.append(True),
        _announce=speech.append,
    )
    episode = SimpleNamespace(guid="same-guid", title="The episode", downloaded_path="kept.mp3")
    show = SimpleNamespace(id="show")
    assert menu.episode_queue_rows(host, show, episode) == []
    library.queue.append(wanted)
    [(label, remove)] = menu.episode_queue_rows(host, show, episode)
    assert label.replace("&", "") == "Remove from Play Queue"
    library.queue.pop()
    remove()
    assert library.queue == [other]
    assert not edits
    assert "no longer" in speech[-1]
    library.queue.insert(0, wanted)
    remove()
    assert library.queue == [other]
    assert edits == [True]
    assert episode.downloaded_path == "kept.mp3"


def test_main_queue_move_to_top_preserves_item_and_refreshes_place():
    items = [item("a", "1"), item("b", "1")]
    library = PodcastLibrary(queue=items.copy())
    refresh = []
    host = SimpleNamespace(
        _library=library,
        _current_place="queue",
        _on_library_changed=lambda: None,
        _refresh_place=lambda **kwargs: refresh.append(kwargs),
        _announce=lambda _: None,
    )
    rows = menu.episode_queue_rows(
        host, SimpleNamespace(id="b"), SimpleNamespace(guid="1", title="B")
    )
    assert rows[0][0].replace("&", "") == "Move to Top"
    rows[0][1]()
    assert library.queue == [items[1], items[0]]
    assert library.queue[0] is items[1]
    assert refresh == [{"keep": True}]


def test_dialog_top_preserves_multiple_rows_and_heading_members():
    items = [item("show", str(i)) for i in range(4)]
    selections = []
    for heading in (None, ("group", [1, 3])):
        library = PodcastLibrary(queue=items.copy())
        dialog = SimpleNamespace(
            _library=library,
            _selected_indexes=lambda h=heading: [] if h else [1, 3],
            _heading_group=lambda h=heading: h,
            _on_play=None,
            _marked_index=None,
            _marked_group=None,
            _on_mark=lambda: None,
            _on_remove=lambda: None,
            _on_library_changed=lambda: None,
            _reload=lambda **kw: selections.append(kw),
            _announce=lambda _: None,
        )
        rows = dict(menu.dialog_rows(dialog))
        assert not rows["Move &Up"].enabled
        rows["Move to &Top\tCtrl+Home"]()
        assert library.queue == [items[1], items[3], items[0], items[2]]
    assert selections == [{"select_many": [0, 1]}, {"select_many": [0, 1]}]


def test_native_menu_open_preserves_selection_and_uses_clicked_row(monkeypatch):
    focus, selected, popups = [], [], []
    pointer = SimpleNamespace(
        GetSelections=lambda: [1, 3],
        ScreenToClient=lambda p: p,
        HitTest=lambda p: p[0],
        SetFocus=lambda: focus.append(True),
        PopupMenu=popups.append,
    )
    dialog = SimpleNamespace(
        _list=pointer,
        _select_only=selected.append,
        _wx=SimpleNamespace(
            DefaultPosition=(-1, -1),
            NOT_FOUND=-1,
            Menu=lambda: SimpleNamespace(Destroy=lambda: None),
        ),
    )
    monkeypatch.setattr(menu.queue_catch_up, "catch_up", lambda _: None)
    monkeypatch.setattr(menu, "dialog_rows", lambda _: [("Move", menu.Row(lambda: None))])
    monkeypatch.setattr(menu, "_selection_keys", lambda _: ())
    monkeypatch.setattr(menu, "append_rows", lambda *_: None)
    monkeypatch.setattr(menu, "unique_menu_keys", lambda _: None)
    menu.show_dialog_menu(dialog, SimpleNamespace(GetPosition=lambda: (-1, -1)))
    menu.show_dialog_menu(dialog, SimpleNamespace(GetPosition=lambda: (3, 8)))
    assert selected == []
    menu.show_dialog_menu(dialog, SimpleNamespace(GetPosition=lambda: (2, 8)))
    assert selected == [2]
    menu.show_dialog_menu(dialog, SimpleNamespace(GetPosition=lambda: (-1, 8)))
    assert len(popups) == len(focus) == 3


def test_dialog_callback_refuses_selection_changed_while_menu_was_open(monkeypatch):
    heard = []
    dialog = SimpleNamespace(_announce=heard.append)
    monkeypatch.setattr(menu, "_selection_keys", lambda _: (("other", "guid"),))
    ran = []
    menu._run_current(dialog, (("wanted", "guid"),), menu.Row(lambda: ran.append(True)))
    assert not ran
    assert "selection changed" in heard[0]
