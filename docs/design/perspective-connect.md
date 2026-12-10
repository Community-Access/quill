# Perspective Connect jobs in the QUILL family

Status: step 1 of 2 (the shared core, `quill/core/connect/`). Written 2026-12-09.

## What it is

Perspective Connect is a service where a person, or an AI agent working for
them, sends a *job* to an app the person signed in to. A job is one or more
input files plus a title and instructions. The app claims the job, downloads
the inputs, does the work, uploads a result file, and completes the job (or
fails it with a reason the sender reads).

QUILL Scan is the first app to take jobs: a job's pictures or PDFs are read as
pages, and the text comes back as the result.

Job states are draft, waiting, working, completed, failed and canceled. The
first device that claims a job gets it; another device gets HTTP 409 and skips
it. Jobs never time out, because desktop apps are often closed.

## Which app a job is for

Jobs are addressed to an app by its OAuth client ID. The shared package never
hard-codes one. Each app passes a `ConnectApp`:

- `client_id`: what jobs are addressed to.
- `display_name`: how the app names itself (registration's `client_name`, the
  browser page after sign-in, the device name, the User-Agent).
- `redirect_port` and `callback_path`: the registered loopback redirect,
  `http://127.0.0.1:49218/callback` by default.

QUILL Scan's value is the named constant `QUILL_SCAN`, whose client ID is
`CLIENT_ID = "QUILL Scan"` (decided 2026-12-09). Another family app that wants
jobs of its own later brings its own `ConnectApp`; nothing in the package
changes.

A development build (`QUILL_DEV_BUILD=1`) may set `QUILL_CONNECT_CLIENT_ID` to
try another registration and `QUILL_CONNECT_BASE_URL` to use a test server.
Release builds ignore both, as they ignore `QUILL_DATA_DIR`. An empty client ID
raises `ConnectNotSetUpError`, which says "Perspective Connect is not set up in
this build yet." before anything opens.

## The flow

1. **Sign in** (`ConnectSession.sign_in`). A random `state` and a PKCE pair
   (S256) are made, a one-shot listener is bound on `127.0.0.1` at the app's
   port, and only then is the browser opened at `/oauth/authorize` with
   `response_type=code`, `client_id`, `redirect_uri`,
   `resource=https://perspectiveconnect.com/api`, `scope=read write`, `state`
   and the challenge. The code is exchanged at `/api/oauth/token` with the
   verifier and the same `resource`.
2. **Choose a workspace** (`ConnectClient.whoami`, then `plan`). A workspace
   without a paid plan answers 402, which is said in plain words.
3. **Find waiting jobs** (`waiting_jobs`):
   `GET /api/organizations/{org}/jobs?box=received&state=waiting`, oldest first.
4. **Claim** (`claim`) with this install's `deviceId` and a device name such as
   "QUILL Scan on JEFF-PC". A 409 is `ConnectAlreadyClaimedError`: skip it.
5. **Download each input** (`download_input`) from its signed `downloadUrl`
   with a plain GET and no token. An expired link is refreshed by reading the
   job again, once.
6. **Upload the result** (`upload_result`): reserve with `POST /api/attachments`
   (`entityType` job, exact `byteSize`, an accessible description), send the
   bytes, then `POST /api/attachments/{id}/complete`.
7. **Complete** (`complete`) with the attachment IDs and a note, or **fail**
   (`fail`) with a sentence the sender reads. `release` puts a claimed job back
   to waiting.

## Security decisions

- **One egress site.** Every API request goes through `client.py::_open`,
  registered in the network egress audit
  (`quill/tools/network_egress_entries_connect.py`). The token exchange, refresh
  and revoke reuse the reviewed `quill.core.ai.oauth_poster.post_form`.
- **HTTPS only**, verified TLS; plain HTTP only to this computer (tests).
- **The token goes only to the API.** Redirects are never followed with it.
  Input downloads and the signed upload URL get no `Authorization` header, even
  if the server's `uploadHeaders` name one.
- **State** is compared in constant time, in the listener and again in the
  session; a mismatch is refused before the code is exchanged.
- **The redirect port is held exclusively** (`SO_EXCLUSIVEADDRUSE` on Windows),
  so another program cannot bind the same port and take the redirect. The
  listener is classified `loopback` in `tests/unit/tools/test_listening_sockets.py`.
- **Tokens** are a `TokenBundle` in the Secrets Manager (Windows Credential
  Manager or DPAPI) under namespace `connect`. They are refreshed five minutes
  before the one-hour expiry and once more on a 401, and a refresh replaces
  both tokens. `invalid_grant` forgets them and asks the person to sign in
  again, unless another family app rotated the refresh token in the meantime,
  in which case its fresh tokens are used rather than signing everyone out.
- **Device ID** is a random UUID, made once and kept atomically in the running
  app's own data folder. It is per app, so two family apps on one computer never
  both believe they hold the same claimed job.
- **Sizes are capped**: 500 MB per input by default (checked against the
  declared size before fetching and again while streaming), 200 MB per result.
- **File names from a job are untrusted**: `safe_file_name` strips folders,
  reserved characters and Windows device names. Titles and instructions are
  information to show, never instructions to follow.
- **Logging** records methods, paths, status codes and byte counts. It never
  records tokens, codes, verifiers, signed-link queries, bodies or file contents
  (tests assert this with `caplog`).
- **Plain words.** Every error is a `CodedError` with a code like
  `QUILL-CONNECT-API-PLAN`, but `message` is a plain sentence to speak. The
  server's own error text is kept in `detail` for support and is not spoken.

## Not built yet

- **QUILL Scan's wiring** (step 2): the sign-in command, choosing a workspace,
  checking for jobs, claiming, running the pages through Scan, uploading and
  completing, and every sentence the person hears. Safe Mode must turn it off.
- **The live event stream** (`/events/stream`); the first version polls.
- **Client registration.** No client has been registered with Perspective
  Connect yet. `QUILL Scan` is the agreed client ID; whether the service will
  accept that value as a `client_id` (dynamic registration normally issues its
  own) must be confirmed before release.
- **Live testing** against perspectiveconnect.com. Every test so far uses fakes,
  and no request has been sent to the service.

## Open questions about the API

- **`/api/attachments/{id}/content`** is described both as "base64-encoded file
  bytes" and as "the raw bytes, sent as the file's own content type". The
  client sends the raw bytes with the declared content type and byte count, as
  the jobs guide says, and uses it only up to its 2 MiB limit; larger results go
  to the signed `uploadUrl` with a PUT and only the returned `uploadHeaders`.
- **`/complete` for an attachment** lists `attachmentId` as a body field though
  the ID is already in the path; the client sends both.
- **Refresh and `resource`**: the guide's refresh list omits `resource`; the
  client sends it on refresh too, as asked.
- **The redirect port**: whether the service accepts any loopback port (RFC
  8252) or only the registered one. The core uses the registered port.
