"""Exercise delayed site results and real page boundaries without account writes."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from quill.core.forms import qaf_site as forms
from quill.core.wordpress import site_fixes as sf
from quill.core.wordpress import site_library as lib
from quill.core.wordpress import workbench_parity as parity
from quill.core.wordpress import workbench_watches as watches
from quill.core.wordpress.api import WordPressApi, WordPressApiError
from quill.ui import wordpress_dialogs as dlg
from quill.ui.forms_responses_commands import FormsResponsesCommands
from quill.ui.wordpress_design_commands import WordPressDesignCommands
from quill.ui.wordpress_site_check_commands import WordPressSiteCheckCommands
from quill.ui.wordpress_workbench_shop_bulk import WorkbenchShopBulkCommands, bulk

SITE = NS(id="s", name="Shop")


class Pages:
    iter_collection = WordPressApi.iter_collection

    def request(self, method, route, *, params):
        if route.endswith("/users"):
            assert params["who"] == "authors"
        start = (params["page"] - 1) * 100 + 1
        return NS(
            payload=[{"id": i, "name": f"Choice {i}"} for i in range(start, min(start + 100, 102))],
            total_pages=2,
        )

    def get(self, route, **params):
        return self.request("GET", route, params=dict(params, page=1)).payload


def test_authors_include_page_two():
    assert parity.author_choices(Pages())[-1] == "Choice 101 (101)"


@pytest.mark.parametrize("change", ["add_category", "remove_category"])
def test_product_categories_include_page_two(change):
    ui = WorkbenchShopBulkCommands()
    ui.selected_rows = lambda: [NS(kind="shop_product", site="s")]
    ui._may_change = lambda _: True
    ui.ctx = lambda _: NS(api=Pages())
    ui.background = lambda _, work, done: done(work())
    ui._pl_choose = Mock(side_effect=[list(bulk.BULK_CHANGES).index(change), 100])
    ui._bulk_send = Mock()
    ui.do_bulk_edit_products(None, None)
    assert ui._bulk_send.call_args.args[-1] == {"category": (101, "Choice 101")}


def test_future_round_recovers_after_clock_change():
    assert watches.due(watches.WatchState(last_round=5000), 30, now=lambda: 100)


def test_watches_see_older_items():
    assert watches.waiting_comments(Pages()) == list(range(1, 102))
    assert watches._ids(Pages(), "wp/v2/posts", {"status": "future"})[-1] == 101


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setattr(dlg, "confirm", lambda *a, **k: True)
    window = Mock()
    window.selected.return_value = 1

    def show(*a, **kw):
        kw.get("window_holder", {})["window"] = window
        window.actions = {a.run.__name__: a.run for a in kw["actions"]}
        return window

    monkeypatch.setattr(dlg, "show_list_window", show)
    host = Mock()
    pending = []

    def queue(_, work, done):
        pending.append((work, done))

    def finish():
        work, done = pending.pop(0)
        try:
            result = work()
        except WordPressApiError as exc:
            host.announce(exc.plain)
        else:
            done(result)

    return NS(host=host, window=window, queue=queue, finish=finish, api=Mock())


def test_delete_marked_responses_keeps_refused_rows(site, monkeypatch):
    monkeypatch.setattr(forms, "_ns", lambda _: "qaf/v1")
    ui = NS(host=site.host, site_work=site.queue, published=Mock())
    rows = [forms.Response(i, 1) for i in (5, 6)]
    site.api.delete.side_effect = [{"trashed": True}, WordPressApiError("Retry.")]
    FormsResponsesCommands._show_responses(ui, SITE, site.api, forms.SiteForm(1, "Survey"), rows)
    actions = site.window.actions
    actions["mark"](0)
    actions["mark"](1)
    assert actions["delete"](0) is None
    assert len(rows) == 2
    site.finish()
    assert [r.id for r in rows] == [6]
    assert site.window.set_rows.call_args.args[0][0].startswith("Marked")
    assert "1 response" in site.host.announce.call_args.args[0]


@pytest.mark.parametrize("action", ["font", "delete", "unsync"])
def test_design_refusal_then_retry(site, action):
    ui = WordPressDesignCommands()
    ui.host = site.host
    ui.background = site.queue
    if action == "font":
        ui._show_fonts(SITE, site.api, [lib.Font(i, str(i), "", "", 1) for i in (1, 2)])
    else:
        ui._show_patterns(SITE, site.api, [lib.Pattern(i, str(i), True, "") for i in (1, 2)], {})
    run = site.window.actions["delete" if action == "font" else action]
    op = site.api.post if action == "unsync" else site.api.delete
    op.side_effect = [
        WordPressApiError("Try again."),
        {"deleted": True, "wp_pattern_sync_status": "unsynced"},
    ]
    assert run(1) is None
    site.finish()
    site.window.set_rows.assert_not_called()
    site.host.announce.assert_called_once_with("Try again.")
    assert run(1) is None
    site.finish()
    assert site.host.announce.call_count == 2
    rows = site.window.set_rows.call_args.args[0]
    assert ("not synced" in rows[1]) if action == "unsync" else len(rows) == 1
    assert site.window.set_rows.call_args.kwargs["keep"] == 1


def test_partial_undo_retries_only_remaining_pages(site, monkeypatch, tmp_path):
    store = sf.FixRecordStore(tmp_path)
    fix = sf.SiteFix(
        "f", "s", "", "Change", [sf.FixedItem("page", i, "", "old", "stamp") for i in (1, 2, 3)]
    )
    store.add(fix)
    ui = NS(host=site.host, api=lambda _: site.api, background=site.queue, _fix_store=lambda: store)
    monkeypatch.setattr(
        sf,
        "fetch_items",
        lambda *a, **kw: [
            NS(kind="page", item_id=i, modified_gmt="new" if i == 3 else "stamp")
            for i in kw["ids"]["page"]
        ],
    )
    ok = {"status": 200, "body": {"modified_gmt": "after"}}
    site.api.batch.side_effect = [[ok, {"status": 403}], [ok]]
    for expected in ([1, 2], [2]):
        current = store.load("s")[0]
        assert not current.undone
        WordPressSiteCheckCommands._undo(ui, SITE, current)
        site.finish()
        site.finish()
        assert [int(r["path"].split("/")[-1]) for r in site.api.batch.call_args.args[0]] == expected
        if len(expected) == 2:
            assert [i.item_id for i in store.load("s")[0].items] == [2]
    assert store.load("s")[0].undone


def test_unsync_stops_when_a_page_is_refused(site):
    site.api.batch.return_value = [{"status": 403}]
    with pytest.raises(WordPressApiError):
        lib.unsync_pattern(
            site.api,
            lib.Pattern(1, "P", True, "text"),
            [NS(kind="page", id=2, content='<!-- wp:block {"ref":1} /-->')],
        )
    site.api.post.assert_not_called()


def test_gravity_undo_keeps_numeric_delete_count(site, monkeypatch):
    monkeypatch.setattr(forms, "_ns", lambda _: "qaf/v1")
    site.api.delete.return_value = {}
    assert forms.delete_responses(site.api, [300]) == 1
    site.api.delete.assert_called_once_with("qaf/v1/entries/300")
