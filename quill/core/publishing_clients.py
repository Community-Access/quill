from __future__ import annotations

import base64
import html
import json
import re
import ssl
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from http.client import HTTPException
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse

from quill.core import publishing_browse_scope as browse_scope
from quill.core.error_codes import CodedError
from quill.core.ghost.provider import GhostPublishingClient
from quill.core.micropub.provider import MicropubPublishingClient
from quill.core.net import verified_ssl_context
from quill.core.publishing_item_ids import INVALID_ITEM_ID, is_wordpress_item_id
from quill.core.publishing_providers import (
    GHOST_PROVIDER_ID,
    MICROPUB_PROVIDER_ID,
    WORDPRESS_PROVIDER_ID,
    WRITEFREELY_PROVIDER_ID,
    PublishingOperationCancelled,
    provider_content_kind_label,
    publishing_provider_display_name,
)
from quill.core.safe_redirect import Request, read_capped, urlopen
from quill.core.writefreely.provider import WriteFreelyPublishingClient

_HTML_ENTITY_PATTERN = re.compile(r"&(?:#\d+|#[xX][0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]+);")
_PRESERVE_HTML_ESCAPES = {"<", ">", "&"}


@dataclass(frozen=True, slots=True)
class PublishingRemoteItemSummary:
    provider_id: str
    site_url: str
    remote_id: str
    remote_url: str
    title: str
    status: str
    content_kind: str
    updated_at: str = ""


@dataclass(frozen=True, slots=True)
class PublishingRemoteDocument:
    provider_id: str
    site_url: str
    remote_id: str
    remote_url: str
    title: str
    status: str
    content_kind: str
    body: str
    updated_at: str = ""
    scheduled_for: str = ""


class PublishingProviderClient(Protocol):
    provider_id: str

    def verify_connection(
        self,
        profile: object,
        secret: str,
        *,
        timeout_seconds: float,
    ) -> tuple[bool, str]: ...

    def browse_content(
        self,
        profile: object,
        secret: str,
        *,
        content_kinds: tuple[str, ...],
        statuses: tuple[str, ...],
        timeout_seconds: float,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> tuple[bool, str, list[PublishingRemoteItemSummary]]: ...

    def load_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        remote_id: str,
        timeout_seconds: float,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]: ...

    def update_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        remote_id: str,
        title: str,
        body_html: str,
        timeout_seconds: float,
        status: str | None = None,
        scheduled_at: datetime | None = None,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]: ...

    def create_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        title: str,
        body_html: str,
        status: str,
        timeout_seconds: float,
        scheduled_at: datetime | None = None,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]: ...


class WordPressPublishingClient:
    provider_id = WORDPRESS_PROVIDER_ID

    def verify_connection(
        self,
        profile: object,
        secret: str,
        *,
        timeout_seconds: float,
    ) -> tuple[bool, str]:
        account_identifier = str(getattr(profile, "account_identifier", "")).strip()
        site_url = str(getattr(profile, "site_url", "")).strip()
        provider_id = str(getattr(profile, "provider_id", WORDPRESS_PROVIDER_ID)).strip()
        if not account_identifier:
            return False, "Enter a username or email before verifying the publishing connection."
        if not secret.strip():
            return (
                False,
                "Enter an application password before verifying the publishing connection.",
            )
        endpoint = _wordpress_users_me_endpoint(site_url)
        request = Request(
            endpoint,
            headers={
                "Accept": "application/json",
                "Authorization": _basic_auth_header(account_identifier, secret),
            },
            method="GET",
        )
        try:
            with urlopen(
                request, timeout=timeout_seconds, context=_context_for(endpoint)
            ) as response:
                payload = json.loads(read_capped(response).decode("utf-8", errors="replace"))
        except HTTPError as exc:
            if exc.code == 401:
                return (
                    False,
                    "Authentication failed. Check the sign-in name or application password.",
                )
            if exc.code == 403:
                return False, "Access denied. This account cannot publish on that site."
            return (
                False,
                (
                    f"{publishing_provider_display_name(provider_id)} returned HTTP "
                    f"{exc.code} while verifying the connection."
                ),
            )
        except (OSError, HTTPException) as exc:  # URLError, timeout, reset, bad status line
            return False, _network_failure(exc)
        except json.JSONDecodeError:
            return False, "The publishing site returned an invalid response."
        if not isinstance(payload, dict):
            return False, "The publishing site returned an invalid response."
        return True, f"Publishing connection verified for {_display_host(site_url)}."

    def browse_content(
        self,
        profile: object,
        secret: str,
        *,
        content_kinds: tuple[str, ...],
        statuses: tuple[str, ...],
        timeout_seconds: float,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> tuple[bool, str, list[PublishingRemoteItemSummary]]:
        account_identifier = str(getattr(profile, "account_identifier", "")).strip()
        site_url = str(getattr(profile, "site_url", "")).strip()
        provider_id = str(getattr(profile, "provider_id", WORDPRESS_PROVIDER_ID)).strip()
        if not account_identifier:
            return False, "Enter a username or email before browsing publishing content.", []
        if not secret.strip():
            return False, "Enter an application password before browsing publishing content.", []
        results: list[PublishingRemoteItemSummary] = []
        failures: list[str] = []
        partial: list[str] = []  # kinds whose list is not all the site holds (#4708 row 7)
        requested_statuses = browse_scope.normalized_statuses(statuses)
        if not requested_statuses:
            return False, browse_scope.unsupported_statuses_message(statuses), []

        def _cancelled() -> None:
            raise PublishingOperationCancelled("Browse publishing content cancelled.")

        for content_kind in content_kinds:
            if is_cancelled is not None and is_cancelled():
                _cancelled()
            label = _content_kind_label(provider_id, content_kind)

            def _page(page: int, kind: str = content_kind) -> tuple[object, dict[str, str]]:
                headers: dict[str, str] = {}
                payload = _request_json(
                    _wordpress_collection_endpoint(
                        site_url, kind, statuses=requested_statuses, page=page
                    ),
                    account_identifier=account_identifier,
                    secret=secret,
                    timeout_seconds=timeout_seconds,
                    headers_out=headers,
                )
                return payload, headers

            try:
                listing = browse_scope.collect_pages(
                    _page, is_cancelled=is_cancelled, on_cancel=_cancelled
                )
            except _PublishingRequestError as exc:
                failures.append(f"{label}: {exc.message.rstrip('.')}")
                continue
            if not listing.valid:
                failures.append(f"{label}: invalid response")
                continue
            for item in listing.items:
                summary = _wordpress_summary_from_payload(site_url, content_kind, item)
                if summary is not None:
                    results.append(summary)
            note = browse_scope.incomplete_note(label, listing)
            if note:
                partial.append(note)
        if failures and not results:
            return False, failures[0], []
        results.sort(key=lambda item: (item.updated_at, item.title.lower()), reverse=True)
        message = browse_scope.loaded_message(_display_host(site_url), failures, partial)
        return True, message, results

    def load_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        remote_id: str,
        timeout_seconds: float,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]:
        account_identifier = str(getattr(profile, "account_identifier", "")).strip()
        site_url = str(getattr(profile, "site_url", "")).strip()
        if not account_identifier:
            return False, "Enter a username or email before opening publishing content.", None
        if not secret.strip():
            return False, "Enter an application password before opening publishing content.", None
        if not is_wordpress_item_id(remote_id):
            return False, INVALID_ITEM_ID, None
        endpoint = _wordpress_item_endpoint(site_url, content_kind, remote_id)
        try:
            payload = _request_json(
                endpoint,
                account_identifier=account_identifier,
                secret=secret,
                timeout_seconds=timeout_seconds,
            )
        except _PublishingRequestError as exc:
            return False, exc.message, None
        if not isinstance(payload, dict):
            return False, "The publishing site returned an invalid response.", None
        document = _wordpress_document_from_payload(site_url, content_kind, payload)
        if document is None:
            return False, "The publishing site returned an invalid response.", None
        host = _display_host(site_url)
        return True, f"Opened publishing content from {host}.", document

    def update_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        remote_id: str,
        title: str,
        body_html: str,
        timeout_seconds: float,
        status: str | None = None,
        scheduled_at: datetime | None = None,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]:
        account_identifier = str(getattr(profile, "account_identifier", "")).strip()
        site_url = str(getattr(profile, "site_url", "")).strip()
        if not account_identifier:
            return False, "Enter a username or email before updating publishing content.", None
        if not secret.strip():
            return False, "Enter an application password before updating publishing content.", None
        if not is_wordpress_item_id(remote_id):
            return False, INVALID_ITEM_ID, None
        endpoint = _wordpress_item_endpoint(site_url, content_kind, remote_id)
        payload = {"title": title, "content": body_html}
        if status is not None:
            clean_status = status.strip().lower()
            if clean_status:
                payload["status"] = clean_status
        if scheduled_at is not None:
            payload["date_gmt"] = _wordpress_date_gmt(scheduled_at)
        try:
            result = _request_json(
                endpoint,
                account_identifier=account_identifier,
                secret=secret,
                timeout_seconds=timeout_seconds,
                method="POST",
                json_payload=payload,
            )
        except _PublishingRequestError as exc:
            return False, exc.message, None
        if not isinstance(result, dict):
            return False, "The publishing site returned an invalid response.", None
        document = _wordpress_document_from_payload(site_url, content_kind, result)
        if document is None:
            return False, "The publishing site returned an invalid response.", None
        host = _display_host(site_url)
        return True, f"Updated publishing content on {host}.", document

    def create_remote_item(
        self,
        profile: object,
        secret: str,
        *,
        content_kind: str,
        title: str,
        body_html: str,
        status: str,
        timeout_seconds: float,
        scheduled_at: datetime | None = None,
    ) -> tuple[bool, str, PublishingRemoteDocument | None]:
        account_identifier = str(getattr(profile, "account_identifier", "")).strip()
        site_url = str(getattr(profile, "site_url", "")).strip()
        if not account_identifier:
            return False, "Enter a username or email before creating publishing content.", None
        if not secret.strip():
            return (
                False,
                "Enter an application password before creating publishing content.",
                None,
            )
        endpoint = _wordpress_collection_write_endpoint(site_url, content_kind)
        payload = {"title": title, "content": body_html, "status": status}
        if scheduled_at is not None:
            payload["date_gmt"] = _wordpress_date_gmt(scheduled_at)
        try:
            result = _request_json(
                endpoint,
                account_identifier=account_identifier,
                secret=secret,
                timeout_seconds=timeout_seconds,
                method="POST",
                json_payload=payload,
            )
        except _PublishingRequestError as exc:
            return False, exc.message, None
        if not isinstance(result, dict):
            return False, "The publishing site returned an invalid response.", None
        document = _wordpress_document_from_payload(site_url, content_kind, result)
        if document is None:
            return False, "The publishing site returned an invalid response.", None
        host = _display_host(site_url)
        return True, f"Created publishing content on {host}.", document


_PUBLISHING_PROVIDER_CLIENTS: dict[str, PublishingProviderClient] = {
    WORDPRESS_PROVIDER_ID: WordPressPublishingClient(),
    WRITEFREELY_PROVIDER_ID: WriteFreelyPublishingClient(),
    MICROPUB_PROVIDER_ID: MicropubPublishingClient(),
    GHOST_PROVIDER_ID: GhostPublishingClient(),
}


def register_publishing_provider_client(client: PublishingProviderClient) -> None:
    provider_id = client.provider_id.strip().lower()
    if not provider_id:
        raise ValueError("Publishing provider client id is required.")
    _PUBLISHING_PROVIDER_CLIENTS[provider_id] = client


def unregister_publishing_provider_client(provider_id: str) -> None:
    normalized = provider_id.strip().lower()
    if normalized == WORDPRESS_PROVIDER_ID:
        raise ValueError("The built-in WordPress publishing client cannot be unregistered.")
    _PUBLISHING_PROVIDER_CLIENTS.pop(normalized, None)


def publishing_provider_client(provider_id: str) -> PublishingProviderClient | None:
    return _PUBLISHING_PROVIDER_CLIENTS.get(provider_id.strip().lower())


@dataclass(frozen=True, slots=True)
class _PublishingRequestError(CodedError):
    code = "QUILL-PUBLISH-CLIENT-REQUEST"
    message: str


def _request_json(
    endpoint: str,
    *,
    account_identifier: str,
    secret: str,
    timeout_seconds: float,
    method: str = "GET",
    json_payload: object | None = None,
    headers_out: dict[str, str] | None = None,
) -> object:
    body: bytes | None = None
    headers = {
        "Accept": "application/json",
        "Authorization": _basic_auth_header(account_identifier, secret),
    }
    if json_payload is not None:
        body = json.dumps(json_payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(
        endpoint,
        headers=headers,
        data=body,
        method=method,
    )
    try:
        with urlopen(request, timeout=timeout_seconds, context=_context_for(endpoint)) as response:
            if headers_out is not None:  # X-WP-Total, for the Browse total
                headers_out.update(dict(getattr(response, "headers", None) or {}))
            return json.loads(read_capped(response).decode("utf-8", errors="replace"))
    except HTTPError as exc:
        if exc.code == 401:
            raise _PublishingRequestError(
                "Authentication failed. Check the sign-in name or application password."
            ) from exc
        if exc.code == 403:
            raise _PublishingRequestError(
                "Access denied. This account cannot access publishing content on that site."
            ) from exc
        if exc.code == 404:
            raise _PublishingRequestError(
                "The requested publishing content could not be found."
            ) from exc
        if exc.code == 400 and method != "GET":
            raise _PublishingRequestError(
                "The publishing site rejected the remote update request."
            ) from exc
        raise _PublishingRequestError(
            f"Publishing site returned HTTP {exc.code} while "
            f"{'loading content' if method == 'GET' else 'updating content'}."
        ) from exc
    except (OSError, HTTPException) as exc:  # URLError, timeout, reset, bad status line
        raise _PublishingRequestError(_network_failure(exc)) from exc
    except json.JSONDecodeError as exc:
        raise _PublishingRequestError("The publishing site returned an invalid response.") from exc


def _network_failure(exc: BaseException) -> str:
    """One sentence for any transport failure. A reset or an ``http.client`` error
    used to escape both handlers as a traceback (#4694 row 45)."""
    reason = getattr(exc, "reason", None) if isinstance(exc, URLError) else exc
    text = str(reason).strip() or "unknown network error"
    if isinstance(exc, TimeoutError) or "timed out" in text.lower():
        return "Connection timed out. Check the site URL and try again."
    return f"Could not reach the publishing site: {text}"


def _wordpress_collection_endpoint(
    site_url: str,
    content_kind: str,
    *,
    statuses: tuple[str, ...],
    page: int = 1,
) -> str:
    query = urlencode({
        "context": "edit",
        "per_page": str(browse_scope.PAGE_SIZE),
        "page": str(page),
        "status": ",".join(statuses),
        "_fields": "id,link,title,status,modified_gmt,type",
    })
    return site_url.rstrip("/") + f"/wp-json/wp/v2/{_wordpress_kind_path(content_kind)}?{query}"


def _wordpress_collection_write_endpoint(site_url: str, content_kind: str) -> str:
    query = urlencode({
        "context": "edit",
        "_fields": "id,link,title,status,modified_gmt,date_gmt,type,content",
    })
    return site_url.rstrip("/") + f"/wp-json/wp/v2/{_wordpress_kind_path(content_kind)}?{query}"


def _wordpress_item_endpoint(site_url: str, content_kind: str, remote_id: str) -> str:
    query = urlencode({
        "context": "edit",
        "_fields": "id,link,title,status,modified_gmt,date_gmt,type,content",
    })
    return (
        site_url.rstrip("/")
        + f"/wp-json/wp/v2/{_wordpress_kind_path(content_kind)}/{remote_id.strip()}?{query}"
    )


def _wordpress_users_me_endpoint(site_url: str) -> str:
    return site_url.rstrip("/") + "/wp-json/wp/v2/users/me?context=edit"


def _wordpress_kind_path(content_kind: str) -> str:
    normalized = content_kind.strip().lower()
    if normalized == "page":
        return "pages"
    return "posts"


def _wordpress_summary_from_payload(
    site_url: str,
    content_kind: str,
    payload: object,
) -> PublishingRemoteItemSummary | None:
    if not isinstance(payload, dict):
        return None
    remote_id = str(payload.get("id", "")).strip()
    if not remote_id:
        return None
    title = _wordpress_rendered_text(payload.get("title")) or "(untitled)"
    return PublishingRemoteItemSummary(
        provider_id=WORDPRESS_PROVIDER_ID,
        site_url=site_url,
        remote_id=remote_id,
        remote_url=str(payload.get("link", "")).strip(),
        title=title,
        status=str(payload.get("status", "")).strip() or "unknown",
        content_kind=_normalized_content_kind(payload.get("type"), fallback=content_kind),
        updated_at=str(payload.get("modified_gmt", "")).strip(),
    )


def _wordpress_document_from_payload(
    site_url: str,
    content_kind: str,
    payload: object,
) -> PublishingRemoteDocument | None:
    if not isinstance(payload, dict):
        return None
    remote_id = str(payload.get("id", "")).strip()
    if not remote_id:
        return None
    return PublishingRemoteDocument(
        provider_id=WORDPRESS_PROVIDER_ID,
        site_url=site_url,
        remote_id=remote_id,
        remote_url=str(payload.get("link", "")).strip(),
        title=_wordpress_rendered_text(payload.get("title"), edit=True),
        status=str(payload.get("status", "")).strip() or "unknown",
        content_kind=_normalized_content_kind(payload.get("type"), fallback=content_kind),
        body=_wordpress_rendered_text(payload.get("content"), edit=True),
        updated_at=str(payload.get("modified_gmt", "")).strip(),
        scheduled_for=str(payload.get("date_gmt", "")).strip(),
    )


def _wordpress_rendered_text(value: object, *, edit: bool = False) -> str:
    if isinstance(value, dict):
        if edit and isinstance(value.get("raw"), str):
            return str(value["raw"])
        value = value.get("rendered")
    if value is None:
        return ""
    return _normalize_remote_html_text(str(value).strip())


def _normalize_remote_html_text(value: str) -> str:
    if "&" not in value:
        return value

    def _replace(match: re.Match[str]) -> str:
        entity = match.group(0)
        decoded = html.unescape(entity)
        if decoded == entity:
            return entity
        if decoded in _PRESERVE_HTML_ESCAPES:
            return entity
        if decoded == "\xa0":
            return " "
        return decoded

    normalized = _HTML_ENTITY_PATTERN.sub(_replace, value)
    return normalized.replace("\xa0", " ")


def _normalized_content_kind(value: object, *, fallback: str) -> str:
    normalized = str(value or fallback).strip().lower()
    if normalized == "page":
        return "page"
    return "post"


def _wordpress_date_gmt(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S")


def _context_for(endpoint: str) -> ssl.SSLContext | None:
    if urlparse(endpoint).scheme == "https":
        return verified_ssl_context()
    return None


def _display_host(site_url: str) -> str:
    return (urlparse(site_url).netloc or site_url.strip()).strip().rstrip("/")


def _content_kind_label(provider_id: str, content_kind: str) -> str:
    return provider_content_kind_label(provider_id, content_kind, plural=True)


def _basic_auth_header(identifier: str, secret: str) -> str:
    token = f"{identifier.strip()}:{secret.strip()}".encode()
    return "Basic " + base64.b64encode(token).decode("ascii")
