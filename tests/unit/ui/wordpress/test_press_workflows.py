"""The standalone QuillPress connection, queue and site command entry points."""

from quill.core.wordpress import sites
from quill.ui import wordpress_dialogs as dlg

API = "/wp-json/wp/v2"


def test_press_enter_on_an_address_uses_browser_without_saving(wp, wp_dialogs, monkeypatch):
    wp.host.press_workflows = True
    visits = []
    monkeypatch.setattr(
        type(wp.connect_flow), "_browser", lambda _, answer: visits.append(answer.site_url)
    )
    wp_dialogs.answer("ask_connect", dlg.ConnectAnswer("self_hosted", "radio.example", ""))
    wp.cmd_connect()
    assert visits == ["https://radio.example"]


def test_admin_address_stops_before_connecting(wp, wp_dialogs):
    wp.host.press_workflows = True
    wp_dialogs.answer(
        "ask_connect", dlg.ConnectAnswer("self_hosted", "radio.example/wp-admin/", "")
    )
    wp.cmd_connect()
    assert "site address" in wp_dialogs.asked("ask_connect")[-1]["error"]
    assert not wp.host.tasks


def test_replacing_a_password_preserves_site_preferences(wp, wp_dialogs, wp_site, monkeypatch):
    wp.host.press_workflows = True
    saved = []
    monkeypatch.setattr(sites, "save_secret", lambda key, _: saved.append(key))
    wp_dialogs.answer("ask_paste_password", "fixture")
    wp_site.on(
        "GET",
        f"{API}/users/me",
        {
            "id": 7,
            "roles": ["editor"],
            "capabilities": {"publish_posts": True, "upload_files": True},
        },
    )
    wp_site.on("GET", "/wp-json/", {"name": "Radio"})
    wp.connect_flow.replace_password(wp.profile)
    assert saved == ["radio"]
    assert not wp.sites().get("radio").announce_waiting_comments
    assert "publish posts" in wp.host.announced[-1]
    assert "upload" in wp.host.announced[-1]


def test_command_rows_reach_all_three_existing_tools(wp, wp_dialogs):
    from quill.ui.wordpress_press_workflows import workflow_commands

    rows = {key: handler for key, _, handler in workflow_commands(wp)}
    rows["wordpress.open_local_draft"]()
    assert "no local" in wp.host.announced[-1]
    rows["wordpress.site_find_replace"]()
    assert wp_dialogs.asked("ask_text")
    rows["wordpress.undo_site_fix"]()
    assert "no site fixes" in wp.host.announced[-1]


def test_home_shows_queue_and_refreshes_when_it_clears(wp):
    from quill.ui.wordpress_press_workflows import start_home, waiting_rows

    observed = []
    wp.host.press_refresh_waiting = lambda: observed.append(waiting_rows(wp))
    wp.offline_queue().add(key="missing", site_id="radio", title="Hours", publish=False)
    start_home(wp)
    assert observed[-1] == ["Hours, draft, Community Radio"]
    wp.retry_queue()
    assert observed[-1] == []


def test_home_with_no_connection_offers_connect_first(wp, wp_dialogs):
    from quill.ui.wordpress_press_workflows import start_home

    wp.save_sites(sites.SiteStore())
    wp.host.press_refresh_waiting = lambda: None
    start_home(wp)
    assert len(wp_dialogs.asked("ask_connect")) == 1


def test_waiting_conflict_compares_its_own_document(wp, wp_site, wp_dialogs):
    from quill.core.wordpress import local as lc

    copy = lc.WorkingCopy(
        site_id="radio",
        kind="page",
        local_id="copy",
        remote_id=41,
        title="Hours",
        text="Mine",
        text_format="html",
        status="publish",
        base_modified_gmt="2026-11-01T01:00:00",
    )
    wp.host.open_path(wp.local.write_document(copy))
    wp.host.press_workflows = True
    wp.queue_send(copy, wp.profile, True, "")
    wp_site.on("GET", f"{API}/users/me", {"id": 7})
    wp_site.on(
        "GET",
        f"{API}/pages/41",
        {"id": 41, "modified_gmt": "2026-11-02T01:00:00", "content": {"raw": "Theirs"}},
    )
    wp.retry_queue()
    assert not wp_site.sent("POST", f"{API}/pages/41")
    assert "Theirs" in wp_dialogs.reports[-1]["text"]
    assert "Mine" in wp_dialogs.reports[-1]["text"]


def test_lost_update_is_checked_before_offline_retry(wp, wp_site):
    from quill.core.wordpress import local as lc

    copy = lc.WorkingCopy(
        site_id="radio",
        kind="page",
        local_id="copy",
        remote_id=41,
        title="Hours",
        text="Mine",
        text_format="html",
        status="publish",
        base_modified_gmt="2026-11-01T01:00:00",
    )
    wp.host.open_path(wp.local.write_document(copy))
    wp.host.press_workflows = True
    wp.queue_send(copy, wp.profile, True, "2026-11-02T00:00:00")
    wp_site.on("GET", f"{API}/users/me", {"id": 7})
    wp_site.on(
        "GET",
        f"{API}/pages/41",
        {
            "id": 41,
            "title": {"raw": "Hours"},
            "status": "publish",
            "modified_gmt": "2026-11-02T00:01:00",
            "content": {"raw": "Mine"},
        },
    )
    wp.retry_queue()
    assert not wp_site.sent("POST", f"{API}/pages/41")
    assert "Back online" in wp.host.announced[-1]
