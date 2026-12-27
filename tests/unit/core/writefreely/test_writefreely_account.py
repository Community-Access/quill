"""Signing in keeps the token and never the password; WriteFreely is a registry provider."""

from __future__ import annotations

import json

import pytest

import quill.core.publishing as publishing
from quill.core.publishing_bundled import bootstrap_bundled_publishing_providers
from quill.core.publishing_clients import publishing_provider_client
from quill.core.publishing_providers import (
    AUTH_METHOD_PASSWORD,
    WRITEFREELY_PROVIDER_ID,
    provider_supports_operation,
    publishing_provider_definition,
)
from quill.core.publishing_validation import validate_registered_publishing_provider_clients
from quill.core.writefreely import account, api
from quill.stability.redaction import redact_text_for_bundle
from tests.unit.core.writefreely.writefreely_fake import PASSWORD, TOKEN


def _everything_saved(publishing_dir) -> str:
    """Every byte QUILL wrote under its data folder, as text."""
    return "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in publishing_dir.rglob("*")
        if path.is_file()
    )


def test_sign_in_saves_the_token_and_not_the_password(fake_instance, secret_store) -> None:
    session = account.sign_in(fake_instance.url, "matt", PASSWORD)
    assert session.token == TOKEN
    assert secret_store == {session.profile.id: TOKEN}
    data_dir = publishing.publishing_connections_path().parent
    on_disk = _everything_saved(data_dir)
    assert PASSWORD not in on_disk
    assert TOKEN not in on_disk  # the token is in the credential store, not a file
    saved = json.loads(publishing.publishing_connections_path().read_text(encoding="utf-8"))
    row = saved["connections"][0]
    assert row["provider_id"] == WRITEFREELY_PROVIDER_ID
    assert row["site_url"] == fake_instance.url
    assert row["account_identifier"] == "matt"
    assert row["auth_method"] == AUTH_METHOD_PASSWORD
    assert row["content_format"] == "markdown"


def test_without_credential_manager_the_token_is_dpapi_protected(
    fake_instance, secret_store, monkeypatch
) -> None:
    monkeypatch.setattr(publishing, "_save_secret_with_credential_manager", lambda *_a: False)
    monkeypatch.setattr(publishing, "protect_secret", lambda secret: "enc:" + secret[::-1])
    monkeypatch.setattr(
        publishing, "unprotect_secret", lambda secret: secret.removeprefix("enc:")[::-1]
    )
    session = account.sign_in(fake_instance.url, "matt", PASSWORD)
    on_disk = _everything_saved(publishing.publishing_connections_path().parent)
    assert TOKEN not in on_disk and PASSWORD not in on_disk
    assert "enc:" + TOKEN[::-1] in on_disk
    assert account.saved_session().token == session.token


def test_the_password_and_token_are_scrubbed_from_logs(fake_instance, secret_store) -> None:
    account.sign_in(fake_instance.url, "matt", PASSWORD)
    log = f"posting with {TOKEN}\nuser typed {PASSWORD}\nan ordinary line"
    assert redact_text_for_bundle(log) == "an ordinary line"
    # The sign-in body's shape is dropped whatever the password is.
    assert redact_text_for_bundle('{"alias": "matt", "pass": "hunter2"}') == ""
    assert redact_text_for_bundle("pass: 3 of 5") == "pass: 3 of 5"


def test_a_failed_sign_in_saves_nothing(fake_instance, secret_store) -> None:
    with pytest.raises(api.WriteFreelyError):
        account.sign_in(fake_instance.url, "matt", "wrong")
    assert secret_store == {}
    assert account.saved_account() is None


def test_signing_in_again_reuses_the_connection(fake_instance, secret_store) -> None:
    first = account.sign_in(fake_instance.url, "matt", PASSWORD)
    account.remember_destination(first.profile, "work")
    second = account.sign_in(fake_instance.url, "matt", PASSWORD)
    assert second.profile.id == first.profile.id
    assert second.profile.destination == "work"
    assert len(publishing.load_publishing_connections().connections) == 1


def test_sign_out_ends_it_there_and_forgets_it_here(fake_instance, secret_store) -> None:
    session = account.sign_in(fake_instance.url, "matt", PASSWORD)
    assert account.sign_out(session) is True
    assert fake_instance.requests[-1].method == "DELETE"
    assert secret_store == {}
    assert account.saved_session() is None
    assert account.saved_account().account_identifier == "matt"  # kept for next time


def test_sign_out_forgets_the_token_even_when_the_server_is_unreachable(
    fake_instance, secret_store
) -> None:
    session = account.sign_in(fake_instance.url, "matt", PASSWORD)
    fake_instance.overrides["DELETE /api/auth/me"] = (502, {"error_msg": "down"})
    assert account.sign_out(session) is False
    assert secret_store == {}


# -- the registry ---------------------------------------------------------------


def test_writefreely_is_a_registered_provider_with_a_matching_client() -> None:
    definition = publishing_provider_definition("writefreely")
    assert definition is not None and definition.default_content_format == "markdown"
    assert publishing_provider_client("writefreely").provider_id == "writefreely"
    assert provider_supports_operation("writefreely", "publish")
    assert not provider_supports_operation("writefreely", "browse")
    bootstrap_bundled_publishing_providers()  # registers through the adapter too
    assert validate_registered_publishing_provider_clients() == ()


def _profile(fake_url: str, destination: str = "") -> publishing.PublishingConnectionProfile:
    return publishing.PublishingConnectionProfile(
        id="pub-wf",
        provider_id="writefreely",
        site_url=fake_url,
        auth_method=AUTH_METHOD_PASSWORD,
        account_identifier="matt",
        content_format="markdown",
        destination=destination,
    )


def test_the_registry_publishes_markdown_to_the_chosen_blog(fake_instance) -> None:
    ok, message, document = publishing.create_publishing_remote_item(
        _profile(fake_instance.url, "matt"),
        TOKEN,
        content_kind="post",
        title="First",
        document_text="# Not converted\n\nA *Markdown* body.",
        authoring_surface="markdown",
        status="publish",
    )
    assert ok, message
    assert message == f"Published to Matt's Notes on {api.display_host(fake_instance.url)}."
    assert document.remote_url == f"{fake_instance.url}/matt/my-first-post"
    assert fake_instance.requests[-1].body["body"] == "# Not converted\n\nA *Markdown* body."


def test_the_registry_converts_html_to_markdown_for_writefreely(fake_instance) -> None:
    ok, _message, document = publishing.create_publishing_remote_item(
        _profile(fake_instance.url),
        TOKEN,
        content_kind="post",
        title="",
        document_text="<p>Some <strong>bold</strong> words.</p>",
        authoring_surface="html",
        status="draft",
    )
    assert ok and document.status == "draft"
    sent = fake_instance.requests[-1]
    assert sent.path == "/api/posts"
    assert sent.body == {"body": "Some **bold** words."}  # no "(untitled)" title is sent


def test_publish_with_no_blog_chosen_is_refused(fake_instance) -> None:
    ok, message, _document = publishing.create_publishing_remote_item(
        _profile(fake_instance.url),
        TOKEN,
        content_kind="post",
        title="x",
        document_text="x",
        authoring_surface="markdown",
        status="publish",
    )
    assert not ok and message == "Choose a blog to publish to, or choose Drafts."
    assert fake_instance.requests == []


def test_the_destination_survives_the_connection_store(secret_store) -> None:
    profile = _profile("https://write.as", "matt")
    publishing.upsert_publishing_connection(profile)
    loaded = publishing.load_publishing_connections().connections[0]
    assert loaded.destination == "matt"
    assert loaded.content_format == "markdown"
    assert loaded.auth_method == AUTH_METHOD_PASSWORD


def test_wordpress_import_ignores_writefreely_connections(secret_store) -> None:
    from quill.core.wordpress import sites

    publishing.upsert_publishing_connection(_profile("https://write.as", "matt"))
    assert sites._import_publishing_connections().sites == []
