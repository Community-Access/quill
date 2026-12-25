"""Running the Site: Menus, Navigation blocks and Widgets."""

from __future__ import annotations

API = "/wp-json/wp/v2"

ADMIN = {
    "id": 1,
    "name": "Jeff",
    "roles": ["administrator"],
    "capabilities": {"edit_theme_options": True, "manage_options": True},
}
AUTHOR = {"id": 9, "name": "Ann", "roles": ["author"], "capabilities": {"edit_posts": True}}


def _item(iid, title, obj="page", object_id=0, parent=0, order=1, kind="post_type", url=""):
    return {
        "id": iid,
        "title": {"raw": title},
        "type": kind,
        "object": obj,
        "object_id": object_id,
        "url": url,
        "parent": parent,
        "menu_order": order,
    }


def _classic(wp_site, account=ADMIN, items=None, menus=None):
    wp_site.on("GET", f"{API}/users/me", account)
    wp_site.on(
        "GET",
        f"{API}/menu-locations",
        {
            "primary": {"name": "primary", "description": "Header", "menu": 3},
            "footer": {"name": "footer", "description": "Footer", "menu": 0},
        },
    )
    wp_site.on(
        "GET",
        f"{API}/menus",
        menus if menus is not None else [{"id": 3, "name": "Main", "locations": ["primary"]}],
    )
    wp_site.on(
        "GET",
        f"{API}/menu-items",
        items
        if items is not None
        else [
            _item(11, "Home", object_id=40, order=1),
            _item(12, "Sessions", object_id=41, order=2),
            _item(13, "Spring", object_id=42, parent=12, order=3),
        ],
    )
    wp_site.on("GET", f"{API}/navigation", [])
    wp_site.on(
        "GET",
        f"{API}/pages",
        [
            {"id": 40, "title": {"rendered": "Home"}},
            {"id": 41, "title": {"rendered": "Sessions"}},
            {"id": 44, "title": {"rendered": "Contact"}},
        ],
    )
    wp_site.on("GET", f"{API}/posts", [{"id": 70, "title": {"rendered": "Hello"}}])
    wp_site.on("GET", f"{API}/categories", [{"id": 1, "name": "News", "slug": "news"}])


def test_menus_window_reads_the_tree(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    wp.cmd_menus()
    window = wp_dialogs.window
    assert window["title"] == "Main, Community Radio"
    assert window["rows"] == [
        "Home, page, level 1, 1 of 2",
        "Sessions, page, level 1, 2 of 2",
        "Spring, page, level 2, 1 of 1",
    ]
    assert "Goes to: page 40" in window["details"](0)
    assert "Locatio&ns..." in [a.label for a in window["actions"]]


def test_menus_need_edit_theme_options(wp, wp_site, wp_dialogs):
    _classic(wp_site, account=AUTHOR)
    wp.cmd_menus()
    assert wp_dialogs.list_windows == []
    assert wp.host.announced == [
        "Your account on Community Radio is an Author, which cannot change menus."
    ]


def test_a_site_with_no_menus_says_so(wp, wp_site, wp_dialogs):
    _classic(wp_site, menus=[])
    wp.cmd_menus()
    assert "has no menus or Navigation blocks yet" in wp.host.announced[-1]


def test_add_page_from_the_publish_flow_picks_the_menu_then_adds(wp, wp_site, wp_dialogs):
    _classic(wp_site, menus=[{"id": 3, "name": "Main"}, {"id": 4, "name": "Footer"}])
    wp_site.on("POST", f"{API}/menu-items", {"id": 99})
    wp_dialogs.answer("ask_choice", 1)
    wp.cmd_menus(page_id=44)
    assert wp_dialogs.asked("ask_choice")[0]["title"] == "Add to Menu"
    body = wp_site.body(wp_site.sent("POST", f"{API}/menu-items")[0])
    assert body["menus"] == 4 and body["object_id"] == 44 and body["title"] == "Contact"
    assert body["type"] == "post_type" and body["object"] == "page"
    assert "Contact added to Footer on Community Radio, at the end." in wp.host.said
    assert wp_dialogs.window["title"] == "Footer, Community Radio"


def test_cancelling_the_menu_choice_adds_nothing(wp, wp_site, wp_dialogs):
    _classic(wp_site, menus=[{"id": 3, "name": "Main"}, {"id": 4, "name": "Footer"}])
    wp.cmd_menus(page_id=44)
    assert wp_site.sent("POST", f"{API}/menu-items") == []
    assert wp_dialogs.list_windows == []


def test_add_page_post_category_and_link(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    wp_site.on("POST", f"{API}/menu-items", {"id": 99})
    wp.cmd_menus()
    wp_dialogs.answer("ask_choice", 2)
    wp_dialogs.press("Add Page...", None)
    rows = wp_dialogs.window["rows"]
    assert rows[-1] == "Contact, page, level 1, 3 of 3"
    wp_dialogs.answer("ask_choice", 0)
    wp_dialogs.press("Add Post...", None)
    wp_dialogs.answer("ask_choice", 0)
    wp_dialogs.press("Add Category...", None)
    bodies = [wp_site.body(r) for r in wp_site.sent("POST", f"{API}/menu-items")]
    assert bodies[1]["object"] == "post"
    assert bodies[2]["type"] == "taxonomy" and bodies[2]["object"] == "category"
    wp_dialogs.answer("ask_text", "https://example.org/donate", "Donate")
    wp_dialogs.press("Add Link...", None)
    link = wp_site.body(wp_site.sent("POST", f"{API}/menu-items")[-1])
    assert link["type"] == "custom" and link["url"] == "https://example.org/donate"
    assert wp.host.announced[-1] == "Donate added to Main, at the end."


def test_a_link_with_no_name_is_refused(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    wp.cmd_menus()
    wp_dialogs.answer("ask_text", "https://example.org", "  ")
    assert wp_dialogs.press("Add Link...", None) is None
    assert "needs a name" in wp.host.announced[-1]


def test_rename_sends_the_title(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    wp_site.on("POST", f"{API}/menu-items/12", {"id": 12})
    wp.cmd_menus()
    wp_dialogs.answer("ask_text", "Our Sessions")
    wp_dialogs.press("Rename...", 1)
    rows = wp_dialogs.window["rows"]
    assert wp_site.body(wp_site.sent("POST", f"{API}/menu-items/12")[0]) == {
        "title": "Our Sessions"
    }
    assert rows[1].startswith("Our Sessions")


def test_move_in_and_out_renumber_only_what_changed(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    for iid in (11, 12, 13):
        wp_site.on("POST", f"{API}/menu-items/{iid}", {"id": iid})
    wp.cmd_menus()
    rows = wp_dialogs.press("Move In", 1)  # Sessions under Home
    assert rows[1] == "Sessions, page, level 2, 1 of 1"
    sent = [
        (r.full_url.rsplit("/", 1)[-1], wp_site.body(r))
        for r in wp_site.requests
        if r.get_method() == "POST"
    ]
    assert sent == [("12", {"parent": 11, "menu_order": 2})]
    assert wp.host.announced[-1] == "Sessions is now under Home."
    wp_dialogs.press("Move Out", 1)
    assert wp.host.announced[-1] == "Sessions moved out, after Home."


def test_a_move_that_cannot_happen_says_so(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    wp.cmd_menus()
    assert wp_dialogs.press("Move Up", 0) is None
    assert wp.host.announced[-1] == "Home cannot move that way."


def test_move_down_and_up(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    for iid in (11, 12, 13):
        wp_site.on("POST", f"{API}/menu-items/{iid}", {"id": iid})
    wp.cmd_menus()
    rows = wp_dialogs.press("Move Down", 0)
    assert rows[0].startswith("Sessions") and rows[2].startswith("Home")
    rows = wp_dialogs.press("Move Up", 2)
    assert rows[0].startswith("Home")


def test_remove_confirms_and_lifts_children(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    wp_site.on("DELETE", f"{API}/menu-items/12", {"deleted": True})
    wp_site.on("POST", f"{API}/menu-items/13", {"id": 13})
    wp.cmd_menus()
    assert wp_dialogs.press("Remove...", 1) is None
    assert wp_site.sent("DELETE", f"{API}/menu-items/12") == []
    wp_dialogs.answer("confirm", True)
    wp_dialogs.press("Remove...", 1)
    rows = wp_dialogs.window["rows"]
    assert "Its 1 item moves up into its place." in wp_dialogs.asked("confirm")[-1]["message"]
    assert rows == ["Home, page, level 1, 1 of 2", "Spring, page, level 1, 2 of 2"]
    assert wp_site.body(wp_site.sent("POST", f"{API}/menu-items/13")[0]) == {
        "parent": 0,
        "menu_order": 2,
    }


def test_locations_toggle(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    wp_site.on("POST", f"{API}/menus/3", {"id": 3})
    wp.cmd_menus()
    wp_dialogs.answer("ask_choice", 1)
    wp_dialogs.press("Locations...", None)
    assert wp_site.body(wp_site.sent("POST", f"{API}/menus/3")[0]) == {
        "locations": ["primary", "footer"]
    }
    assert wp.host.announced[-1] == "Main now shows in Footer."
    wp_dialogs.answer("ask_choice", 0)
    wp_dialogs.press("Locations...", None)
    assert wp_site.body(wp_site.sent("POST", f"{API}/menus/3")[1]) == {"locations": ["footer"]}


def test_check_menu_finds_dead_links_and_missing_names(wp, wp_site, wp_dialogs):
    _classic(
        wp_site,
        items=[_item(11, "Home", object_id=40), _item(12, "", object_id=41, order=2)],
    )
    wp.cmd_menus()
    wp_site.on(
        "GET", f"{API}/pages", [{"id": 40, "status": "publish"}, {"id": 41, "status": "draft"}]
    )
    wp_dialogs.press("Check Menu", None)
    text = wp_dialogs.reports[-1]["text"]
    assert "An item at level 1 has no name." in text
    assert "points to a draft page: a dead link." in text


def test_check_menu_with_no_problems_says_so(wp, wp_site, wp_dialogs):
    _classic(wp_site, items=[_item(11, "Home", object_id=40)])
    wp.cmd_menus()
    wp_site.on("GET", f"{API}/pages", [{"id": 40, "status": "publish"}])
    wp_dialogs.press("Check Menu", None)
    assert wp.host.announced[-1] == "Main: every item has a name and goes somewhere."


def test_navigation_block_is_edited_as_content(wp, wp_site, wp_dialogs):
    _classic(wp_site, menus=[])
    content = (
        '<!-- wp:navigation-link {"label":"Home","type":"page","id":40,"url":"/",'
        '"kind":"post-type"} /--><!-- wp:page-list /-->'
    )
    wp_site.on(
        "GET",
        f"{API}/navigation",
        [{"id": 77, "title": {"raw": "Header navigation"}, "content": {"raw": content}}],
    )
    wp_site.on("POST", f"{API}/navigation/77", {"id": 77})
    wp.cmd_menus()
    assert wp_dialogs.window["rows"][1].startswith("Page list block, level 1")
    assert "Locatio&ns..." not in [a.label for a in wp_dialogs.window["actions"]]
    wp_dialogs.answer("ask_text", "Start")
    wp_dialogs.press("Rename...", 0)
    saved = wp_site.body(wp_site.sent("POST", f"{API}/navigation/77")[0])["content"]
    assert '"label":"Start"' in saved and "<!-- wp:page-list /-->" in saved


def test_other_menu_switches_windows(wp, wp_site, wp_dialogs):
    _classic(wp_site, menus=[{"id": 3, "name": "Main"}, {"id": 4, "name": "Footer"}])
    wp_dialogs.answer("ask_choice", 0, 0)
    wp.cmd_menus()
    assert wp_dialogs.press("Other Menu...", None) is not None
    assert wp_dialogs.window["title"] == "Footer, Community Radio"


# --------------------------------------------------------------------------- #
# Widgets


def _widgets(wp_site, account=ADMIN, sidebars=None):
    wp_site.on("GET", f"{API}/users/me", account)
    wp_site.on(
        "GET",
        f"{API}/sidebars",
        sidebars
        if sidebars is not None
        else [
            {"id": "sidebar-1", "name": "Sidebar", "description": "", "widgets": ["block-2"]},
            {"id": "footer-1", "name": "Footer", "description": "Bottom", "widgets": ["search-1"]},
            {"id": "wp_inactive_widgets", "name": "Inactive", "widgets": []},
        ],
    )

    def widgets(_request, query):
        if query.get("sidebar") == ["sidebar-1"]:
            return [
                {
                    "id": "block-2",
                    "id_base": "block",
                    "sidebar": "sidebar-1",
                    "instance": {
                        "raw": {"content": "<!-- wp:paragraph --><p>Hi</p><!-- /wp:paragraph -->"}
                    },
                    "rendered": "<p>Hi</p>",
                }
            ]
        return [
            {
                "id": "search-1",
                "id_base": "search",
                "sidebar": "footer-1",
                "rendered": "<form>Search</form>",
            }
        ]

    wp_site.on("GET", f"{API}/widgets", widgets)


def test_widgets_list_by_area(wp, wp_site, wp_dialogs):
    _widgets(wp_site)
    wp.cmd_widgets()
    assert wp_dialogs.window["rows"] == [
        "Sidebar: Paragraph block: Hi, 1 of 1",
        "Footer: Search widget: Search, 1 of 1",
    ]


def test_a_block_theme_has_no_widget_areas(wp, wp_site, wp_dialogs):
    _widgets(wp_site, sidebars=[])
    wp.cmd_widgets()
    assert "has no widget areas" in wp.host.announced[-1]


def test_widgets_need_edit_theme_options(wp, wp_site, wp_dialogs):
    _widgets(wp_site, account=AUTHOR)
    wp.cmd_widgets()
    assert wp.host.announced == [
        "Your account on Community Radio is an Author, which cannot change widgets."
    ]


def test_add_edit_move_and_remove_widgets(wp, wp_site, wp_dialogs):
    _widgets(wp_site)
    wp_site.on(
        "POST", f"{API}/widgets", {"id": "block-9", "id_base": "block", "sidebar": "footer-1"}
    )
    wp_site.on("POST", f"{API}/widgets/block-2", {"id": "block-2", "id_base": "block"})
    wp_site.on("DELETE", f"{API}/widgets/search-1", {"deleted": True})
    wp.cmd_widgets()
    wp_dialogs.answer("ask_choice", 1).answer("ask_text", "Listen live")
    wp_dialogs.press("Add Text...", None)
    added = wp_site.body(wp_site.sent("POST", f"{API}/widgets")[0])
    assert added["sidebar"] == "footer-1" and "Listen live" in added["instance"]["raw"]["content"]
    assert wp.host.announced[-1] == "Text widget added to Footer on Community Radio."
    # a classic widget's settings stay in the dashboard
    assert wp_dialogs.press("Edit...", 1) is None
    assert "classic widget" in wp.host.announced[-1]
    wp_dialogs.answer("ask_text", "<!-- wp:paragraph --><p>Hello</p><!-- /wp:paragraph -->")
    wp_dialogs.press("Edit...", 0)
    edited = wp_site.body(wp_site.sent("POST", f"{API}/widgets/block-2")[0])
    assert "Hello" in edited["instance"]["raw"]["content"]
    wp_dialogs.press("Move to Area...", 0)
    rows = wp_dialogs.window["rows"]  # redrawn once the site confirmed (#4698 row 10)
    assert wp_site.body(wp_site.sent("POST", f"{API}/widgets/block-2")[1]) == {
        "sidebar": "footer-1"
    }
    assert rows[0].startswith("Footer: ")
    wp_dialogs.answer("confirm", True)
    wp_dialogs.press("Remove...", 1)
    assert len(wp_site.sent("DELETE", f"{API}/widgets/search-1")) == 1
    wp_dialogs.press("Open in Dashboard", None)
    assert wp.host.browsed == ["https://radio.example/wp-admin/widgets.php"]


def test_undo_puts_a_move_and_a_rename_back_and_the_workbench_hears_each(wp, wp_site, wp_dialogs):
    """Item 20: the Menus window has Undo, and the Workbench gets each change as a step."""
    _classic(wp_site)
    for iid in (11, 12, 13):
        wp_site.on("POST", f"{API}/menu-items/{iid}", {"id": iid})
    steps: list[tuple[str, object]] = []
    wp.cmd_menus(menu_id=3, record=lambda said, undo: steps.append((said, undo)))
    rows = wp_dialogs.press("Move Down", 0)
    assert rows[0].startswith("Sessions")
    wp_dialogs.answer("ask_text", "Our Sessions")
    wp_dialogs.press("Rename...", 0)
    assert [said for said, _undo in steps] == [
        "Home moved down, 2 of 2.",
        "Renamed Sessions to Our Sessions in Main.",
    ]
    assert all(callable(undo) for _said, undo in steps)
    wp_dialogs.press("Undo", None)
    rows = wp_dialogs.window["rows"]
    assert wp.host.announced[-1] == "Our Sessions is called Sessions again in Main."
    assert rows[0].startswith("Sessions,")
    wp_dialogs.press("Undo", None)
    rows = wp_dialogs.window["rows"]
    assert rows[0].startswith("Home")  # the move, put back
    wp_dialogs.press("Undo", None)
    assert wp.host.announced[-1] == "Nothing to undo in this window."


# -- #4702 C110 and #4709 row 18: the Menus window follows the site ----------------------


def test_a_refused_rename_move_or_remove_puts_the_menu_back(wp, wp_site, wp_dialogs):
    """Nothing answers the writes: each change is refused, and none is kept or undoable."""
    _classic(wp_site)
    steps: list[tuple[str, object]] = []
    wp.cmd_menus(menu_id=3, record=lambda said, undo: steps.append((said, undo)))
    before = list(wp_dialogs.window["rows"])
    wp_dialogs.answer("ask_text", "Our Sessions")
    assert wp_dialogs.press("Rename...", 1) is None
    assert wp_dialogs.window["rows"] == before
    wp_dialogs.press("Move Down", 0)
    assert wp_dialogs.window["rows"] == before  # put back when the save was refused
    assert "is shown as it was before" in wp.host.announced[-1]
    wp_dialogs.answer("confirm", True)
    assert wp_dialogs.press("Remove...", 1) is None
    assert wp_dialogs.window["rows"] == before
    assert steps == []  # nothing happened, so there is nothing to undo
    wp_dialogs.press("Undo", None)
    assert wp.host.announced[-1] == "Nothing to undo in this window."


def test_a_refused_undo_keeps_the_step_so_it_can_be_tried_again(wp, wp_site, wp_dialogs):
    from urllib.error import HTTPError

    _classic(wp_site)
    wp_site.on("POST", f"{API}/menu-items/12", {"id": 12})
    wp.cmd_menus(menu_id=3)
    wp_dialogs.answer("ask_text", "Our Sessions")
    wp_dialogs.press("Rename...", 1)
    assert wp_dialogs.window["rows"][1].startswith("Our Sessions")
    wp_site.on("POST", f"{API}/menu-items/12", HTTPError("u", 500, "no", {}, None))
    assert wp_dialogs.press("Undo", None) is None
    assert "Nothing was undone; Undo is still there to try again." in wp.host.announced[-1]
    wp_site.on("POST", f"{API}/menu-items/12", {"id": 12})
    wp_dialogs.press("Undo", None)
    assert wp.host.announced[-1] == "Our Sessions is called Sessions again in Main."
    assert wp_dialogs.window["rows"][1].startswith("Sessions")
    wp_dialogs.press("Undo", None)
    assert wp.host.announced[-1] == "Nothing to undo in this window."


def test_undo_runs_off_the_ui_thread(wp, wp_site, wp_dialogs):
    _classic(wp_site)
    wp_site.on("POST", f"{API}/menu-items/12", {"id": 12})
    wp.cmd_menus(menu_id=3)
    wp_dialogs.answer("ask_text", "Our Sessions")
    wp_dialogs.press("Rename...", 1)
    wp.host.tasks.clear()
    wp_dialogs.press("Undo", None)
    assert wp.host.tasks == ["WordPress: undoing a menu change"]


# -- #4712 row 7: the worker never changes the tree the window shows ----------------------


def _held_tasks(wp, monkeypatch) -> list[tuple]:
    """Catch each task instead of running it, as a worker still at work would be."""
    held: list[tuple] = []
    monkeypatch.setattr(
        wp.host,
        "run_task",
        lambda name, work, done, failed: held.append((name, work, done, failed)),
    )
    return held


def test_an_added_item_joins_the_list_only_when_the_site_has_it(
    wp, wp_site, wp_dialogs, monkeypatch
):
    _classic(wp_site)
    wp_site.on("POST", f"{API}/menu-items", {"id": 99})
    wp.cmd_menus()
    before = list(wp_dialogs.window["rows"])
    held = _held_tasks(wp, monkeypatch)
    wp_dialogs.answer("ask_choice", 2)
    wp_dialogs.press("Add Page...", None)
    [(name, work, done, _failed)] = held
    assert name == "WordPress: adding to Main"
    assert wp_dialogs.window["rows"] == before
    result = work()  # the worker's whole part: it sends, and touches nothing shown
    assert wp_site.sent("POST", f"{API}/menu-items")
    assert wp_dialogs.window["rows"] == before
    assert wp_dialogs.window["details"](len(before) - 1).startswith("Name: Spring")
    done(result)  # back on the UI thread
    assert wp_dialogs.window["rows"][-1] == "Contact, page, level 1, 3 of 3"
    assert wp.host.announced[-1] == "Contact added to Main, at the end."


def test_a_removed_item_leaves_the_list_only_when_the_site_has_let_it_go(
    wp, wp_site, wp_dialogs, monkeypatch
):
    _classic(wp_site)
    wp_site.on("DELETE", f"{API}/menu-items/12", {"deleted": True})
    wp_site.on("POST", f"{API}/menu-items/13", {"id": 13})
    steps: list[tuple[str, object]] = []
    wp.cmd_menus(menu_id=3, record=lambda said, undo: steps.append((said, undo)))
    before = list(wp_dialogs.window["rows"])
    held = _held_tasks(wp, monkeypatch)
    wp_dialogs.answer("confirm", True)
    wp_dialogs.press("Remove...", 1)
    [(_name, work, done, _failed)] = held
    result = work()
    assert wp_site.sent("DELETE", f"{API}/menu-items/12")
    assert wp_dialogs.window["rows"] == before and steps == []
    done(result)
    assert wp_dialogs.window["rows"] == [
        "Home, page, level 1, 1 of 2",
        "Spring, page, level 1, 2 of 2",
    ]
    assert [said for said, _undo in steps] == ["Removed Sessions from Main."]


def test_after_a_removal_the_shown_tree_knows_where_the_site_has_each_item() -> None:
    from quill.core.wordpress import navigation as nav
    from quill.ui.wordpress_menu_twin import took_remove, twin

    class Api:
        def __init__(self) -> None:
            self.sent: list[tuple[str, str]] = []

        def post(self, route: str, _body: object, **_k: object) -> dict:
            self.sent.append(("POST", route))
            return {}

        def delete(self, route: str, **_k: object) -> dict:
            self.sent.append(("DELETE", route))
            return {}

    spring = nav.MenuNode("Spring", "page", 42, item_id=13, loaded_parent=12, loaded_order=3)
    sessions = nav.MenuNode("Sessions", "page", 41, item_id=12, children=[spring], loaded_order=2)
    home = nav.MenuNode("Home", "page", 40, item_id=11, loaded_order=1)
    menu = nav.Menu(3, "Main", "classic", nodes=[home, sessions])
    trial, gone = twin(menu, sessions)
    assert gone is not None and gone is not sessions
    api = Api()
    nav.remove_item(api, trial, gone)  # the worker's part
    assert menu.nodes == [home, sessions] and sessions.children == [spring]  # untouched
    took_remove(menu, sessions, trial)  # the UI thread's part
    assert menu.nodes == [home, spring]
    assert (spring.loaded_parent, spring.loaded_order) == (0, 2)
    again = Api()
    assert nav.save_menu(again, menu) == 0 and again.sent == []  # nothing is sent twice


def test_a_refused_add_or_remove_leaves_the_list_as_the_site_has_it(
    wp, wp_site, wp_dialogs, monkeypatch
):
    _classic(wp_site)  # nothing answers the writes
    wp.cmd_menus()
    before = list(wp_dialogs.window["rows"])
    held = _held_tasks(wp, monkeypatch)
    wp_dialogs.answer("ask_choice", 2)
    wp_dialogs.press("Add Page...", None)
    wp_dialogs.answer("confirm", True)
    wp_dialogs.press("Remove...", 1)
    for _name, work, _done, failed in held:
        try:
            work()
        except Exception as exc:  # noqa: BLE001 - the host hands every failure back
            assert wp_dialogs.window["rows"] == before  # not changed by the failed worker
            failed(exc)
        else:
            raise AssertionError("the site refuses every write in this test")
    assert wp_dialogs.window["rows"] == before
    assert "is shown as it was before" in wp.host.announced[-1]
