"""Exercise Ctrl+O's commands against a recording site."""

from urllib.parse import parse_qs, urlsplit

from quill.core.wordpress import local
from quill.core.wordpress.site import ItemSummary

API = "/wp-json/wp/v2/pages"
ROW = ItemSummary(41, "page", "Hours", "draft", "2026-01-01T00:00:00", "")


def test_reopening_current_page_keeps_unsaved_text(wp):
    copy = local.WorkingCopy(
        site_id="radio", kind="page", local_id="x", remote_id=41, title="Hours", text="saved"
    )
    wp.host.open_path(wp.local.write_document(copy))
    focused = []
    wp.host.focus_editor = lambda: focused.append(True)
    wp.host.text = "unsaved"
    wp.open_item(wp.profile, "page", 41)
    assert wp.host.text == "unsaved"
    assert focused == [True]


def test_open_uses_one_list_and_server_search(wp, wp_site, monkeypatch):
    from quill.ui import wordpress_press_open as press

    seen = []

    def show(commands, profile, api, kinds):
        seen.append(press.load_page(api, "page", "draft", "garden", 2))

    monkeypatch.setattr(press, "show", show)
    wp.host.press_open = True
    wp_site.on(
        "GET",
        API,
        [
            {
                "id": 41,
                "type": "page",
                "title": {"rendered": "Hours"},
                "status": "draft",
                "modified_gmt": ROW.modified_gmt,
            }
        ],
    )
    wp.cmd_open()
    assert seen[0][0] == [ROW]
    query = parse_qs(urlsplit(wp_site.sent("GET", API)[0].full_url).query)
    assert query["status"] == ["draft"] and query["page"] == ["2"] and query["search"] == ["garden"]


def test_delete_requires_confirmation_and_never_forces(wp, wp_site, wp_dialogs):
    from quill.ui import wordpress_press_open as press

    route = API + "/41"
    wp_site.on("DELETE", route, {"id": 41, "status": "draft"})
    changes = []
    for allowed in (False, True):
        wp_dialogs.answer("confirm", allowed)
        press.change(wp, wp.profile, wp.api(wp.profile), ROW, False, changes.append)
    assert changes == [False, False]
    assert len(wp_site.sent("DELETE", route)) == 1
    assert "force" not in wp_site.sent("DELETE", route)[0].full_url
    prompt = wp_dialogs.asked("confirm")[0]["message"]
    assert "Hours" in prompt and "Community Radio" in prompt
    assert "check" in wp.host.announced[-1].lower()


def test_restore_only_from_trash_and_only_on_confirmation(wp, wp_site, wp_dialogs):
    from dataclasses import replace

    from quill.ui import wordpress_press_open as press

    changes = []
    route = API + "/41"
    wp_site.on("POST", route, {"id": 41, "status": "draft"})
    press.change(wp, wp.profile, wp.api(wp.profile), ROW, True, changes.append)
    wp_dialogs.answer("confirm", True)
    press.change(
        wp, wp.profile, wp.api(wp.profile), replace(ROW, status="trash"), True, changes.append
    )
    assert changes == [False, True]
    assert wp.host.announced[-1] == "Restored as a draft."
    assert len(wp_site.sent("POST", route)) == 1


def test_a_late_page_cannot_replace_a_new_filter(wp):
    from types import SimpleNamespace

    from quill.ui.wordpress_press_open import OpenDialog

    seen = []
    callbacks = []
    wp.host.run_task = lambda _name, _work, done, _failed: callbacks.append(done)
    choice = SimpleNamespace(GetSelection=lambda: 0)
    view = SimpleNamespace(
        closed=False,
        busy=False,
        generation=0,
        kind=choice,
        status=choice,
        kinds=[("page", "Pages")],
        statuses=[("draft", "Drafts")],
        query="",
        commands=wp,
        update_actions=lambda: None,
        items=SimpleNamespace(
            Clear=lambda: None, Set=seen.append, SetSelection=lambda _i: None, SetFocus=lambda: None
        ),
    )
    OpenDialog.load(view, 1)
    view.query = "Hours"
    OpenDialog.load(view, 1)
    callbacks[1](([ROW], False))
    callbacks[0](([], False))
    assert seen == [[ROW.spoken()]]
    assert view.rows == [ROW]
