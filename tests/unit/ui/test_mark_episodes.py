from types import SimpleNamespace

from quill.ui.podcasts.mark_episodes import Marks, Row, available, snapshot


def test_noncontiguous_and_hidden_marks():
    a, b, c = [
        Row(("show", str(i)), title, "Podcast") for i, title in enumerate(("One", "Two", "Three"))
    ]
    marks = Marks([a, b, c], {a.key, c.key})
    visible = marks.visible("Two")
    assert visible == [b]
    marks.update(visible, {b.key})
    assert marks.checked == {a.key, b.key, c.key}
    assert "2 hidden" in marks.review(visible)
    marks.update(visible, set())
    assert marks.checked == {a.key, c.key}


def test_toolkit_gate():
    assert available(SimpleNamespace(Platform="__WXMSW__", VERSION=(4, 4, 0)))
    assert not available(SimpleNamespace(Platform="__WXMSW__", VERSION=(4, 3, 2)))
    assert not available(SimpleNamespace(Platform="__WXMAC__", VERSION=(4, 4, 0)))


def test_snapshot_excludes_nonlibrary_rows_and_duplicates():
    ep = SimpleNamespace(guid="ep", title="Episode")
    show = SimpleNamespace(
        id="show", title="Podcast", find_episode=lambda guid: ep if guid == "ep" else None
    )
    host = SimpleNamespace(
        _list_kind="episodes",
        _episodes=SimpleNamespace(GetItemCount=lambda: 4),
        _list_rows=[
            ("folder", "folder"),
            ("episode", "show\x00ep"),
            ("episode", "show\x00ep"),
            ("episode", "fake\x00ep"),
        ],
        _current_episodes=[ep] * 4,
        _show_for_selected_episode=lambda i: show,
        _library=SimpleNamespace(find_show=lambda x: show),
    )
    assert snapshot(host) == [(1, Row(("show", "ep"), "Episode", "Podcast"))]
    host._episodes.GetItemCount = lambda: 3
    assert snapshot(host) == []


def test_dispatch_revalidates_stale_identity(monkeypatch):
    from contextlib import nullcontext

    from quill.ui.podcasts import mark_episodes as module

    a, b, c = [Row(("show", str(i)), str(i), "Podcast") for i in range(3)]
    selected = []
    calls = []

    def select(index, state, mask):
        if index == -1:
            selected.clear()
        elif state:
            selected.append(index)

    wx = SimpleNamespace(
        Platform="__WXMSW__",
        VERSION=(4, 4, 0),
        LIST_STATE_SELECTED=1,
        EVT_LIST_ITEM_SELECTED=SimpleNamespace(typeId=1),
        EventBlocker=lambda *args: nullcontext(),
    )
    listing = SimpleNamespace(
        IsSelected=lambda index: index in selected,
        SetItemState=select,
        SetFocus=lambda: None,
        Focus=lambda i: None,
        EnsureVisible=lambda i: None,
    )
    rows = [(0, a), (1, b), (2, c)]
    host = SimpleNamespace(
        _wx=wx,
        _episodes=listing,
        _announce=calls.append,
        _on_bulk_queue=lambda: calls.append(tuple(selected)),
        _selected_rows=lambda: [
            (i, SimpleNamespace(id=rows[i][1].key[0]), SimpleNamespace(guid=rows[i][1].key[1]))
            for i in selected
        ],
    )
    monkeypatch.setattr(module, "snapshot", lambda _host: rows[:])
    monkeypatch.setattr(module, "choose", lambda *args: ({a.key, c.key}, "_on_bulk_queue"))
    module.show(host)
    assert calls == [(0, 2)]

    def stale(*args):
        rows.pop()
        return ({a.key, c.key}, "_on_bulk_queue")

    monkeypatch.setattr(module, "choose", stale)
    module.show(host)
    assert calls[-1] == "The episode list changed. No action taken; mark episodes again."
