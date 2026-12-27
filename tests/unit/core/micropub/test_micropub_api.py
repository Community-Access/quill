"""The Micropub client against a fake site: discovery, config, posting, drafts, errors."""

from __future__ import annotations

import pytest

from quill.core.micropub import api, indieauth
from tests.unit.core.micropub.conftest import TOKEN


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("micro.blog", "https://micro.blog"),
        ("https://example.com/", "https://example.com"),
        ("example.com/blog/?x=1#top", "https://example.com/blog"),
        ("http://127.0.0.1:8080/", "http://127.0.0.1:8080"),
        ("  Example.COM  ", "https://example.com"),
    ],
)
def test_site_addresses_are_normalised(typed: str, expected: str) -> None:
    assert api.normalize_site_url(typed) == expected


@pytest.mark.parametrize(
    ("typed", "said"),
    [
        ("", "Type your site's address"),
        ("http://example.com", "send your token unprotected"),
        ("ftp://example.com", "is not a site address QUILL can use"),
    ],
)
def test_unusable_addresses_say_why(typed: str, said: str) -> None:
    with pytest.raises(api.MicropubError, match=said):
        api.normalize_site_url(typed)


def test_link_header_parsing() -> None:
    header = (
        '<https://a.example/mp>; rel="micropub", '
        "<https://a.example/auth>; rel='authorization_endpoint token_endpoint', "
        "<https://b.example/mp>; rel=micropub"
    )
    assert api.parse_link_header(header) == {
        "micropub": "https://a.example/mp",
        "authorization_endpoint": "https://a.example/auth",
        "token_endpoint": "https://a.example/auth",
    }


def test_discovery_from_the_html(fake_site) -> None:
    found = api.discover(fake_site.url)
    assert found.micropub == fake_site.url + "/micropub"
    assert found.authorization == fake_site.url + "/auth"
    assert found.token == fake_site.url + "/token"


def test_discovery_from_link_headers(fake_site) -> None:
    fake_site.discovery = "headers"
    found = api.discover(fake_site.url)
    assert found.micropub == fake_site.url + "/micropub"
    assert found.token == fake_site.url + "/token"


def test_discovery_through_indieauth_metadata(fake_site) -> None:
    fake_site.discovery = "metadata"
    found = api.discover(fake_site.url)
    assert found.authorization == fake_site.url + "/auth"
    assert found.token == fake_site.url + "/token"


def test_a_site_without_micropub_says_so(fake_site) -> None:
    fake_site.discovery = "none"
    with pytest.raises(api.MicropubError, match="does not name a Micropub endpoint"):
        api.discover(fake_site.url)


def test_micro_blog_needs_no_discovery_request() -> None:
    found = api.discover("micro.blog")  # no server: this would fail if it fetched
    assert found.micropub == api.MICRO_BLOG_ENDPOINT
    assert api.is_micro_blog(found.micropub)
    assert not api.is_micro_blog("https://example.com/micropub")


def test_config_gives_the_destinations(fake_site) -> None:
    config = api.get_config(fake_site.url + "/micropub", TOKEN)
    assert [d.uid for d in config.destinations] == [
        "https://matt.micro.blog/",
        "https://work.example/",
    ]
    assert config.destinations[1].name == "Work Log"
    assert config.media_endpoint == fake_site.url + "/media"
    assert config.drafts_supported is True
    assert fake_site.requests[-1].query == {"q": "config"}
    fake_site.post_statuses = None
    assert api.get_config(fake_site.url + "/micropub", TOKEN).drafts_supported is None


def test_create_posts_html_json_and_returns_the_location(fake_site) -> None:
    post = api.create_post(
        fake_site.url + "/micropub",
        TOKEN,
        content="<p>Hello</p>",
        title="First",
        destination="https://work.example/",
    )
    assert post.url == fake_site.url + "/posts/1"
    assert post.draft_requested is False and post.published_anyway is None
    sent = fake_site.requests[-1]
    assert sent.headers["Content-Type"] == "application/json"
    assert sent.headers["Authorization"] == f"Bearer {TOKEN}"
    assert sent.body == {
        "type": ["h-entry"],
        "properties": {
            "content": [{"html": "<p>Hello</p>"}],
            "name": ["First"],
            "mp-destination": ["https://work.example/"],
        },
    }


def test_markdown_goes_as_plain_content(fake_site) -> None:
    api.create_post(
        fake_site.url + "/micropub", TOKEN, content="Some *words*.", content_format="markdown"
    )
    assert fake_site.requests[-1].body["properties"] == {"content": ["Some *words*."]}


def test_a_draft_asks_for_draft_status_and_checks_it_stayed_one(fake_site) -> None:
    post = api.create_post(fake_site.url + "/micropub", TOKEN, content="x", draft=True)
    create, source = fake_site.requests[-2:]
    assert create.body["properties"]["post-status"] == ["draft"]
    assert source.query == {
        "q": "source",
        "url": fake_site.url + "/posts/1",
        "properties[]": "post-status",
    }
    assert post.published_anyway is False
    fake_site.source_status = "published"
    assert (
        api.create_post(
            fake_site.url + "/micropub", TOKEN, content="x", draft=True
        ).published_anyway
        is True
    )


def test_a_draft_whose_status_cannot_be_read_is_unknown(fake_site) -> None:
    fake_site.overrides["GET /micropub"] = (400, {"error": "invalid_request"})
    post = api.create_post(fake_site.url + "/micropub", TOKEN, content="x", draft=True)
    assert post.published_anyway is None


@pytest.mark.parametrize(
    ("status", "payload", "said", "expired"),
    [
        (401, {"error": "unauthorized"}, "did not accept your token", True),
        (403, {"error": "forbidden"}, "will not let this sign-in create posts", False),
        (403, {"error": "insufficient_scope"}, "is not allowed to create posts", False),
        (
            400,
            {"error": "invalid_request", "error_description": "Bad stuff."},
            "turned the post down: Bad stuff.",
            False,
        ),
        (500, {}, "had a problem of its own (error 500)", False),
    ],
)
def test_errors_are_one_plain_sentence(fake_site, status, payload, said, expired) -> None:
    fake_site.overrides["POST /micropub"] = (status, payload)
    with pytest.raises(api.MicropubError) as caught:
        api.create_post(fake_site.url + "/micropub", TOKEN, content="x")
    assert said in str(caught.value.args[0])
    assert isinstance(caught.value, api.MicropubSignInExpired) is expired
    assert caught.value.status == status


def test_an_unreachable_site() -> None:
    import socket

    with socket.socket() as probe:  # a port nothing listens on once this closes
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    with pytest.raises(api.MicropubError, match="Could not reach|took too long"):
        api.discover(f"http://127.0.0.1:{port}", timeout=2)


def test_exchange_code_returns_the_token(fake_site) -> None:
    token, me = api.exchange_code(
        fake_site.url + "/token",
        code="the-code",
        client_id="http://127.0.0.1:5/",
        redirect_uri="http://127.0.0.1:5/micropub-done",
        code_verifier="v" * 43,
    )
    assert token == TOKEN and me == fake_site.url + "/"
    with pytest.raises(api.MicropubError, match="did not finish the sign-in"):
        api.exchange_code(
            fake_site.url + "/token",
            code="bad",
            client_id="c",
            redirect_uri="r",
            code_verifier="v" * 43,
        )


# -- IndieAuth request --------------------------------------------------------------


def test_indieauth_request_uses_pkce_and_a_loopback_client() -> None:
    import urllib.parse

    endpoints = api.MicropubEndpoints(
        micropub="https://e.example/mp",
        authorization="https://e.example/auth",
        token="https://e.example/token",
    )
    request = indieauth.begin(endpoints, "https://e.example", "http://127.0.0.1:4321/micropub-done")
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(request.url).query))
    assert query["client_id"] == "http://127.0.0.1:4321/"
    assert query["redirect_uri"] == "http://127.0.0.1:4321/micropub-done"
    assert query["code_challenge_method"] == "S256"
    assert query["response_type"] == "code" and query["scope"] == "create"
    assert query["state"] == request.state and query["me"] == "https://e.example"
    from quill.core.auth.pkce import code_challenge_s256

    assert query["code_challenge"] == code_challenge_s256(request.code_verifier)
    good = f"http://127.0.0.1:4321/micropub-done?code=abc&state={request.state}"
    assert indieauth.code_from_redirect(request, good) == "abc"
    with pytest.raises(api.MicropubError, match="different sign-in"):
        indieauth.code_from_redirect(
            request, "http://127.0.0.1:4321/micropub-done?code=abc&state=x"
        )
    denied = f"http://127.0.0.1:4321/micropub-done?error=access_denied&state={request.state}"
    with pytest.raises(api.MicropubError, match="did not let QUILL post"):
        indieauth.code_from_redirect(request, denied)


def test_a_site_without_indieauth_says_to_use_a_token() -> None:
    with pytest.raises(api.MicropubError, match="Paste an app token"):
        indieauth.begin(
            api.MicropubEndpoints(micropub="https://e.example/mp"),
            "https://e.example",
            "http://127.0.0.1:1/x",
        )
