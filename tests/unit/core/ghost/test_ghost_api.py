"""The Ghost client: the JWT against a frozen vector, the html source, drafts, errors."""

from __future__ import annotations

import pytest

import quill.core.publishing as publishing
from quill.core.ghost import account, api
from quill.core.publishing_bundled import bootstrap_bundled_publishing_providers
from quill.core.publishing_clients import publishing_provider_client
from quill.core.publishing_providers import (
    AUTH_METHOD_API_KEY,
    GHOST_PROVIDER_ID,
    provider_supports_operation,
)
from quill.core.publishing_validation import validate_registered_publishing_provider_clients
from quill.stability.redaction import redact_text_for_bundle
from tests.unit.core.ghost.conftest import KEY, KEY_SECRET, token_is_valid

#: Worked out once from the Admin API docs' recipe by a separate one-off script,
#: not by QUILL's signer, for this key at iat 1700000000. If it changes, the token did.
VECTOR = (
    "eyJhbGciOiJIUzI1NiIsImtpZCI6IjY0ODlhM2Q1YzFlMmY0MDAwMWExYjJjMyIsInR5cCI6IkpXVCJ9"
    ".eyJpYXQiOjE3MDAwMDAwMDAsImV4cCI6MTcwMDAwMDMwMCwiYXVkIjoiL2FkbWluLyJ9"
    ".O2OSrDD_BP5DhRsZeDXBf-kqqqVeENViL3Jq4lD2XpY"
)


def test_the_token_matches_the_known_vector() -> None:
    assert api.make_token(KEY, now=1_700_000_000) == VECTOR


def test_a_fresh_token_passes_ghosts_own_check() -> None:
    assert token_is_valid(api.make_token(KEY))
    assert not token_is_valid(api.make_token("6489a3d5c1e2f40001a1b2c3:" + "ff" * 32))


@pytest.mark.parametrize(
    ("key", "said"),
    [
        ("", "Paste your Admin API key"),
        ("0123456789abcdef01234567ab", "looks like a Content API key"),
        ("no colon here", "is not an Admin API key"),
        ("id:not-hex", "is not an Admin API key"),
    ],
)
def test_malformed_keys_say_what_is_wrong(key: str, said: str) -> None:
    with pytest.raises(api.GhostError, match=said):
        api.parse_admin_key(key)


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("example.com", "https://example.com"),
        ("https://example.com/blog/", "https://example.com/blog"),
        ("http://localhost:2368", "http://localhost:2368"),
    ],
)
def test_site_addresses_are_normalised(typed: str, expected: str) -> None:
    assert api.normalize_site_url(typed) == expected
    with pytest.raises(api.GhostError, match="unprotected"):
        api.normalize_site_url("http://example.com")


def test_a_key_pasted_as_the_address_is_never_repeated() -> None:
    with pytest.raises(api.GhostError) as caught:
        api.normalize_site_url(KEY)
    assert "looks like your Admin API key" in str(caught.value.args[0])
    assert KEY_SECRET not in str(caught.value.args[0])
    with pytest.raises(api.GhostError) as caught:
        api.normalize_site_url("not a site ::")
    assert "not a site ::" not in str(caught.value.args[0])


def test_every_request_names_the_api_version_and_signs_with_a_token(fake_ghost) -> None:
    api.verify_key(fake_ghost.url, KEY)
    sent = fake_ghost.requests[-1]
    assert sent.headers["Accept-Version"] == "v5.0"
    assert sent.headers["Authorization"].startswith("Ghost ey")
    assert KEY_SECRET not in str(sent.headers)  # the secret never travels


def test_create_sends_html_with_the_html_source_and_publishes(fake_ghost) -> None:
    post = api.create_post(fake_ghost.url, KEY, title="Hello", html="<p>Hi</p>", draft=False)
    sent = fake_ghost.requests[-1]
    assert sent.path == "/ghost/api/admin/posts/" and sent.query == {"source": "html"}
    assert sent.body == {"posts": [{"title": "Hello", "html": "<p>Hi</p>", "status": "published"}]}
    assert post.url == fake_ghost.url + "/my-post/" and post.status == "published"


def test_a_draft_is_a_draft(fake_ghost) -> None:
    post = api.create_post(fake_ghost.url, KEY, title="", html="<p>Hi</p>", draft=True)
    assert fake_ghost.requests[-1].body["posts"][0]["status"] == "draft"
    assert post.status == "draft"
    assert api.editor_url(fake_ghost.url, post.id) == (
        f"{fake_ghost.url}/ghost/#/editor/post/65a1b2c3d4e5f60001234567"
    )


@pytest.mark.parametrize(
    ("status", "payload", "said", "expired"),
    [
        (401, {"errors": [{"message": "Invalid token"}]}, "no longer accepts your Admin", True),
        (403, {"errors": [{"message": "No permission"}]}, "does not let this key publish", False),
        (
            422,
            {"errors": [{"message": "Validation error, cannot save post."}]},
            "turned the post down: Validation error, cannot save post.",
            False,
        ),
        (404, {"errors": [{"message": "Not found"}]}, "did not answer the way a Ghost site", False),
        (503, {}, "had a problem of its own (error 503)", False),
    ],
)
def test_errors_are_one_plain_sentence(fake_ghost, status, payload, said, expired) -> None:
    fake_ghost.overrides["POST /ghost/api/admin/posts/"] = (status, payload)
    with pytest.raises(api.GhostError) as caught:
        api.create_post(fake_ghost.url, KEY, title="t", html="<p>x</p>", draft=True)
    assert said in str(caught.value.args[0])
    assert isinstance(caught.value, api.GhostSignInExpired) is expired


# -- signing in -----------------------------------------------------------------------


def test_sign_in_keeps_the_key_in_the_secret_store_only(fake_ghost, secret_store) -> None:
    session = account.sign_in(fake_ghost.url, f" {KEY} ")
    assert secret_store == {session.profile.id: KEY}
    assert session.title == "Matt's Ghost"
    assert session.profile.auth_method == AUTH_METHOD_API_KEY
    folder = publishing.publishing_connections_path().parent
    on_disk = "\n".join(p.read_text(encoding="utf-8") for p in folder.rglob("*") if p.is_file())
    assert KEY_SECRET not in on_disk and "password" not in on_disk.lower()
    assert redact_text_for_bundle(f"key {KEY_SECRET}\nfine") == "fine"


def test_a_wrong_key_at_sign_in_is_said_plainly(fake_ghost, secret_store) -> None:
    with pytest.raises(api.GhostError, match="did not accept that Admin API key"):
        account.sign_in(fake_ghost.url, "6489a3d5c1e2f40001a1b2c3:" + "ff" * 32)
    assert secret_store == {} and account.saved_account() is None


def test_an_address_that_is_not_ghost(fake_ghost, secret_store) -> None:
    fake_ghost.overrides["GET /ghost/api/admin/site/"] = (404, {})
    with pytest.raises(api.GhostError, match="did not answer the way a Ghost site does"):
        account.sign_in(fake_ghost.url, KEY)


def test_sign_out_forgets_the_key_and_keeps_the_site(fake_ghost, secret_store) -> None:
    session = account.sign_in(fake_ghost.url, KEY)
    account.remember_destination(session.profile, "publish")
    account.sign_out(session)
    assert secret_store == {} and account.saved_session() is None
    again = account.sign_in(fake_ghost.url, KEY)
    assert again.profile.id == session.profile.id and again.profile.destination == "publish"


# -- the registry ---------------------------------------------------------------------


def test_ghost_is_a_registered_provider() -> None:
    assert publishing_provider_client("ghost").provider_id == GHOST_PROVIDER_ID
    assert provider_supports_operation("ghost", "publish")
    assert not provider_supports_operation("ghost", "browse")
    bootstrap_bundled_publishing_providers()
    assert validate_registered_publishing_provider_clients() == ()


def _profile(url: str) -> publishing.PublishingConnectionProfile:
    return publishing.PublishingConnectionProfile(
        id="pub-ghost",
        provider_id="ghost",
        site_url=url,
        auth_method=AUTH_METHOD_API_KEY,
        account_identifier="Matt's Ghost",
        content_format="html",
    )


def test_the_registry_sends_the_wordpress_html_and_publishes(fake_ghost) -> None:
    ok, message, document = publishing.create_publishing_remote_item(
        _profile(fake_ghost.url),
        KEY,
        content_kind="post",
        title="Hi",
        document_text="Some *words*.",
        authoring_surface="markdown",
        status="publish",
    )
    assert ok, message
    assert message == f"Published on {api.display_host(fake_ghost.url)}."
    assert document.remote_url == fake_ghost.url + "/my-post/"
    assert "<em>words</em>" in fake_ghost.requests[-1].body["posts"][0]["html"]


def test_a_draft_links_to_ghosts_editor(fake_ghost) -> None:
    ok, message, document = publishing.create_publishing_remote_item(
        _profile(fake_ghost.url),
        KEY,
        content_kind="post",
        title="",
        document_text="x",
        authoring_surface="markdown",
        status="draft",
    )
    assert ok and document.status == "draft"
    assert document.remote_url.endswith("/ghost/#/editor/post/65a1b2c3d4e5f60001234567")
    assert message.startswith("Saved as a draft on")
