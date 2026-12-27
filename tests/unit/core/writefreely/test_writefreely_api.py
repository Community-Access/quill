"""The Write.as API calls, against a fake WriteFreely instance on 127.0.0.1."""

from __future__ import annotations

import pytest

from quill.core.writefreely import api
from quill.core.writefreely.api import WriteFreelyError, WriteFreelySignInExpired
from tests.unit.core.writefreely.writefreely_fake import PASSWORD, TOKEN

# -- the address --------------------------------------------------------------


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("write.as", "https://write.as"),
        ("  https://write.as/  ", "https://write.as"),
        ("https://write.as/matt/", "https://write.as"),  # a blog address, pasted
        ("WRITE.AS", "https://write.as"),
        ("blog.example.org:8443", "https://blog.example.org:8443"),
        ("http://127.0.0.1:8080/", "http://127.0.0.1:8080"),
        ("http://localhost:3000", "http://localhost:3000"),
        ("http://192.168.1.20", "http://192.168.1.20"),
    ],
)
def test_the_instance_address_is_normalised(typed: str, expected: str) -> None:
    assert api.normalize_instance_url(typed) == expected


@pytest.mark.parametrize("typed", ["", "   ", "ftp://write.as", "https://", "not a host"])
def test_an_address_that_cannot_be_used_says_what_to_type(typed: str) -> None:
    with pytest.raises(WriteFreelyError) as raised:
        api.normalize_instance_url(typed)
    sentence = raised.value.args[0]
    assert "try again" in sentence.lower()


def test_plain_http_to_the_internet_is_refused_before_a_password_is_sent() -> None:
    with pytest.raises(WriteFreelyError, match="https address instead"):
        api.normalize_instance_url("http://write.as")
    # A name that only looks local is still the internet.
    with pytest.raises(WriteFreelyError):
        api.normalize_instance_url("http://127.0.0.1.evil.example")


# -- signing in ---------------------------------------------------------------


def test_log_in_sends_alias_and_pass_and_returns_the_token(fake_instance) -> None:
    token = api.log_in(fake_instance.url, "matt", PASSWORD)
    assert token == TOKEN
    seen = fake_instance.requests[-1]
    assert (seen.method, seen.path) == ("POST", "/api/auth/login")
    assert seen.body == {"alias": "matt", "pass": PASSWORD}
    assert seen.headers["Content-Type"] == "application/json"
    assert "Authorization" not in seen.headers


def test_a_wrong_password_is_one_plain_sentence(fake_instance) -> None:
    with pytest.raises(WriteFreelyError) as raised:
        api.log_in(fake_instance.url, "matt", "wrong")
    assert not isinstance(raised.value, WriteFreelySignInExpired)
    assert raised.value.args[0] == (
        "127.0.0.1:"
        + fake_instance.url.rsplit(":", 1)[1]
        + " did not accept that username and password. Check them and try again."
    )


@pytest.mark.parametrize(
    ("status", "words"),
    [
        (404, "has no account with that username"),
        (429, "Wait a few minutes"),
        (400, "could not read the sign-in"),
        (503, "error 503"),
    ],
)
def test_sign_in_failures_say_what_to_do(fake_instance, status: int, words: str) -> None:
    fake_instance.overrides["POST /api/auth/login"] = (status, {"error_msg": "x"})
    with pytest.raises(WriteFreelyError, match=words):
        api.log_in(fake_instance.url, "matt", PASSWORD)


def test_an_answer_without_a_token_is_not_a_writefreely_instance(fake_instance) -> None:
    fake_instance.overrides["POST /api/auth/login"] = (200, {"hello": "world"})
    with pytest.raises(WriteFreelyError, match="did not answer the way a WriteFreely"):
        api.log_in(fake_instance.url, "matt", PASSWORD)


def test_an_unreachable_instance_says_to_check_the_address() -> None:
    # Windows retries a refused loopback connection for about two seconds, so
    # either sentence can be the one that arrives; both say what to do next.
    with pytest.raises(WriteFreelyError) as raised:
        api.log_in("http://127.0.0.1:9", "matt", PASSWORD, timeout=1)
    sentence = raised.value.args[0]
    assert sentence in (
        "Could not reach 127.0.0.1:9. Check the instance address and your internet connection.",
        "127.0.0.1:9 took too long to answer. Try again in a moment.",
    )


def test_empty_fields_never_reach_the_network() -> None:
    with pytest.raises(WriteFreelyError, match="username"):
        api.log_in("http://127.0.0.1:9", " ", PASSWORD)
    with pytest.raises(WriteFreelyError, match="password"):
        api.log_in("http://127.0.0.1:9", "matt", "")


# -- the blogs ----------------------------------------------------------------


def test_collections_are_the_accounts_blogs(fake_instance) -> None:
    blogs = api.list_collections(fake_instance.url, TOKEN)
    assert [(b.alias, b.title) for b in blogs] == [("matt", "Matt's Notes"), ("work", "Work Log")]
    assert blogs[0].url == f"{fake_instance.url}/matt/"
    assert fake_instance.requests[-1].headers["Authorization"] == f"Token {TOKEN}"


def test_a_refused_token_is_an_expired_sign_in(fake_instance) -> None:
    with pytest.raises(WriteFreelySignInExpired, match="Sign in again"):
        api.list_collections(fake_instance.url, "stale-token")


# -- publishing ---------------------------------------------------------------


def test_publishing_to_a_blog_returns_the_posts_address(fake_instance) -> None:
    post = api.publish_post(
        fake_instance.url, TOKEN, body="Hello *there*.", title="First", collection_alias="matt"
    )
    seen = fake_instance.requests[-1]
    assert (seen.method, seen.path) == ("POST", "/api/collections/matt/posts")
    assert seen.body == {"body": "Hello *there*.", "title": "First"}
    assert post.url == f"{fake_instance.url}/matt/my-first-post"
    assert post.collection_title == "Matt's Notes"
    assert not post.draft


def test_with_no_blog_the_post_is_a_draft(fake_instance) -> None:
    post = api.publish_post(fake_instance.url, TOKEN, body="Not yet.", title="")
    seen = fake_instance.requests[-1]
    assert (seen.method, seen.path) == ("POST", "/api/posts")
    assert seen.body == {"body": "Not yet."}  # no empty title is sent
    assert post.draft
    assert post.url == f"{fake_instance.url}/rf3t35fkax0aw"


def test_a_missing_blog_says_to_choose_another(fake_instance) -> None:
    with pytest.raises(WriteFreelyError, match="Choose another blog or Drafts"):
        api.publish_post(fake_instance.url, TOKEN, body="x", collection_alias="gone")


def test_an_empty_post_is_refused_before_sending(fake_instance) -> None:
    with pytest.raises(WriteFreelyError, match="empty"):
        api.publish_post(fake_instance.url, TOKEN, body="  \n")
    assert fake_instance.requests == []


def test_rate_limit_while_publishing(fake_instance) -> None:
    fake_instance.overrides["POST /api/posts"] = (429, {"error_msg": "slow"})
    with pytest.raises(WriteFreelyError, match="slow down"):
        api.publish_post(fake_instance.url, TOKEN, body="x")


# -- signing out --------------------------------------------------------------


def test_log_out_deletes_the_token_there(fake_instance) -> None:
    api.log_out(fake_instance.url, TOKEN)
    seen = fake_instance.requests[-1]
    assert (seen.method, seen.path) == ("DELETE", "/api/auth/me")


def test_log_out_of_a_token_the_server_forgot_is_done(fake_instance) -> None:
    api.log_out(fake_instance.url, "already-gone")  # 401: nothing to undo, no error
