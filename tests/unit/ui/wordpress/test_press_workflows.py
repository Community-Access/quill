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


def test_retry_keeps_confirmed_progress_and_checks_an_uncertain_middle_send(
    wp, wp_site, monkeypatch
):
    from quill.core.wordpress import local as lc
    from quill.core.wordpress import site

    sent = []
    for title in ("First", "Second", "Third"):
        copy = lc.WorkingCopy("radio", "page", title, title=title, text=title, text_format="html")
        wp.local.write_document(copy)
        wp.queue_send(copy, wp.profile, False, "")

    def send(api, copy, publish):
        sent.append(copy.title)
        if copy.title == "Second":
            raise RuntimeError("response interrupted")
        return "saved", site.Item(
            1 if copy.title == "First" else 3, "page", copy.title, copy.text, "draft"
        )

    monkeypatch.setattr(wp, "send_work", send)
    wp.host.announced.clear()
    wp.retry_queue()
    assert sent == ["First", "Second"]
    remaining = wp.offline_queue().entries()
    assert [e.title for e in remaining] == ["Second", "Third"]
    assert remaining[0].since_gmt and not remaining[1].since_gmt
    assert any("1 draft sent" in msg for msg in wp.host.announced)
    assert any("Second" in msg and "waiting" in msg for msg in wp.host.announced)
    assert not wp._watch().retrying

    wp_site.on("GET", f"{API}/pages", {"unexpected": True})
    wp.retry_queue()
    assert sent == ["First", "Second"]
    assert wp.offline_queue().entries() == remaining
    wp_site.routes.clear()
    wp_site.on(
        "GET",
        f"{API}/pages",
        [
            {
                "id": 2,
                "status": "draft",
                "modified_gmt": remaining[0].since_gmt,
                "title": {"raw": "Second"},
                "content": {"raw": "Second"},
            }
        ],
    )
    wp.retry_queue()
    assert sent == ["First", "Second", "Third"]
    assert not wp.offline_queue().entries()
    assert wp.local.find("radio", "page", 2).title == "Second"


def _index(authorization: str) -> dict:
    return {
        "name": "Radio",
        "namespaces": ["wp/v2"],
        "authentication": {
            "application-passwords": {"endpoints": {"authorization": authorization}}
        },
    }


def test_authorize_application_refuses_a_sign_in_address_that_is_not_the_sites(
    wp, wp_dialogs, wp_site
):
    """#4702 C109: nothing opens in the browser, and the Connect window says why."""
    wp_site.on("GET", "/wp-json/", _index("https://evil.example/wp-admin/authorize.php"))
    answer = dlg.ConnectAnswer("self_hosted", "https://radio.example", "", use_browser=True)
    wp.connect_flow._browser(answer)
    assert wp.host.browsed == []
    assert "not the site's own" in wp_dialogs.asked("ask_connect")[-1]["error"]


def test_authorize_application_opens_the_sites_own_screen(wp, wp_dialogs, wp_site, monkeypatch):
    from quill.core.wordpress import signin

    monkeypatch.setattr(signin, "supports_loopback_success_url", lambda _version: False)
    wp_site.on(
        "GET", "/wp-json/", _index("https://radio.example/wp-admin/authorize-application.php")
    )
    answer = dlg.ConnectAnswer("self_hosted", "https://radio.example", "", use_browser=True)
    wp.connect_flow._browser(answer)
    assert len(wp.host.browsed) == 1
    assert wp.host.browsed[0].startswith(
        "https://radio.example/wp-admin/authorize-application.php?"
    )
