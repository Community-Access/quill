"""The Perspective Connect REST API for app jobs.

**One egress site.** Every request goes through :func:`_open`, the call site
the network egress audit names. It refuses anything but HTTPS (a loopback
``http`` address is allowed for tests), checks certificates with
:func:`quill.core.net.verified_ssl_context`, and does **not** follow redirects
itself, so a bearer token can never follow a redirect to another host.

**Where the token goes.** Only to the API (``<base>/api/...``). A job input's
``downloadUrl`` and an attachment's signed ``uploadUrl`` are fetched with no
``Authorization`` header at all, as the guide requires; any redirect from them
is followed by hand, again without it.

**Tokens** come from a :class:`TokenSource` (:class:`quill.core.connect.auth.
ConnectSession`); a 401 forces one refresh and one retry.

**Logging.** Only methods, paths (IDs), status codes and byte counts; never a
token, a signed URL's query, a request or response body, or file contents.

wx-free; tests hand :class:`ConnectClient` a fake ``transport``.
"""

from __future__ import annotations

import http.client
import json
import logging
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import quote, urlencode, urljoin, urlsplit

from quill.core.connect import ConnectApp
from quill.core.connect import base_url as default_base_url
from quill.core.connect.errors import (
    CLAIMED_MESSAGE,
    GENERIC_MESSAGE,
    INSECURE_MESSAGE,
    OFFLINE_MESSAGE,
    SIGNED_OUT_MESSAGE,
    ConnectAlreadyClaimedError,
    ConnectCancelled,
    ConnectConflictError,
    ConnectError,
    ConnectFileError,
    ConnectInsecureError,
    ConnectNotFoundError,
    ConnectOfflineError,
    ConnectSignInError,
    error_for_status,
)
from quill.core.connect.model import (
    Identity,
    Job,
    JobFile,
    Workspace,
    WorkspacePlan,
    parse_job,
    parse_jobs,
)

logger = logging.getLogger(__name__)

_TIMEOUT_S = 60.0
_TRANSFER_TIMEOUT_S = 600.0
_CHUNK = 64 * 1024
_MAX_REDIRECTS = 3
_MAX_JSON_BYTES = 8 * 1024 * 1024
USER_AGENT = "QUILL (Perspective Connect)"

#: The largest input file downloaded by default (a scan job is pictures or PDFs).
DEFAULT_MAX_DOWNLOAD_BYTES = 500 * 1024 * 1024
#: The largest result uploaded; results are documents, far smaller than this.
MAX_UPLOAD_BYTES = 200 * 1024 * 1024
#: ``POST /api/attachments/{id}/content`` takes up to 2 MiB; larger results go
#: to the signed upload URL.
CONTENT_ROUTE_LIMIT = 2 * 1024 * 1024
#: Statuses that mean a signed download link has expired: fetch fresh links.
_EXPIRED_LINK = frozenset({400, 401, 403, 404, 410})
#: Headers a signed upload may never be given, whatever the server returns.
_NEVER_SEND = frozenset({"authorization", "cookie", "host", "content-length"})


class Response(Protocol):
    status: int
    headers: Mapping[str, str]

    def read(self, size: int = -1) -> bytes: ...
    def close(self) -> None: ...


#: ``transport(request, timeout) -> Response``. Never raises for an HTTP status
#: (an error status comes back as a response); raises ``OSError`` for a network
#: failure.
Transport = Callable[[urllib.request.Request, float], Response]
ProgressFn = Callable[[int, int | None], None]
CancelFn = Callable[[], bool]


class TokenSource(Protocol):
    def access_token(self) -> str: ...
    def force_refresh(self) -> str: ...


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args: Any, **_kwargs: Any) -> None:  # type: ignore[override]
        return None  # the 3xx comes back as an HTTPError, read as a response


class _Wrapped:
    """A urllib response or HTTPError seen as one :class:`Response` shape."""

    def __init__(self, raw: Any) -> None:
        self._raw = raw
        self.status: int = int(getattr(raw, "status", None) or getattr(raw, "code", 0) or 0)
        self.headers: Mapping[str, str] = {
            str(k).lower(): str(v) for k, v in (raw.headers or {}).items()
        }

    def read(self, size: int = -1) -> bytes:
        data: bytes = self._raw.read(size) if size >= 0 else self._raw.read()
        return data

    def close(self) -> None:
        try:
            self._raw.close()
        except Exception:  # noqa: BLE001 - closing never fails a request
            pass


def _open(request: urllib.request.Request, timeout: float) -> Response:
    """GATE-9: the only place Perspective Connect's REST calls leave the computer."""
    from quill.core.net import verified_ssl_context

    opener = urllib.request.build_opener(
        _NoRedirect(), urllib.request.HTTPSHandler(context=verified_ssl_context())
    )
    try:
        return _Wrapped(opener.open(request, timeout=timeout))
    except urllib.error.HTTPError as error:
        return _Wrapped(error)


def require_secure(url: str) -> None:
    """HTTPS only; plain HTTP only to this computer (tests and fake servers)."""
    parts = urlsplit(url)
    if parts.scheme == "https" and parts.hostname:
        return
    if parts.scheme == "http" and parts.hostname in {"127.0.0.1", "localhost", "::1"}:
        return
    raise ConnectInsecureError(INSECURE_MESSAGE)


class ConnectClient:
    """The app-jobs endpoints, each a method; failures are :mod:`.errors` classes."""

    def __init__(
        self,
        tokens: TokenSource,
        *,
        base_url: str | None = None,
        transport: Transport | None = None,
        app: ConnectApp | None = None,
    ) -> None:
        self._tokens = tokens
        #: Names the app to the service's logs, e.g. ``QUILL Scan (Perspective Connect)``.
        self.user_agent = f"{app.display_name} (Perspective Connect)" if app else USER_AGENT
        self.base_url = (base_url or default_base_url()).rstrip("/")
        require_secure(self.base_url)
        self._transport = transport or _open

    # -------------------------------------------------------------- plumbing

    def _send(
        self,
        method: str,
        url: str,
        *,
        body: bytes | None = None,
        headers: Mapping[str, str] | None = None,
        token: str | None = None,
        timeout: float = _TIMEOUT_S,
    ) -> Response:
        require_secure(url)
        request = urllib.request.Request(url, data=body, method=method)
        request.add_header("User-Agent", self.user_agent)
        for key, value in (headers or {}).items():
            request.add_header(key, value)
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        try:
            return self._transport(request, timeout)
        except OSError as error:
            logger.info(
                "Perspective Connect %s %s: network failure (%s)",
                method,
                _log_path(url),
                type(error).__name__,
            )
            raise ConnectOfflineError(OFFLINE_MESSAGE) from None

    def _authed(
        self,
        method: str,
        path: str,
        *,
        body: bytes | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float = _TIMEOUT_S,
    ) -> Response:
        """An API request with the bearer token, refreshed once on a 401."""
        url = f"{self.base_url}{path}"
        sent: dict[str, str] = {"Accept": "application/json", **(headers or {})}
        response = self._send(
            method, url, body=body, headers=sent, token=self._tokens.access_token(), timeout=timeout
        )
        if response.status == 401:
            response.close()
            response = self._send(
                method,
                url,
                body=body,
                headers=sent,
                token=self._tokens.force_refresh(),
                timeout=timeout,
            )
            if response.status == 401:
                response.close()
                raise ConnectSignInError(SIGNED_OUT_MESSAGE, status=401)
        logger.info("Perspective Connect %s %s -> %s", method, _log_path(path), response.status)
        return response

    def _json(
        self,
        method: str,
        path: str,
        payload: Any = None,
        *,
        body: bytes | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float = _TIMEOUT_S,
    ) -> Any:
        sent = dict(headers or {})
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            sent["Content-Type"] = "application/json"
        response = self._authed(method, path, body=body, headers=sent, timeout=timeout)
        try:
            raw = response.read(_MAX_JSON_BYTES)
        except (OSError, http.client.HTTPException):
            raise ConnectOfflineError(OFFLINE_MESSAGE) from None
        finally:
            response.close()
        if response.status >= 400:
            raise error_for_status(response.status, _server_error(raw))
        if 300 <= response.status < 400:
            raise ConnectError(GENERIC_MESSAGE, status=response.status, detail="redirect")
        if not raw.strip():
            return {}
        try:
            return json.loads(raw.decode("utf-8", errors="replace"))
        except ValueError:
            raise ConnectError(GENERIC_MESSAGE, status=response.status, detail="decode") from None

    def _job_path(self, org_id: str, job_id: str = "", action: str = "") -> str:
        path = f"/api/organizations/{_seg(org_id)}/jobs"
        if job_id:
            path += f"/{_seg(job_id)}"
        if action:
            path += f"/{action}"
        return path

    def _job_answer(self, data: Any) -> Job:
        job = parse_job(data)
        if job is None:
            raise ConnectError(GENERIC_MESSAGE, detail="no_job")
        return job

    # ------------------------------------------------------------ identity

    def whoami(self) -> Identity:
        """``GET /api/connect/whoami``: who is signed in, and their workspaces."""
        return Identity.from_mapping(self._json("GET", "/api/connect/whoami"))

    def workspaces(self) -> list[Workspace]:
        return list(self.whoami().workspaces)

    def plan(self, org_id: str) -> WorkspacePlan:
        """``GET /api/organizations/{id}/plan``: whether the workspace is paid for."""
        return WorkspacePlan.from_mapping(
            self._json("GET", f"/api/organizations/{_seg(org_id)}/plan")
        )

    # ---------------------------------------------------------------- jobs

    def waiting_jobs(self, org_id: str, *, limit: int | None = None) -> list[Job]:
        """Jobs sent to this app for this person and not yet claimed, oldest first."""
        query: dict[str, str] = {"box": "received", "state": "waiting"}
        if limit is not None:
            query["limit"] = str(max(1, int(limit)))
        return parse_jobs(self._json("GET", f"{self._job_path(org_id)}?{urlencode(query)}"))

    def job(self, org_id: str, job_id: str) -> Job:
        """One job, with fresh download links for its inputs."""
        return self._job_answer(self._json("GET", self._job_path(org_id, job_id)))

    def claim(self, org_id: str, job_id: str, device_id: str, device_name: str = "") -> Job:
        """Claim for this device. Another device's claim raises
        :class:`ConnectAlreadyClaimedError`: skip the job."""
        body: dict[str, str] = {"deviceId": device_id}
        if device_name:
            body["deviceName"] = device_name
        try:
            data = self._json("POST", self._job_path(org_id, job_id, "claim"), body)
        except ConnectConflictError as error:
            raise ConnectAlreadyClaimedError(
                CLAIMED_MESSAGE, status=error.status, detail=error.detail
            ) from None
        return self._job_answer(data)

    def complete(
        self,
        org_id: str,
        job_id: str,
        device_id: str,
        attachment_ids: Sequence[str],
        note: str = "",
    ) -> Job:
        body: dict[str, Any] = {"deviceId": device_id, "attachmentIds": list(attachment_ids)}
        if note:
            body["note"] = note
        return self._job_answer(
            self._json("POST", self._job_path(org_id, job_id, "complete"), body)
        )

    def fail(self, org_id: str, job_id: str, device_id: str, reason: str) -> Job:
        """Fail the job; *reason* is shown to the sender, so it is a plain sentence."""
        body = {"deviceId": device_id, "reason": reason.strip() or "The job could not be done."}
        return self._job_answer(self._json("POST", self._job_path(org_id, job_id, "fail"), body))

    def release(self, org_id: str, job_id: str, reason: str = "") -> Job:
        """Put a job this app claimed back to waiting."""
        body = {"reason": reason} if reason else {}
        return self._job_answer(self._json("POST", self._job_path(org_id, job_id, "release"), body))

    # ------------------------------------------------------------ download

    def download_input(
        self,
        org_id: str,
        job_id: str,
        job_input: JobFile,
        target: Path,
        *,
        max_bytes: int = DEFAULT_MAX_DOWNLOAD_BYTES,
        on_progress: ProgressFn | None = None,
        cancel_requested: CancelFn | None = None,
    ) -> Path:
        """Save one input file to *target* (a full path the caller chose).

        A plain GET of the input's ``downloadUrl`` with no token. A link that
        has expired is fetched again from the job once. Written to a ``.part``
        file and moved into place only when complete; over *max_bytes* stops.
        """
        if job_input.byte_size > max_bytes:
            raise ConnectFileError(_too_big(job_input.safe_name, max_bytes))
        url = job_input.download_url
        for attempt in range(2):
            if not url:
                raise ConnectNotFoundError(
                    f"{job_input.safe_name} has no download link.", detail="no_download_url"
                )
            response = self._unauthenticated_get(url)
            if response.status in _EXPIRED_LINK and attempt == 0:
                response.close()
                fresh = self.job(org_id, job_id).input(job_input.id)
                if fresh is None:
                    raise ConnectNotFoundError(
                        f"{job_input.safe_name} is no longer part of the job."
                    )
                url = fresh.download_url
                continue
            if response.status >= 400 or response.status in range(300, 400):
                response.close()
                raise error_for_status(response.status if response.status >= 400 else 502)
            return self._save(response, job_input, target, max_bytes, on_progress, cancel_requested)
        raise ConnectError(GENERIC_MESSAGE, detail="download_link")  # pragma: no cover

    def _unauthenticated_get(self, url: str) -> Response:
        """GET a signed storage link: no token, redirects followed by hand."""
        for _hop in range(_MAX_REDIRECTS + 1):
            response = self._send("GET", url, timeout=_TRANSFER_TIMEOUT_S)
            logger.info("Perspective Connect file GET %s -> %s", _log_path(url), response.status)
            if 300 <= response.status < 400 and response.headers.get("location"):
                response.close()
                url = urljoin(url, response.headers["location"])
                continue
            return response
        raise ConnectError(GENERIC_MESSAGE, detail="too_many_redirects")

    @staticmethod
    def _save(
        response: Response,
        job_input: JobFile,
        target: Path,
        max_bytes: int,
        on_progress: ProgressFn | None,
        cancel_requested: CancelFn | None,
    ) -> Path:
        declared = _content_length(response) or job_input.byte_size or None
        if declared is not None and declared > max_bytes:
            response.close()
            raise ConnectFileError(_too_big(job_input.safe_name, max_bytes))
        part = target.with_name(f"{target.name}.part")
        received = 0
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with part.open("wb") as handle:
                if on_progress is not None:
                    on_progress(0, declared)
                while True:
                    if cancel_requested is not None and cancel_requested():
                        raise ConnectCancelled("Download stopped.")
                    try:
                        chunk = response.read(_CHUNK)
                    except (OSError, http.client.HTTPException):
                        raise ConnectOfflineError(
                            "The download was interrupted. Try again."
                        ) from None
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > max_bytes:
                        raise ConnectFileError(_too_big(job_input.safe_name, max_bytes))
                    handle.write(chunk)
                    if on_progress is not None:
                        on_progress(received, declared)
            if job_input.byte_size and received < job_input.byte_size:
                raise ConnectOfflineError("The download was interrupted. Try again.")
            part.replace(target)
        except OSError as error:
            part.unlink(missing_ok=True)
            raise ConnectFileError(
                f"{target.name} could not be saved: {error.strerror or error}"
            ) from None
        except ConnectError:
            part.unlink(missing_ok=True)
            raise
        finally:
            response.close()
        logger.info("Perspective Connect input saved id=%s bytes=%s", job_input.id, received)
        return target

    # -------------------------------------------------------------- upload

    def upload_result(
        self,
        job_id: str,
        *,
        file_name: str,
        content_type: str,
        path: Path | None = None,
        data: bytes | None = None,
        description: str = "",
    ) -> str:
        """Upload one result file to the job; returns its attachment ID.

        The three steps: reserve (``POST /api/attachments``), send the exact
        bytes (``/content`` with the token up to 2 MiB, else a PUT to the
        signed ``uploadUrl`` with only its ``uploadHeaders``), then complete.
        """
        payload = self._result_bytes(path, data, file_name)
        reserve: dict[str, Any] = {
            "entityType": "job",
            "entityId": job_id,
            "fileName": file_name,
            "contentType": content_type,
            "byteSize": len(payload),
        }
        if description:
            reserve["accessibleDescription"] = description
        answer = self._json("POST", "/api/attachments", reserve)
        if not isinstance(answer, dict):
            answer = {}
        attachment_id = str(answer.get("attachmentId") or "")
        if not attachment_id:
            raise ConnectError(GENERIC_MESSAGE, detail="no_attachment_id")
        raw_headers = answer.get("uploadHeaders")
        upload_headers = {
            str(k): str(v)
            for k, v in (raw_headers.items() if isinstance(raw_headers, dict) else ())
            if str(k).lower() not in _NEVER_SEND
        }
        sent_type = next(
            (v for k, v in upload_headers.items() if k.lower() == "content-type"), content_type
        )
        if len(payload) <= CONTENT_ROUTE_LIMIT:
            self._json(
                "POST",
                f"/api/attachments/{_seg(attachment_id)}/content",
                body=payload,
                headers={"Content-Type": sent_type, "Content-Length": str(len(payload))},
                timeout=_TRANSFER_TIMEOUT_S,
            )
        else:
            upload_url = str(answer.get("uploadUrl") or "")
            if not upload_url:
                raise ConnectError(GENERIC_MESSAGE, detail="no_upload_url")
            headers = dict(upload_headers)
            if not any(k.lower() == "content-type" for k in headers):
                headers["Content-Type"] = content_type
            headers["Content-Length"] = str(len(payload))
            response = self._send(
                "PUT", upload_url, body=payload, headers=headers, timeout=_TRANSFER_TIMEOUT_S
            )
            response.close()
            logger.info(
                "Perspective Connect file PUT %s -> %s", _log_path(upload_url), response.status
            )
            if not 200 <= response.status < 300:
                raise error_for_status(response.status if response.status >= 400 else 502)
        self._json(
            "POST",
            f"/api/attachments/{_seg(attachment_id)}/complete",
            {"attachmentId": attachment_id},
        )
        logger.info(
            "Perspective Connect result uploaded job=%s attachment=%s bytes=%s",
            job_id,
            attachment_id,
            len(payload),
        )
        return attachment_id

    @staticmethod
    def _result_bytes(path: Path | None, data: bytes | None, file_name: str) -> bytes:
        if (path is None) == (data is None):
            raise ValueError("Give exactly one of path or data.")
        if data is None and path is not None:
            try:
                if path.stat().st_size > MAX_UPLOAD_BYTES:
                    raise ConnectFileError(_too_big(file_name, MAX_UPLOAD_BYTES))
                data = path.read_bytes()
            except OSError as error:
                raise ConnectFileError(
                    f"{file_name} could not be read: {error.strerror or error}"
                ) from None
        if data is None or len(data) > MAX_UPLOAD_BYTES:
            raise ConnectFileError(_too_big(file_name, MAX_UPLOAD_BYTES))
        return data


def _too_big(name: str, limit: int) -> str:
    return f"{name} is larger than {limit // (1024 * 1024):,} megabytes, so it was not transferred."


def _content_length(response: Response) -> int | None:
    value = response.headers.get("content-length", "")
    return int(value) if value.strip().isdigit() else None


def _server_error(raw: bytes) -> str:
    """The server's ``{"error": "..."}`` text, kept for support, cut short."""
    try:
        body = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        return ""
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, dict):
        error = error.get("message") or error.get("code")
    return str(error or "")[:300]


def _seg(value: str) -> str:
    return quote(str(value), safe="")


def _log_path(url: str) -> str:
    """A path fit for the log: no host, no query (a signed link's query is a key)."""
    return urlsplit(url).path if "://" in url else url.split("?", 1)[0]


__all__ = [
    "CONTENT_ROUTE_LIMIT",
    "DEFAULT_MAX_DOWNLOAD_BYTES",
    "MAX_UPLOAD_BYTES",
    "USER_AGENT",
    "ConnectClient",
    "Response",
    "TokenSource",
    "Transport",
    "require_secure",
]
