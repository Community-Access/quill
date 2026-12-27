"""Signing in keeps the token and no password; Micropub is a registry provider."""

from __future__ import annotations

import json
import threading

import pytest

import quill.core.publishing as publishing
from quill.core.micropub import account, api
from quill.core.micropub.provider import place_key, split_place
from quill.core.publishing_bundled import bootstrap_bundled_publishing_providers
from quill.core.publishing_clients import publishing_provider_client
from quill.core.publishing_providers import (
    AUTH_METHOD_ACCESS_TOKEN,
    AUTH_METHOD_BROWSER_SESSION,
    MICROPUB_PROVIDER_ID,
    provider_supports_operation,
    publishing_provider_definition,
)
from quill.core.publishing_validation import validate_registered_publishing_provider_clients
from quill.stability.redaction import redact_text_for_bundle
from tests.unit.core.micropub.conftest import TOKEN


def _everything_saved() -> str:
    folder = publishing.publishing_connections_path().parent
    return "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in folder.rglob("*")
        if path.is_file()
    )


def test_a_pasted_token_is_kept_in_the_secret_store_only(fake_site, secret_store) -> None:
    session = account.sign_in_with_token(fake_site.url, f"  {TOKEN}  ")
    assert session.token == TOKEN
    assert secret_store == {session.profile.id: TOKEN}
    assert TOKEN not in _everything_saved()
    row = json.loads(publishing.publishing_connections_path().read_text(encoding="utf-8"))[
        "connections"
    ][0]
    assert row["provider_id"] == MICROPUB_PROVIDER_ID
    assert row["site_url"] == fake_site.url + "/micropub"  # the endpoint
    assert row["account_identifier"] == fake_site.url  # the site, which is the account
    assert row["auth_method"] == AUTH_METHOD_ACCESS_TOKEN
    assert row["content_format"] == "html"
    assert "password" not in json.dumps(row).lower()


def test_the_token_is_scrubbed_from_logs(fake_site, secret_store) -> None:
    account.sign_in_with_token(fake_site.url, TOKEN)
    assert redact_text_for_bundle(f"sent {TOKEN}\nan ordinary line") == "an ordinary line"


def test_a_refused_token_saves_nothing(fake_site, secret_store) -> None:
    with pytest.raises(api.MicropubError, match="did not accept that token. Check it"):
        account.sign_in_with_token(fake_site.url, "wrong")
    assert secret_store == {} and account.saved_account() is None


def test_an_empty_token_is_named(secret_store) -> None:
    with pytest.raises(api.MicropubError, match="Paste your app token"):
        account.sign_in_with_token("example.com", "  ")


def test_micro_blog_posts_markdown(secret_store, monkeypatch) -> None:
    monkeypatch.setattr(api, "get_config", lambda *_a, **_k: None)
    session = account.sign_in_with_token("micro.blog", TOKEN)
    assert session.endpoint == api.MICRO_BLOG_ENDPOINT
    assert session.profile.content_format == "markdown"
    assert session.host == "micro.blog"


def test_sign_out_forgets_the_token_and_keeps_the_site(fake_site, secret_store) -> None:
    session = account.sign_in_with_token(fake_site.url, TOKEN)
    account.remember_destination(session.profile, place_key(False, "https://work.example/"))
    account.sign_out(session)
    assert secret_store == {} and account.saved_session() is None
    kept = account.saved_account()
    assert kept.account_identifier == fake_site.url
    again = account.sign_in_with_token(fake_site.url, TOKEN)
    assert again.profile.id == session.profile.id
    assert split_place(again.profile.destination) == (False, "https://work.example/")


class _Listener:
    """The loopback listener, minus the socket: answers with a prepared redirect."""

    made: list[_Listener] = []

    def __init__(self, path: str, *, timeout: float) -> None:
        self.path = path
        self.cancelled = False
        self.answer: str | None = None
        _Listener.made.append(self)

    def start(self) -> str:
        return f"http://127.0.0.1:4321{self.path}"

    def wait(self, _timeout: float) -> str | None:
        return self.answer

    def cancel(self) -> None:
        self.cancelled = True


def test_browser_sign_in_exchanges_the_code_and_keeps_the_token(fake_site, secret_store) -> None:
    import urllib.parse

    _Listener.made.clear()

    def open_browser(url: str) -> None:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        _Listener.made[
            -1
        ].answer = f"http://127.0.0.1:4321/micropub-done?code=the-code&state={query['state']}"

    signing = account.BrowserSignIn(fake_site.url, open_browser=open_browser, listener=_Listener)
    session = signing.run()
    assert session.token == TOKEN
    assert session.profile.auth_method == AUTH_METHOD_BROWSER_SESSION
    assert secret_store == {session.profile.id: TOKEN}
    assert _Listener.made[-1].cancelled  # stopped once the answer arrived
    exchange = next(r for r in fake_site.requests if r.path == "/token")
    assert exchange.body["code_verifier"] and exchange.body["grant_type"] == "authorization_code"


def test_browser_sign_in_times_out_and_cancels(fake_site, secret_store) -> None:
    signing = account.BrowserSignIn(
        fake_site.url, open_browser=lambda _u: None, listener=_Listener, wait_seconds=0
    )
    with pytest.raises(api.MicropubError, match="timed out"):
        signing.run()
    cancelled = account.BrowserSignIn(
        fake_site.url, open_browser=lambda _u: None, listener=_Listener
    )
    cancelled.cancel()
    with pytest.raises(api.MicropubError, match="cancelled"):
        cancelled.run()
    assert secret_store == {}


def test_browser_sign_in_over_the_real_loopback_listener(fake_site, secret_store) -> None:
    """The listener WordPress uses, end to end: the browser is a urllib request."""
    import urllib.parse
    import urllib.request

    def open_browser(url: str) -> None:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        back = f"{query['redirect_uri']}?code=the-code&state={query['state']}"
        threading.Thread(
            target=lambda: urllib.request.urlopen(back, timeout=5).read(), daemon=True
        ).start()

    session = account.BrowserSignIn(fake_site.url, open_browser=open_browser, wait_seconds=10).run()
    assert session.token == TOKEN


# -- the registry ---------------------------------------------------------------------


def test_micropub_is_a_registered_provider_with_a_matching_client() -> None:
    definition = publishing_provider_definition("micropub")
    assert definition is not None
    assert publishing_provider_client("micropub").provider_id == "micropub"
    assert provider_supports_operation("micropub", "publish")
    assert not provider_supports_operation("micropub", "browse")
    bootstrap_bundled_publishing_providers()
    assert validate_registered_publishing_provider_clients() == ()


def _profile(fake_url: str, key: str, content_format: str = "html"):
    return publishing.PublishingConnectionProfile(
        id="pub-mp",
        provider_id="micropub",
        site_url=fake_url + "/micropub",
        auth_method=AUTH_METHOD_ACCESS_TOKEN,
        account_identifier=fake_url,
        content_format=content_format,
        destination=key,
    )


def test_the_registry_sends_html_to_a_generic_site(fake_site) -> None:
    ok, message, document = publishing.create_publishing_remote_item(
        _profile(fake_site.url, place_key(False, "")),
        TOKEN,
        content_kind="post",
        title="Hi",
        document_text="Some *words*.",
        authoring_surface="markdown",
        status="publish",
    )
    assert ok, message
    assert message == f"Published on {api.display_host(fake_site.url)}."
    assert document.remote_url == fake_site.url + "/posts/1"
    sent = fake_site.requests[-1].body["properties"]
    assert "<em>words</em>" in sent["content"][0]["html"]
    assert "mp-destination" not in sent


def test_the_registry_sends_markdown_to_micro_blog_and_names_the_blog(fake_site) -> None:
    ok, message, document = publishing.create_publishing_remote_item(
        _profile(fake_site.url, place_key(True, "https://matt.micro.blog/"), "markdown"),
        TOKEN,
        content_kind="post",
        title="",
        document_text="Some *words*.",
        authoring_surface="markdown",
        status="draft",
    )
    assert ok and document.status == "draft"
    assert message == (
        "Saved as a draft on matt.micro.blog. Only you can see it until you publish it there."
    )
    create = next(r for r in fake_site.requests if r.method == "POST")
    assert create.body["properties"] == {
        "content": ["Some *words*."],
        "post-status": ["draft"],
        "mp-destination": ["https://matt.micro.blog/"],
    }


def test_a_draft_published_anyway_is_said(fake_site) -> None:
    fake_site.source_status = "published"
    ok, message, document = publishing.create_publishing_remote_item(
        _profile(fake_site.url, place_key(True, "")),
        TOKEN,
        content_kind="post",
        title="t",
        document_text="x",
        authoring_surface="markdown",
        status="draft",
    )
    assert ok and document.status == "publish"
    assert "published the post instead of keeping it as a draft" in message


def test_the_destination_survives_the_connection_store(secret_store) -> None:
    publishing.upsert_publishing_connection(_profile("https://e.example", "draft|u", "markdown"))
    loaded = publishing.load_publishing_connections().connections[0]
    assert loaded.destination == "draft|u"
    assert loaded.auth_method == AUTH_METHOD_ACCESS_TOKEN
    assert loaded.content_format == "markdown"
