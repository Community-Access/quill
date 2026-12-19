"""Check the site session and editable values across command boundaries."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from quill.core import publishing_clients as clients
from quill.core.wordpress import widget_types as wt
from quill.ui.wordpress_api_base import WordPressApiBase
from quill.ui.wordpress_route_base import WordPressRouteBase
from quill.ui.wordpress_workbench_site_check import WorkbenchSiteCheck
from quill.ui.wordpress_workbench_widgets import WorkbenchWidgetCommands


def test_editable_raw_wordpress_round_trip(monkeypatch):
    client = clients.WordPressPublishingClient()
    site = NS(account_identifier="tester", site_url="https://example.org")
    raw = " <!-- wp:paragraph --><p>[gallery]</p><!-- /wp:paragraph -->\n"
    request = Mock(
        return_value={
            "id": 1,
            "title": {"raw": "A -- B", "rendered": "A — B"},
            "content": {"raw": raw, "rendered": "Preview"},
        }
    )
    monkeypatch.setattr(clients, "_request_json", request)
    options = dict(content_kind="post", remote_id="1", timeout_seconds=2)
    ok, _, doc = client.load_remote_item(site, "sample", **options)
    assert ok
    client.update_remote_item(site, "sample", title=doc.title, body_html=doc.body, **options)
    assert request.call_args.kwargs["json_payload"] == {"title": "A -- B", "content": raw}


@pytest.mark.parametrize(
    "field",
    [
        '<input type="hidden" name="widget[x]" value="keep">',
        '<input type="radio" name="widget[x]" checked>',
        '<select name="x[]" multiple><option selected>a</option></select>',
    ],
)
def test_unsupported_widget_cannot_reset_its_settings(field, monkeypatch):
    from quill.ui import wordpress_block_dialogs

    monkeypatch.setattr(wordpress_block_dialogs, "ask_fields", lambda *a, **k: {})
    ui = WorkbenchWidgetCommands()
    ui.parent = ui.show_modal = None
    ui.say = Mock()
    assert ui._ask_widget_form("Edit", wt.Encoded(field + '<input name="title">', {}, "")) is None
    assert "WordPress" in ui.say.call_args.args[0]


def test_refresh_forgets_only_changed_site(monkeypatch):
    from quill.ui import wordpress_api_base as base

    class Commands(WordPressApiBase, WordPressRouteBase):
        pass

    commands = Commands()
    a, b = NS(id="a"), NS(id="b")
    monkeypatch.setattr(base.sf, "read_index", lambda api: api)
    monkeypatch.setattr(base.wp, "load_account", lambda api: api)
    commands.site_facts(a, "old")
    commands.route_facts(b, "unchanged")
    ui = WorkbenchSiteCheck()
    ui.commands = commands
    ui.profile = lambda site: a
    ui._contexts = {}
    ui.background = Mock()
    ui.site_changed("A")
    assert commands.route_facts(a, "new") == ("new", "new")
    assert commands.site_facts(b, "other") == ("unchanged", "unchanged")


@pytest.mark.parametrize(
    "body", ["<!-- wp:paragraph --><p>Draft</p><!-- /wp:paragraph -->", "[gallery ids='1,2']"]
)
def test_editing_preserves_blocks_and_shortcodes(body):
    from quill.core import publishing

    prepared = publishing.prepare_publishing_remote_content(body)
    assert prepared.authoring_surface == "html"
    assert prepared.text == body
